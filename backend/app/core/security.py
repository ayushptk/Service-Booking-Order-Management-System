"""Password hashing and JWT access-token helpers."""

from datetime import datetime, timedelta, timezone
from typing import Any
from uuid import UUID

import jwt
from jwt import InvalidTokenError
from pwdlib import PasswordHash

from app.core.config import Settings

_PASSWORD_HASHER = PasswordHash.recommended()


def hash_password(password: str) -> str:
    """Return an Argon2 password hash; plaintext never reaches persistence."""
    return _PASSWORD_HASHER.hash(password)


def verify_password(password: str, hashed_password: str) -> bool:
    """Verify a password without exposing malformed-hash details to callers."""
    try:
        return _PASSWORD_HASHER.verify(password, hashed_password)
    except (ValueError, TypeError):
        return False


def create_access_token(*, user_id: UUID, settings: Settings) -> str:
    """Create a short-lived, signed bearer access token for one user."""
    issued_at = datetime.now(timezone.utc)
    payload = {
        "sub": str(user_id),
        "type": "access",
        "iat": issued_at,
        "exp": issued_at + timedelta(minutes=settings.access_token_expire_minutes),
    }
    return jwt.encode(payload, settings.secret_key.get_secret_value(), algorithm=settings.jwt_algorithm)


def decode_access_token(*, token: str, settings: Settings) -> UUID:
    """Validate signature, expiry, required claims, and the access-token subject."""
    try:
        payload: dict[str, Any] = jwt.decode(
            token,
            settings.secret_key.get_secret_value(),
            algorithms=[settings.jwt_algorithm],
            options={"require": ["exp", "iat", "sub"]},
        )
        if payload.get("type") != "access":
            raise ValueError("unexpected token type")
        return UUID(str(payload["sub"]))
    except (InvalidTokenError, KeyError, TypeError, ValueError) as exc:
        raise ValueError("invalid access token") from exc
