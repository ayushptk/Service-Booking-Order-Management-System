"""Authentication endpoint tests using an isolated in-memory user table."""

from collections.abc import Generator
from datetime import datetime, timedelta, timezone

import jwt
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event, select
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.api.deps import get_current_user
from app.core.config import Settings, get_settings
from app.db.session import get_db
from app.main import app
from app.models.enums import UserRole
from app.models.user import User


@pytest.fixture()
def client() -> Generator[tuple[TestClient, sessionmaker[Session], Settings], None, None]:
    """Provide routes with an isolated database and a deterministic signing key."""
    engine = create_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    @event.listens_for(engine, "connect")
    def add_btrim(connection, _record) -> None:  # type: ignore[no-untyped-def]
        connection.create_function("btrim", 1, lambda value: value.strip() if value is not None else None)

    User.__table__.create(engine)
    factory = sessionmaker(bind=engine, expire_on_commit=False)
    settings = Settings(
        _env_file=None,
        environment="test",
        database_url="sqlite+pysqlite:///:memory:",
        secret_key="test-secret-key-that-is-long-enough-for-jwt",
        access_token_expire_minutes=30,
    )

    def override_db() -> Generator[Session, None, None]:
        db = factory()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_db
    app.dependency_overrides[get_settings] = lambda: settings
    try:
        with TestClient(app) as test_client:
            yield test_client, factory, settings
    finally:
        app.dependency_overrides.clear()
        User.__table__.drop(engine)
        engine.dispose()


def test_registration_hashes_password_and_forces_customer_role(client) -> None:  # type: ignore[no-untyped-def]
    test_client, factory, _settings = client
    response = test_client.post(
        "/api/v1/auth/register",
        json={"full_name": "Ada Lovelace", "email": "ADA@EXAMPLE.COM", "password": "correct horse battery"},
    )

    assert response.status_code == 201
    body = response.json()
    assert body["email"] == "ada@example.com"
    assert body["role"] == UserRole.CUSTOMER.value
    assert "hashed_password" not in body
    with factory() as db:
        user = db.scalar(select(User))
        assert user is not None
        assert user.hashed_password != "correct horse battery"
        assert user.hashed_password.startswith("$argon2")

    privileged = test_client.post(
        "/api/v1/auth/register",
        json={"full_name": "Grace Hopper", "email": "grace@example.com", "password": "correct horse battery", "role": "ADMIN"},
    )
    assert privileged.status_code == 422


def test_duplicate_registration_and_login_failures(client) -> None:  # type: ignore[no-untyped-def]
    test_client, _factory, _settings = client
    payload = {"full_name": "Ada Lovelace", "email": "ada@example.com", "password": "correct horse battery"}
    assert test_client.post("/api/v1/auth/register", json=payload).status_code == 201
    assert test_client.post("/api/v1/auth/register", json=payload).status_code == 409

    unknown = test_client.post("/api/v1/auth/login", json={"email": "nobody@example.com", "password": "wrong password"})
    incorrect = test_client.post("/api/v1/auth/login", json={"email": "ada@example.com", "password": "wrong password"})
    assert unknown.status_code == incorrect.status_code == 401
    assert unknown.json()["error"]["message"] == incorrect.json()["error"]["message"] == "Invalid email or password"


def test_login_and_current_user_reject_missing_invalid_and_expired_tokens(client) -> None:  # type: ignore[no-untyped-def]
    test_client, _factory, settings = client
    registration = test_client.post(
        "/api/v1/auth/register",
        json={"full_name": "Ada Lovelace", "email": "ada@example.com", "password": "correct horse battery"},
    )
    user_id = registration.json()["id"]
    login = test_client.post(
        "/api/v1/auth/login", json={"email": "ada@example.com", "password": "correct horse battery"}
    )
    assert login.status_code == 200
    token = login.json()["access_token"]
    assert login.json()["token_type"] == "bearer"
    assert login.json()["expires_in"] == 1800
    assert login.headers["cache-control"] == "no-store"

    current = test_client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert current.status_code == 200
    assert current.json()["id"] == user_id
    assert "hashed_password" not in current.json()

    missing = test_client.get("/api/v1/auth/me")
    invalid = test_client.get("/api/v1/auth/me", headers={"Authorization": "Bearer not-a-jwt"})
    expired = jwt.encode(
        {
            "sub": user_id,
            "type": "access",
            "iat": datetime.now(timezone.utc) - timedelta(minutes=2),
            "exp": datetime.now(timezone.utc) - timedelta(minutes=1),
        },
        settings.secret_key.get_secret_value(),
        algorithm=settings.jwt_algorithm,
    )
    expired_response = test_client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {expired}"})
    for response in (missing, invalid, expired_response):
        assert response.status_code == 401
        assert response.headers["www-authenticate"] == "Bearer"
        assert response.json()["error"]["code"] == "UNAUTHORIZED"
