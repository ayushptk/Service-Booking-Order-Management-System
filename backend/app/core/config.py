"""Application settings loaded from environment variables."""

from functools import lru_cache
from pathlib import Path
import os
import re
from typing import Literal

from pydantic import Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import URL, make_url
from sqlalchemy.exc import ArgumentError

_BACKEND_DIR = Path(__file__).resolve().parents[2]
_DEV_SECRET_PLACEHOLDER = "dev-only-insecure-secret-key-change-me"
_VALID_ENVIRONMENTS = {"development", "test", "staging", "production"}
_VALID_SSLMODES = {"disable", "allow", "prefer", "require", "verify-ca", "verify-full"}
_URL_CREDENTIALS_RE = re.compile(r"(postgresql(?:\+\w+)?|postgres)://([^:@/\s]+):([^@/\s]*)@")


def redact_database_url(text: str) -> str:
    """Mask embedded username/password credentials in any PostgreSQL URL substring."""
    return _URL_CREDENTIALS_RE.sub(r"\1://\2:***@", text)


class Settings(BaseSettings):
    """Configuration values for the Serviceshub backend API."""

    app_name: str = "Serviceshub API"
    app_version: str = "0.1.0"
    api_v1_prefix: str = "/api/v1"
    environment: str = Field(default_factory=lambda: "production" if os.getenv("RENDER") else "development")
    debug: bool = True
    frontend_url: str = "http://localhost:3000"
    secret_key: SecretStr = SecretStr(_DEV_SECRET_PLACEHOLDER)
    jwt_algorithm: Literal["HS256"] = "HS256"
    access_token_expire_minutes: int = Field(default=30, ge=1, le=1440)

    # Database configuration: supply either DATABASE_URL or POSTGRES_* variables.
    database_url: SecretStr | None = None
    postgres_host: str = "localhost"
    postgres_port: int = Field(default=5432, ge=1, le=65535)
    postgres_db: str = "serviceshub"
    postgres_user: str | None = None
    postgres_password: SecretStr | None = None
    postgres_sslmode: str | None = None

    # SQLAlchemy connection pool and driver tuning.
    db_pool_size: int = Field(default=5, ge=1, le=100)
    db_max_overflow: int = Field(default=10, ge=0, le=100)
    db_pool_timeout: int = Field(default=30, ge=1, le=300)
    db_pool_recycle: int = Field(default=1800, ge=-1)
    db_pool_pre_ping: bool = True
    db_connect_timeout: int = Field(default=5, ge=1, le=60)
    db_echo: bool = False

    model_config = SettingsConfigDict(
        env_file=(_BACKEND_DIR / ".env", ".env"),
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    @field_validator("environment")
    @classmethod
    def _validate_environment(cls, value: str) -> str:
        normalized = value.strip().lower()
        if normalized not in _VALID_ENVIRONMENTS:
            allowed = ", ".join(sorted(_VALID_ENVIRONMENTS))
            raise ValueError(f"environment must be one of: {allowed}")
        return normalized

    @field_validator("postgres_sslmode")
    @classmethod
    def _validate_sslmode(cls, value: str | None) -> str | None:
        if value is None:
            return None
        normalized = value.strip().lower()
        if not normalized:
            return None
        if normalized not in _VALID_SSLMODES:
            allowed = ", ".join(sorted(_VALID_SSLMODES))
            raise ValueError(f"postgres_sslmode must be one of: {allowed}")
        return normalized

    @field_validator("database_url", mode="before")
    @classmethod
    def _blank_database_url_to_none(cls, value: str | SecretStr | None) -> str | SecretStr | None:
        if isinstance(value, str) and not value.strip():
            return None
        return value

    @field_validator("postgres_user", mode="before")
    @classmethod
    def _blank_user_to_none(cls, value: str | None) -> str | None:
        if isinstance(value, str):
            stripped = value.strip()
            return stripped or None
        return value

    @field_validator("postgres_password", mode="before")
    @classmethod
    def _blank_password_to_none(cls, value: str | SecretStr | None) -> str | SecretStr | None:
        if isinstance(value, str) and not value.strip():
            return None
        return value

    @model_validator(mode="after")
    def _validate_configuration(self) -> "Settings":
        if self.database_url is None and self.postgres_password is not None and not self.postgres_user:
            raise ValueError("POSTGRES_USER must be set when POSTGRES_PASSWORD is provided")

        # Eagerly validate DATABASE_URL format if supplied.
        url = self.build_database_url()

        if self.environment == "production":
            if url is None:
                raise ValueError("Database configuration is required in production")
            if self.debug:
                raise ValueError("DEBUG must be false in production")
            secret = self.secret_key.get_secret_value()
            if secret == _DEV_SECRET_PLACEHOLDER or len(secret) < 32:
                raise ValueError("A strong SECRET_KEY (>= 32 chars) is required in production")

        return self

    def build_database_url(self) -> URL | None:
        """Build and normalize the SQLAlchemy URL without logging or exposing credentials."""
        if self.database_url is not None:
            raw_url = self.database_url.get_secret_value().strip()
            try:
                parsed = make_url(raw_url)
            except ArgumentError as exc:
                raise ValueError("DATABASE_URL is not a valid SQLAlchemy database URL") from exc

            drivername = parsed.drivername.lower()
            if drivername in {"postgres", "postgresql"}:
                parsed = parsed.set(drivername="postgresql+psycopg")
            elif drivername == "postgresql+psycopg":
                pass
            elif parsed.get_backend_name() == "sqlite" and self.environment == "test":
                return parsed
            else:
                raise ValueError(
                    "Unsupported DATABASE_URL driver; expected postgresql+psycopg:// or postgresql://"
                )

            if not parsed.host:
                raise ValueError("DATABASE_URL must specify a database host")
            if not parsed.database:
                raise ValueError("DATABASE_URL must specify a database name")

            if self.postgres_sslmode and "sslmode" not in parsed.query:
                query = dict(parsed.query)
                query["sslmode"] = self.postgres_sslmode
                parsed = parsed.set(query=query)
            return parsed

        if self.postgres_user is None:
            return None

        if not self.postgres_db.strip():
            raise ValueError("POSTGRES_DB must not be empty")

        query = {"sslmode": self.postgres_sslmode} if self.postgres_sslmode else {}
        return URL.create(
            drivername="postgresql+psycopg",
            username=self.postgres_user,
            password=self.postgres_password.get_secret_value() if self.postgres_password else None,
            host=self.postgres_host,
            port=self.postgres_port,
            database=self.postgres_db,
            query=query,
        )

    def require_database_url(self) -> URL:
        """Return the configured SQLAlchemy URL or raise a clear configuration error."""
        url = self.build_database_url()
        if url is None:
            raise ValueError(
                "Database connection is not configured. Set DATABASE_URL or POSTGRES_USER/POSTGRES_PASSWORD."
            )
        return url

    @property
    def is_database_configured(self) -> bool:
        """Return True when database connection settings are present."""
        return self.build_database_url() is not None

    @property
    def safe_database_url(self) -> str:
        """Return a password-masked database URL safe for diagnostic logs."""
        url = self.build_database_url()
        if url is None:
            return "<not configured>"
        return url.render_as_string(hide_password=True)


@lru_cache
def get_settings() -> Settings:
    """Return a cached Settings instance for dependency injection."""
    return Settings()


settings = get_settings()
