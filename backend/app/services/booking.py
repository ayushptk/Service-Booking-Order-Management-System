"""Booking creation transaction and database-concurrency error mapping."""

from datetime import datetime, timedelta

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.exceptions import BadRequestError, BookingConflictError, ResourceNotFoundError
from app.models.booking import Booking
from app.models.enums import BookingStatus
from app.models.service import Service
from app.models.user import User
from app.schemas.booking import BookingCreate

_EXCLUSION_VIOLATION = "23P01"


def _is_exclusion_violation(error: IntegrityError) -> bool:
    """Identify PostgreSQL's exclusion-constraint concurrency error without logging it."""
    return getattr(error.orig, "sqlstate", None) == _EXCLUSION_VIOLATION or getattr(
        error.orig, "pgcode", None
    ) == _EXCLUSION_VIOLATION


def create_booking(db: Session, *, customer: User, payload: BookingCreate) -> Booking:
    """Create a pending customer booking using server-owned price and ownership values."""
    service = db.get(Service, payload.service_id, with_for_update=True, populate_existing=True)
    if service is None:
        raise ResourceNotFoundError("Service not found")
    if not service.is_active:
        raise BadRequestError("Service is not available for booking")

    end_datetime = datetime.combine(payload.booking_date, payload.start_time) + timedelta(
        minutes=service.duration_minutes
    )
    if end_datetime.date() != payload.booking_date:
        raise BadRequestError("Booking duration must end on the requested date")

    booking = Booking(
        user_id=customer.id,
        service_id=service.id,
        booking_date=payload.booking_date,
        start_time=payload.start_time,
        end_time=end_datetime.time(),
        price_snapshot=service.price,
        notes=payload.notes,
        status=BookingStatus.PENDING,
    )
    db.add(booking)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        if _is_exclusion_violation(exc):
            raise BookingConflictError("Requested service time is no longer available") from exc
        raise
    db.refresh(booking)
    return booking
