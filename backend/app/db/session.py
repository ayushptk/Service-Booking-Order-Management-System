"""SQLAlchemy engine, connection pooling, session lifecycle, and health check."""

from collections.abc import Generator
from contextlib import contextmanager
import logging
from threading import Lock
from typing import Any

from sqlalchemy import Engine, create_engine, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.config import Settings, get_settings, redact_database_url
from app.core.exceptions import ServiceUnavailableError

logger = logging.getLogger(__name__)

_engine_lock = Lock()
_engine: Engine | None = None
_session_factory: sessionmaker[Session] | None = None


class DatabaseConfigurationError(ServiceUnavailableError):
    """Raised when required database configuration is missing or invalid."""

    def __init__(self, message: str = "Database connection is not configured") -> None:
        super().__init__(message)


class DatabaseConnectionError(ServiceUnavailableError):
    """Raised when the application cannot reach or query the database."""

    def __init__(self, message: str = "Database connectivity check failed") -> None:
        super().__init__(message)


def create_db_engine(app_settings: Settings | None = None) -> Engine:
    """Create a configured SQLAlchemy engine with pooling for the given settings."""
    active_settings = app_settings or get_settings()
    try:
        db_url = active_settings.require_database_url()
    except ValueError as exc:
        raise DatabaseConfigurationError(str(exc)) from exc

    engine_kwargs: dict[str, Any] = {
        "echo": active_settings.db_echo,
        "pool_pre_ping": active_settings.db_pool_pre_ping,
    }

    backend_name = db_url.get_backend_name()
    if backend_name == "postgresql":
        engine_kwargs.update(
            {
                "pool_size": active_settings.db_pool_size,
                "max_overflow": active_settings.db_max_overflow,
                "pool_timeout": active_settings.db_pool_timeout,
                "pool_recycle": active_settings.db_pool_recycle,
                "pool_use_lifo": True,
                "connect_args": {
                    "connect_timeout": active_settings.db_connect_timeout,
                    "application_name": active_settings.app_name,
                },
            }
        )
    elif backend_name == "sqlite" and db_url.database in (None, "", ":memory:"):
        engine_kwargs.update(
            {
                "connect_args": {"check_same_thread": False},
                "poolclass": StaticPool,
            }
        )

    logger.info("Creating SQLAlchemy engine for %s", active_settings.safe_database_url)
    return create_engine(db_url, **engine_kwargs)


def get_engine() -> Engine:
    """Return the shared application SQLAlchemy engine, initializing it once lazily."""
    global _engine
    if _engine is None:
        with _engine_lock:
            if _engine is None:
                _engine = create_db_engine()
    return _engine


def get_session_factory() -> sessionmaker[Session]:
    """Return the shared SQLAlchemy session factory bound to the singleton engine."""
    global _session_factory
    if _session_factory is None:
        engine = get_engine()
        with _engine_lock:
            if _session_factory is None:
                _session_factory = sessionmaker(
                    bind=engine,
                    autocommit=False,
                    autoflush=False,
                    expire_on_commit=False,
                    class_=Session,
                )
    return _session_factory


def SessionLocal() -> Session:
    """Create a new SQLAlchemy Session from the shared session factory."""
    return get_session_factory()()


def dispose_engine() -> None:
    """Dispose the shared SQLAlchemy engine and reset cached session state."""
    global _engine, _session_factory
    with _engine_lock:
        if _engine is not None:
            _engine.dispose()
            logger.info("Disposed SQLAlchemy engine connection pool")
        _engine = None
        _session_factory = None


def get_db() -> Generator[Session, None, None]:
    """Provide a request-scoped database session with rollback and cleanup guarantees."""
    db = SessionLocal()
    try:
        yield db
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


@contextmanager
def session_scope() -> Generator[Session, None, None]:
    """Transactional session context manager for scripts and background tasks."""
    db = SessionLocal()
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def check_db_connection(db: Session | None = None) -> None:
    """Verify database connectivity by executing a lightweight SELECT 1 query."""
    owns_session = db is None
    session = db
    try:
        if session is None:
            session = SessionLocal()
        session.execute(text("SELECT 1"))
    except DatabaseConfigurationError:
        raise
    except SQLAlchemyError as exc:
        logger.warning(
            "Database connectivity check failed (%s): %s",
            type(exc).__name__,
            redact_database_url(str(exc)),
        )
        raise DatabaseConnectionError("Database connectivity check failed") from exc
    finally:
        if owns_session and session is not None:
            session.close()
