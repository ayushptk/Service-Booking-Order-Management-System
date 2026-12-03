"""Authentication use cases and database transaction boundaries."""

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError, UnauthorizedError
from app.core.security import hash_password, verify_password
from app.models.enums import UserRole
from app.models.user import User
from app.schemas.auth import LoginRequest, RegistrationRequest

# Spend comparable hash-verification work for unknown accounts, so login timing
# does not trivially distinguish an unregistered email from a wrong password.
_UNKNOWN_USER_HASH = hash_password("unknown-user-timing-placeholder")


def register_user(db: Session, payload: RegistrationRequest) -> User:
    """Create a customer account, mapping a duplicate e-mail to a conflict."""
    user = User(
        full_name=payload.full_name,
        email=str(payload.email),
        hashed_password=hash_password(payload.password),
        role=UserRole.CUSTOMER,
    )
    db.add(user)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise ConflictError("An account with this email already exists") from exc
    db.refresh(user)
    return user


def authenticate_user(db: Session, payload: LoginRequest) -> User:
    """Authenticate with a generic failure response to reduce user enumeration."""
    user = db.scalar(select(User).where(User.email == str(payload.email).lower()))
    password_valid = verify_password(payload.password, user.hashed_password if user is not None else _UNKNOWN_USER_HASH)
    if user is None or not user.is_active or not password_valid:
        raise UnauthorizedError("Invalid email or password")
    return user
