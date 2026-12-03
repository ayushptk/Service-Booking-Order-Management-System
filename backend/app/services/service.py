"""Service catalog query and mutation use cases."""

from uuid import UUID

from sqlalchemy import Select, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError, NotFoundError
from app.models.service import Service
from app.schemas.service import ServiceCreate, ServiceUpdate
from app.schemas.listing import ServiceListFilters


def create_service(db: Session, payload: ServiceCreate) -> Service:
    service = Service(**payload.model_dump())
    db.add(service)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise ConflictError("A service with this slug already exists") from exc
    db.refresh(service)
    return service


def list_active_services(db: Session, *, limit: int, offset: int, search: str | None) -> list[Service]:
    statement = select(Service).where(Service.is_active.is_(True))
    if search:
        term = f"%{search.strip()}%"
        statement = statement.where(or_(Service.name.ilike(term), Service.description.ilike(term)))
    return list(db.scalars(statement.order_by(Service.name).limit(limit).offset(offset)))


def build_service_list_statement(filters: ServiceListFilters, *, admin: bool) -> Select[tuple[Service]]:
    """Compose only validated filters and whitelisted sort columns into SQL."""
    statement = select(Service)
    if not admin:
        statement = statement.where(Service.is_active.is_(True))
    if filters.availability is not None:
        statement = statement.where(Service.is_active.is_(filters.availability))
    if filters.search:
        term = f"%{filters.search.strip()}%"
        statement = statement.where(or_(Service.name.ilike(term), Service.description.ilike(term)))
    if filters.min_price is not None:
        statement = statement.where(Service.price >= filters.min_price)
    if filters.max_price is not None:
        statement = statement.where(Service.price <= filters.max_price)
    sort_column = {"price": Service.price, "created_at": Service.created_at}[filters.sort_by]
    return statement.order_by(sort_column.asc() if filters.sort_order == "asc" else sort_column.desc(), Service.id)


def get_active_service(db: Session, service_id: UUID) -> Service:
    service = db.get(Service, service_id)
    if service is None or not service.is_active:
        raise NotFoundError("Service not found")
    return service


def get_service_for_admin(db: Session, service_id: UUID) -> Service:
    service = db.get(Service, service_id)
    if service is None:
        raise NotFoundError("Service not found")
    return service


def update_service(db: Session, service: Service, payload: ServiceUpdate) -> Service:
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(service, field, value)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise ConflictError("A service with this slug already exists") from exc
    db.refresh(service)
    return service


def deactivate_service(db: Session, service: Service) -> Service:
    service.is_active = False
    db.commit()
    db.refresh(service)
    return service
