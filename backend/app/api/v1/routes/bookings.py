"""Customer booking creation endpoint."""

from fastapi import APIRouter, status
from uuid import UUID
from app.api.deps import CurrentUser, require_booking_access
from app.models.booking import Booking
from app.core.exceptions import ResourceNotFoundError

from app.api.deps import CustomerUser, DBSession, PageDep
from app.core.pagination import paginate
from app.schemas.booking import BookingCreate, BookingResponse
from app.schemas.common import ERROR_RESPONSES, PaginatedResponse
from app.services.booking import create_booking
from app.services.booking_listing import build_customer_booking_list_statement

router = APIRouter(prefix="/bookings", tags=["bookings"])


@router.get("/{booking_id}", response_model=BookingResponse, responses=ERROR_RESPONSES)
def booking_details(booking_id: UUID, db: DBSession, user: CurrentUser) -> BookingResponse:
    """Return booking details to its owner or an administrator."""
    booking = db.get(Booking, booking_id)
    if booking is None:
        raise ResourceNotFoundError("Booking not found")
    require_booking_access(user, booking)
    return BookingResponse.model_validate(booking)


@router.get("", response_model=PaginatedResponse[BookingResponse], summary="List current customer bookings", responses=ERROR_RESPONSES)
def list_customer_bookings(db: DBSession, page: PageDep, customer: CustomerUser) -> PaginatedResponse[BookingResponse]:
    items, total, total_pages = paginate(db, build_customer_booking_list_statement(customer.id), page)
    return PaginatedResponse(items=[BookingResponse.model_validate(item) for item in items], total=total, page=page.page, page_size=page.page_size, total_pages=total_pages)


@router.post("", response_model=BookingResponse, status_code=status.HTTP_201_CREATED, summary="Create customer booking", responses=ERROR_RESPONSES)
def create_customer_booking(
    payload: BookingCreate,
    db: DBSession,
    customer: CustomerUser,
) -> BookingResponse:
    """Create a PENDING booking owned by the verified customer principal."""
    return BookingResponse.model_validate(create_booking(db, customer=customer, payload=payload))
