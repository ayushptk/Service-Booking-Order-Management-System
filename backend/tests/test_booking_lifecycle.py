"""Booking lifecycle transition and cancellation authorization tests."""

from uuid import uuid4

import pytest

from app.core.exceptions import BadRequestError, ForbiddenError
from app.models.booking import Booking
from app.models.enums import BookingStatus, UserRole
from app.models.user import User
from app.services.booking_lifecycle import ALLOWED_TRANSITIONS, cancel_booking, validate_status_transition


class FakeSession:
    def __init__(self, booking: Booking) -> None:
        self.booking = booking
        self.commits = 0

    def scalar(self, _statement):  # type: ignore[no-untyped-def]
        return self.booking

    def commit(self) -> None:
        self.commits += 1

    def refresh(self, _booking) -> None:  # type: ignore[no-untyped-def]
        pass


def test_every_declared_transition_is_allowed_and_terminal_states_are_closed() -> None:
    for source, targets in ALLOWED_TRANSITIONS.items():
        for target in targets:
            validate_status_transition(source, target)
        for target in set(BookingStatus) - targets:
            with pytest.raises(BadRequestError):
                validate_status_transition(source, target)


def test_only_booking_owner_can_cancel_pending_or_confirmed_booking() -> None:
    owner_id = uuid4()
    owner = User(id=owner_id, full_name="Owner", email="owner@example.com", hashed_password="h", role=UserRole.CUSTOMER)
    other = User(id=uuid4(), full_name="Other", email="other@example.com", hashed_password="h", role=UserRole.CUSTOMER)
    booking = Booking(id=uuid4(), user_id=owner_id, service_id=uuid4(), status=BookingStatus.CONFIRMED)
    db = FakeSession(booking)

    with pytest.raises(ForbiddenError):
        cancel_booking(db, booking_id=booking.id, customer=other)  # type: ignore[arg-type]
    assert cancel_booking(db, booking_id=booking.id, customer=owner) is booking  # type: ignore[arg-type]
    assert booking.status is BookingStatus.CANCELLED
    assert db.commits == 1


def test_completed_and_in_progress_bookings_cannot_be_customer_cancelled() -> None:
    owner = User(id=uuid4(), full_name="Owner", email="owner2@example.com", hashed_password="h", role=UserRole.CUSTOMER)
    for state in (BookingStatus.IN_PROGRESS, BookingStatus.COMPLETED, BookingStatus.CANCELLED):
        booking = Booking(id=uuid4(), user_id=owner.id, service_id=uuid4(), status=state)
        with pytest.raises(BadRequestError):
            cancel_booking(FakeSession(booking), booking_id=booking.id, customer=owner)  # type: ignore[arg-type]
