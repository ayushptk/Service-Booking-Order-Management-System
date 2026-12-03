"""Public service browsing and administrator catalog management."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query, status

from app.api.deps import AdminUser, DBSession, PaginationDep
from app.api.deps import PageDep
from app.core.pagination import paginate
from app.schemas.common import PaginatedResponse
from app.schemas.listing import ServiceListFilters
from app.services.service import build_service_list_statement
from app.schemas.service import ServiceCreate, ServiceListResponse, ServiceResponse, ServiceUpdate
from app.services.service import (
    create_service,
    deactivate_service,
    get_active_service,
    get_service_for_admin,
    list_active_services,
    update_service,
)

router = APIRouter(prefix="/services", tags=["services"])


@router.get("", response_model=PaginatedResponse[ServiceResponse])
def list_services(
    db: DBSession,
    pagination: PageDep,
    filters: Annotated[ServiceListFilters, Query()],
) -> PaginatedResponse[ServiceResponse]:
    """List active services for any visitor, optionally by name/description search."""
    services, total, pages = paginate(db, build_service_list_statement(filters, admin=False), pagination)
    return PaginatedResponse(
        items=[ServiceResponse.model_validate(service) for service in services],
        total=total, total_pages=pages, page=pagination.page, page_size=pagination.page_size,
    )


@router.get("/{service_id}", response_model=ServiceResponse)
def get_service(service_id: UUID, db: DBSession) -> ServiceResponse:
    return ServiceResponse.model_validate(get_active_service(db, service_id))


@router.post("", response_model=ServiceResponse, status_code=status.HTTP_201_CREATED)
def create_catalog_service(payload: ServiceCreate, db: DBSession, _admin: AdminUser) -> ServiceResponse:
    return ServiceResponse.model_validate(create_service(db, payload))


@router.patch("/{service_id}", response_model=ServiceResponse)
def patch_service(service_id: UUID, payload: ServiceUpdate, db: DBSession, _admin: AdminUser) -> ServiceResponse:
    return ServiceResponse.model_validate(update_service(db, get_service_for_admin(db, service_id), payload))


@router.delete("/{service_id}", response_model=ServiceResponse)
def remove_service(service_id: UUID, db: DBSession, _admin: AdminUser) -> ServiceResponse:
    """Soft-deactivate the catalog entry without erasing historical bookings."""
    return ServiceResponse.model_validate(deactivate_service(db, get_service_for_admin(db, service_id)))
