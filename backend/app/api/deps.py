"""Reusable FastAPI dependency injection providers."""

from collections.abc import Callable
from typing import Annotated

from fastapi import Depends, Query
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.exceptions import ForbiddenError, UnauthorizedError
from app.core.security import decode_access_token
from app.db.session import get_db
from app.models.booking import Booking
from app.models.enums import UserRole
from app.models.user import User
from app.schemas.common import PageParams, PaginationParams

SettingsDep = Annotated[Settings, Depends(get_settings)]
DBSession = Annotated[Session, Depends(get_db)]


def get_pagination_params(
    limit: int = Query(default=20, ge=1, le=100, description="Maximum items to return"),
    offset: int = Query(default=0, ge=0, description="Number of items to skip"),
) -> PaginationParams:
    """Validate and supply standard limit/offset pagination parameters."""
    return PaginationParams(limit=limit, offset=offset)


PaginationDep = Annotated[PaginationParams, Depends(get_pagination_params)]


def get_page_params(
    page: int = Query(default=1, ge=1, description="One-based page number"),
    page_size: int = Query(default=20, ge=1, le=100, description="Items per page"),
) -> PageParams:
    return PageParams(page=page, page_size=page_size)


PageDep = Annotated[PageParams, Depends(get_page_params)]

_bearer_scheme = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer_scheme)],
    db: DBSession,
    settings: SettingsDep,
) -> User:
    """Resolve an active user exclusively from a validated bearer token subject."""
    unauthorized = UnauthorizedError(
        "Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise unauthorized
    try:
        user_id = decode_access_token(token=credentials.credentials, settings=settings)
    except ValueError:
        raise unauthorized from None
    user = db.get(User, user_id)
    if user is None or not user.is_active:
        raise unauthorized
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]


def require_roles(*allowed_roles: UserRole) -> Callable[[User], User]:
    """Create a dependency that authorizes only an already-authenticated role set."""
    allowed = frozenset(allowed_roles)
    if not allowed:
        raise ValueError("at least one role is required")

    def role_dependency(current_user: CurrentUser) -> User:
        if current_user.role not in allowed:
            raise ForbiddenError("You do not have permission to perform this action")
        return current_user

    return role_dependency


require_admin = require_roles(UserRole.ADMIN)
AdminUser = Annotated[User, Depends(require_admin)]
require_customer = require_roles(UserRole.CUSTOMER)
CustomerUser = Annotated[User, Depends(require_customer)]


def require_booking_access(current_user: User, booking: Booking) -> Booking:
    """Allow admins or the booking owner; reject all other authenticated users."""
    if current_user.role is UserRole.ADMIN or booking.user_id == current_user.id:
        return booking
    raise ForbiddenError("You do not have permission to access this booking")
