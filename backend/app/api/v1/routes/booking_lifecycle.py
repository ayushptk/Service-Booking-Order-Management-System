"""Admin lifecycle controls and customer cancellation endpoint."""

from uuid import UUID

from fastapi import APIRouter

from app.api.deps import AdminUser, CustomerUser, DBSession
from app.schemas.booking import BookingResponse
from app.schemas.booking_lifecycle import BookingStatusUpdate
from app.schemas.common import ERROR_RESPONSES
from app.services.booking_lifecycle import cancel_booking, transition_booking

router = APIRouter(prefix="/bookings", tags=["bookings"])


@router.patch("/{booking_id}/status", response_model=BookingResponse, summary="Update booking status (admin)", responses=ERROR_RESPONSES)
def update_booking_status(
    booking_id: UUID, payload: BookingStatusUpdate, db: DBSession, _admin: AdminUser
) -> BookingResponse:
    return BookingResponse.model_validate(transition_booking(db, booking_id=booking_id, target=payload.status))


@router.post("/{booking_id}/cancel", response_model=BookingResponse, summary="Cancel own booking", responses=ERROR_RESPONSES)
def cancel_customer_booking(booking_id: UUID, db: DBSession, customer: CustomerUser) -> BookingResponse:
    return BookingResponse.model_validate(cancel_booking(db, booking_id=booking_id, customer=customer))
