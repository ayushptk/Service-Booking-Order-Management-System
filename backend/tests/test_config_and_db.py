"""Tests for centralized configuration, database URL management, engine pooling, and DB health checks."""

import logging
from unittest.mock import MagicMock

from fastapi.testclient import TestClient
import pytest
from pydantic import ValidationError
from sqlalchemy.exc import OperationalError

from app.core.config import Settings, get_settings, redact_database_url
from app.db.session import (
    DatabaseConfigurationError,
    DatabaseConnectionError,
    check_db_connection,
    create_db_engine,
    dispose_engine,
    get_db,
    get_engine,
    get_session_factory,
    session_scope,
)
from app.main import app, create_app


@pytest.fixture(autouse=True)
def _reset_db_and_settings_cache(monkeypatch: pytest.MonkeyPatch):
    """Ensure settings cache and global engine state stay isolated across tests."""
    dispose_engine()
    get_settings.cache_clear()
    app.dependency_overrides.clear()
    original_init = Settings.__init__
    def isolated_init(self, **kwargs):
        kwargs.setdefault("_env_file", None)
        original_init(self, **kwargs)
    monkeypatch.setattr(Settings, "__init__", isolated_init)
    yield
    app.dependency_overrides.clear()
    dispose_engine()
    get_settings.cache_clear()


def test_settings_have_no_hardcoded_db_credentials() -> None:
    cfg = Settings(_env_file=None)
    assert cfg.database_url is None
    assert cfg.postgres_user is None
    assert cfg.postgres_password is None
    assert cfg.is_database_configured is False
    assert cfg.safe_database_url == "<not configured>"
    with pytest.raises(ValueError, match="not configured"):
        cfg.require_database_url()


def test_database_url_normalization_and_masking() -> None:
    secret_pw = "Super$ecretPass!99"
    cfg = Settings(
        _env_file=None,
        database_url=f"postgresql://svc_user:{secret_pw}@db.internal:5432/serviceshub",
        postgres_sslmode="require",
    )
    url = cfg.require_database_url()
    assert url.drivername == "postgresql+psycopg"
    assert url.username == "svc_user"
    assert url.host == "db.internal"
    assert url.port == 5432
    assert url.database == "serviceshub"
    assert url.query.get("sslmode") == "require"

    assert secret_pw not in cfg.safe_database_url
    assert secret_pw not in repr(cfg)
    assert secret_pw not in str(cfg)
    assert "***" in cfg.safe_database_url


def test_database_url_built_from_component_env_vars() -> None:
    secret_pw = "p@ss/with#special"
    cfg = Settings(
        _env_file=None,
        postgres_host="localhost",
        postgres_port=5433,
        postgres_db="serviceshub_dev",
        postgres_user="dev_user",
        postgres_password=secret_pw,
        postgres_sslmode="prefer",
    )
    url = cfg.require_database_url()
    assert url.drivername == "postgresql+psycopg"
    assert url.username == "dev_user"
    assert url.password == secret_pw
    assert url.host == "localhost"
    assert url.port == 5433
    assert url.database == "serviceshub_dev"
    assert url.query.get("sslmode") == "prefer"
    assert secret_pw not in cfg.safe_database_url


def test_settings_validation_rejects_invalid_database_config() -> None:
    with pytest.raises(ValidationError, match="Unsupported DATABASE_URL driver"):
        Settings(_env_file=None, database_url="mysql://user:pass@localhost:3306/db")

    with pytest.raises(ValidationError, match="POSTGRES_USER must be set"):
        Settings(_env_file=None, postgres_password="only-password")

    with pytest.raises(ValidationError, match="Database configuration is required in production"):
        Settings(
            _env_file=None,
            environment="production",
            debug=False,
            secret_key="a" * 40,
        )


def test_render_defaults_to_production_safety_checks(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("RENDER", "true")
    monkeypatch.delenv("ENVIRONMENT", raising=False)
    with pytest.raises(ValidationError, match="DEBUG must be false in production"):
        Settings(_env_file=None, database_url="postgresql://user:password@db.internal:5432/serviceshub")
    cfg = Settings(
        _env_file=None,
        database_url="postgresql://user:password@db.internal:5432/serviceshub",
        debug=False,
        secret_key="a" * 40,
    )
    assert cfg.environment == "production"


def test_redact_database_url_masks_passwords() -> None:
    raw = "Error connecting to postgresql+psycopg://admin:TopSecret123@localhost:5432/serviceshub"
    redacted = redact_database_url(raw)
    assert "TopSecret123" not in redacted
    assert "postgresql+psycopg://admin:***@localhost:5432/serviceshub" in redacted


def test_postgresql_engine_pooling_and_singleton_reuse(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DATABASE_URL", "postgresql+psycopg://svc:pw@localhost:5432/serviceshub")
    monkeypatch.setenv("DB_POOL_SIZE", "7")
    monkeypatch.setenv("DB_MAX_OVERFLOW", "12")
    monkeypatch.setenv("DB_POOL_TIMEOUT", "25")
    monkeypatch.setenv("DB_POOL_RECYCLE", "900")
    monkeypatch.setenv("DB_POOL_PRE_PING", "true")
    monkeypatch.setenv("DB_CONNECT_TIMEOUT", "4")
    get_settings.cache_clear()

    engine_one = get_engine()
    engine_two = get_engine()
    assert engine_one is engine_two
    assert engine_one.dialect.name == "postgresql"
    assert engine_one.dialect.driver == "psycopg"
    assert engine_one.pool.size() == 7
    assert engine_one.pool._max_overflow == 12
    assert engine_one.pool._timeout == 25
    assert engine_one.pool._recycle == 900
    assert engine_one.pool._pre_ping is True

    factory_one = get_session_factory()
    factory_two = get_session_factory()
    assert factory_one is factory_two
    assert factory_one.kw["bind"] is engine_one

    dispose_engine()
    engine_three = create_db_engine(get_settings())
    assert engine_three is not engine_one
    engine_three.dispose()


def test_session_lifecycle_cleanup_and_rollback(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ENVIRONMENT", "test")
    monkeypatch.setenv("DATABASE_URL", "sqlite+pysqlite:///:memory:")
    get_settings.cache_clear()

    # Successful request session lifecycle
    gen = get_db()
    session = next(gen)
    check_db_connection(session)
    with pytest.raises(StopIteration):
        next(gen)

    # Exception path rolls back and closes session cleanly
    mock_session = MagicMock()
    mock_factory = MagicMock(return_value=mock_session)
    monkeypatch.setattr("app.db.session.get_session_factory", lambda: mock_factory)

    err_gen = get_db()
    yielded = next(err_gen)
    assert yielded is mock_session
    with pytest.raises(RuntimeError, match="boom"):
        err_gen.throw(RuntimeError("boom"))
    mock_session.rollback.assert_called_once()
    mock_session.close.assert_called_once()


def test_session_scope_commit_and_rollback(monkeypatch: pytest.MonkeyPatch) -> None:
    mock_session = MagicMock()
    mock_factory = MagicMock(return_value=mock_session)
    monkeypatch.setattr("app.db.session.get_session_factory", lambda: mock_factory)

    with session_scope() as session:
        assert session is mock_session
    mock_session.commit.assert_called_once()
    mock_session.close.assert_called_once()

    mock_session.reset_mock()
    with pytest.raises(ValueError, match="fail"):
        with session_scope():
            raise ValueError("fail")
    mock_session.rollback.assert_called_once()
    mock_session.close.assert_called_once()


def test_db_health_endpoint_success_with_lifespan(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ENVIRONMENT", "test")
    monkeypatch.setenv("DATABASE_URL", "sqlite+pysqlite:///:memory:")
    get_settings.cache_clear()

    test_app = create_app()
    with TestClient(test_app) as test_client:
        response = test_client.get("/api/v1/health/db")
        assert response.status_code == 200
        payload = response.json()
        assert payload["status"] == "ok"
        assert payload["database"] == "connected"
        assert payload["environment"] == "test"


def test_db_health_endpoint_unconfigured_returns_503_without_secrets() -> None:
    client = TestClient(app)
    response = client.get("/api/v1/health/db")
    assert response.status_code == 503
    body = response.json()
    assert body["error"]["code"] == "SERVICE_UNAVAILABLE"
    assert "not configured" in body["error"]["message"]


def test_db_health_endpoint_handles_connection_error_without_exposing_secrets(
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    secret_pw = "HiddenDbPass!42"
    failing_session = MagicMock()
    failing_session.execute.side_effect = OperationalError(
        "SELECT 1",
        {},
        Exception(f"connection failed for postgresql+psycopg://svc:{secret_pw}@localhost:5432/serviceshub"),
    )

    def _override_get_db():
        yield failing_session

    app.dependency_overrides[get_db] = _override_get_db
    client = TestClient(app)

    with caplog.at_level(logging.WARNING):
        response = client.get("/api/v1/health/db")

    assert response.status_code == 503
    body = response.json()
    assert body == {
        "error": {
            "code": "SERVICE_UNAVAILABLE",
            "message": "Database connectivity check failed",
            "details": None,
        }
    }
    assert secret_pw not in response.text
    assert secret_pw not in caplog.text
    assert "***" in caplog.text


def test_check_db_connection_raises_config_error_when_unconfigured() -> None:
    with pytest.raises(DatabaseConfigurationError):
        check_db_connection()


def test_check_db_connection_wraps_sqlalchemy_error(caplog: pytest.LogCaptureFixture) -> None:
    bad_session = MagicMock()
    bad_session.execute.side_effect = OperationalError("SELECT 1", {}, Exception("connection refused"))
    with caplog.at_level(logging.WARNING):
        with pytest.raises(DatabaseConnectionError, match="Database connectivity check failed"):
            check_db_connection(bad_session)
