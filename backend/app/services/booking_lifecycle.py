"""Centralized booking lifecycle rules and transactional updates."""

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import InvalidBookingTransitionError, PermissionDeniedError, ResourceNotFoundError
from app.models.booking import Booking
from app.models.enums import BookingStatus
from app.models.user import User

ALLOWED_TRANSITIONS: dict[BookingStatus, frozenset[BookingStatus]] = {
    BookingStatus.PENDING: frozenset({BookingStatus.CONFIRMED, BookingStatus.CANCELLED}),
    BookingStatus.CONFIRMED: frozenset({BookingStatus.IN_PROGRESS, BookingStatus.CANCELLED}),
    BookingStatus.IN_PROGRESS: frozenset({BookingStatus.COMPLETED}),
    BookingStatus.COMPLETED: frozenset(),
    BookingStatus.CANCELLED: frozenset(),
}


def validate_status_transition(current: BookingStatus, target: BookingStatus) -> None:
    """Reject no-op and terminal/invalid lifecycle transitions."""
    if target not in ALLOWED_TRANSITIONS[current]:
        raise InvalidBookingTransitionError(f"Cannot transition booking from {current.value} to {target.value}")


def _locked_booking(db: Session, booking_id: UUID) -> Booking:
    """Load and row-lock a booking so concurrent transitions serialize in PostgreSQL."""
    booking = db.scalar(select(Booking).where(Booking.id == booking_id).with_for_update())
    if booking is None:
        raise ResourceNotFoundError("Booking not found")
    return booking


def transition_booking(db: Session, *, booking_id: UUID, target: BookingStatus) -> Booking:
    """Perform one admin-controlled state transition under a row lock."""
    booking = _locked_booking(db, booking_id)
    validate_status_transition(booking.status, target)
    booking.status = target
    db.commit()
    db.refresh(booking)
    return booking


def cancel_booking(db: Session, *, booking_id: UUID, customer: User) -> Booking:
    """Allow only the owner to cancel PENDING or CONFIRMED bookings."""
    booking = _locked_booking(db, booking_id)
    if booking.user_id != customer.id:
        raise PermissionDeniedError("You do not have permission to cancel this booking")
    validate_status_transition(booking.status, BookingStatus.CANCELLED)
    booking.status = BookingStatus.CANCELLED
    db.commit()
    db.refresh(booking)
    return booking
