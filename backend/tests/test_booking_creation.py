"""Booking creation validation, ownership, pricing, and conflict tests."""

from datetime import date, time, timedelta
from decimal import Decimal
from uuid import uuid4

import pytest
from pydantic import ValidationError
from sqlalchemy.exc import IntegrityError

from app.core.exceptions import BadRequestError, ConflictError, NotFoundError
from app.models.enums import BookingStatus, UserRole
from app.models.service import Service
from app.models.user import User
from app.schemas.booking import BookingCreate
from app.services.booking import create_booking


class FakeBookingSession:
    def __init__(self, service: Service | None, commit_error: Exception | None = None) -> None:
        self.service = service
        self.commit_error = commit_error
        self.added = None
        self.rolled_back = False

    def get(self, _model, _identifier, **kwargs):  # type: ignore[no-untyped-def]
        return self.service

    def add(self, value) -> None:  # type: ignore[no-untyped-def]
        self.added = value

    def commit(self) -> None:
        if self.commit_error:
            raise self.commit_error

    def rollback(self) -> None:
        self.rolled_back = True

    def refresh(self, _value) -> None:  # type: ignore[no-untyped-def]
        pass


def customer() -> User:
    return User(
        id=uuid4(), full_name="Booking Customer", email=f"{uuid4()}@example.com", hashed_password="hash", role=UserRole.CUSTOMER
    )


def service(*, active: bool = True, duration: int = 60) -> Service:
    return Service(
        id=uuid4(), name="Standard Cleaning", slug="standard-cleaning", price=Decimal("49.99"), duration_minutes=duration, is_active=active
    )


def payload(service_id) -> BookingCreate:  # type: ignore[no-untyped-def]
    return BookingCreate(service_id=service_id, booking_date=date.today() + timedelta(days=1), start_time=time(10, 0))


def test_booking_creation_uses_verified_customer_service_price_and_pending_status() -> None:
    active_service = service()
    principal = customer()
    db = FakeBookingSession(active_service)

    booking = create_booking(db, customer=principal, payload=payload(active_service.id))  # type: ignore[arg-type]
    assert booking.user_id == principal.id
    assert booking.service_id == active_service.id
    assert booking.price_snapshot == Decimal("49.99")
    assert booking.start_time == time(10, 0)
    assert booking.end_time == time(11, 0)
    assert booking.status is BookingStatus.PENDING


def test_booking_rejects_missing_inactive_and_overnight_services() -> None:
    principal = customer()
    with pytest.raises(NotFoundError):
        create_booking(FakeBookingSession(None), customer=principal, payload=payload(uuid4()))  # type: ignore[arg-type]
    inactive = service(active=False)
    with pytest.raises(BadRequestError, match="not available"):
        create_booking(FakeBookingSession(inactive), customer=principal, payload=payload(inactive.id))  # type: ignore[arg-type]
    overnight = service(duration=120)
    late = BookingCreate(service_id=overnight.id, booking_date=date.today() + timedelta(days=1), start_time=time(23, 0))
    with pytest.raises(BadRequestError, match="end on"):
        create_booking(FakeBookingSession(overnight), customer=principal, payload=late)  # type: ignore[arg-type]


def test_booking_rejects_past_dates_and_database_overlap_conflicts() -> None:
    with pytest.raises(ValidationError, match="today or later"):
        BookingCreate(service_id=uuid4(), booking_date=date.today() - timedelta(days=1), start_time=time(10, 0))

    class ExclusionViolation(Exception):
        pgcode = "23P01"

    active_service = service()
    db = FakeBookingSession(active_service, IntegrityError("insert", {}, ExclusionViolation()))
    with pytest.raises(ConflictError, match="no longer available"):
        create_booking(db, customer=customer(), payload=payload(active_service.id))  # type: ignore[arg-type]
    assert db.rolled_back is True
