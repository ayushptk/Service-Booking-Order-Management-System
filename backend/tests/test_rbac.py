"""Role and booking-ownership authorization tests."""

from uuid import uuid4

import pytest

from app.api.deps import require_admin, require_booking_access, require_roles
from app.core.exceptions import ForbiddenError
from app.models.booking import Booking
from app.models.enums import UserRole
from app.models.user import User


def make_user(role: UserRole, user_id=None) -> User:  # type: ignore[no-untyped-def]
    """Build an unpersisted principal for authorization-unit tests."""
    return User(
        id=user_id or uuid4(),
        full_name="Test User",
        email=f"{uuid4()}@example.com",
        hashed_password="not-used-by-rbac-tests",
        role=role,
    )


def test_role_dependencies_keep_authentication_and_admin_authorization_separate() -> None:
    """A valid authenticated customer is still forbidden from admin operations."""
    customer = make_user(UserRole.CUSTOMER)
    admin = make_user(UserRole.ADMIN)

    with pytest.raises(ForbiddenError, match="permission"):
        require_admin(customer)
    assert require_admin(admin) is admin
    assert require_roles(UserRole.CUSTOMER)(customer) is customer
    with pytest.raises(ValueError, match="at least one role"):
        require_roles()


def test_booking_access_allows_owner_or_admin_but_not_another_customer() -> None:
    """Ownership is based on server-resolved IDs, never an asserted client value."""
    owner = make_user(UserRole.CUSTOMER)
    other_customer = make_user(UserRole.CUSTOMER)
    admin = make_user(UserRole.ADMIN)
    booking = Booking(user_id=owner.id, service_id=uuid4())

    assert require_booking_access(owner, booking) is booking
    assert require_booking_access(admin, booking) is booking
    with pytest.raises(ForbiddenError, match="permission"):
        require_booking_access(other_customer, booking)
