"""Administrator paginated catalog and booking reporting endpoints."""

from fastapi import APIRouter, Depends

from app.api.deps import AdminUser, DBSession, PageDep
from app.core.pagination import paginate
from app.schemas.booking import BookingResponse
from app.schemas.common import PaginatedResponse
from app.schemas.listing import BookingListFilters, ServiceListFilters
from app.schemas.service import ServiceResponse
from app.services.booking_listing import build_booking_list_statement
from app.services.service import build_service_list_statement

router = APIRouter(prefix="/admin", tags=["admin"])


@router.get("/services", response_model=PaginatedResponse[ServiceResponse])
def list_all_services(
    db: DBSession, page: PageDep, _admin: AdminUser, filters: ServiceListFilters = Depends()
) -> PaginatedResponse[ServiceResponse]:
    items, total, total_pages = paginate(db, build_service_list_statement(filters, admin=True), page)
    return PaginatedResponse(items=[ServiceResponse.model_validate(item) for item in items], total=total, page=page.page, page_size=page.page_size, total_pages=total_pages)


@router.get("/bookings", response_model=PaginatedResponse[BookingResponse])
def list_bookings(
    db: DBSession, page: PageDep, _admin: AdminUser, filters: BookingListFilters = Depends()
) -> PaginatedResponse[BookingResponse]:
    items, total, total_pages = paginate(db, build_booking_list_statement(filters), page)
    return PaginatedResponse(items=[BookingResponse.model_validate(item) for item in items], total=total, page=page.page, page_size=page.page_size, total_pages=total_pages)
