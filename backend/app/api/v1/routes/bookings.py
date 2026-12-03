"""Customer booking creation endpoint."""

from fastapi import APIRouter, status

from app.api.deps import CustomerUser, DBSession
from app.schemas.booking import BookingCreate, BookingResponse
from app.schemas.common import ERROR_RESPONSES
from app.services.booking import create_booking

router = APIRouter(prefix="/bookings", tags=["bookings"])


@router.post("", response_model=BookingResponse, status_code=status.HTTP_201_CREATED, summary="Create customer booking", responses=ERROR_RESPONSES)
def create_customer_booking(
    payload: BookingCreate,
    db: DBSession,
    customer: CustomerUser,
) -> BookingResponse:
    """Create a PENDING booking owned by the verified customer principal."""
    return BookingResponse.model_validate(create_booking(db, customer=customer, payload=payload))
