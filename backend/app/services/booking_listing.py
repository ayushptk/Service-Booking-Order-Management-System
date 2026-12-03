"""Admin booking list query composition."""

from sqlalchemy import Select, select

from app.models.booking import Booking
from app.schemas.listing import BookingListFilters


def build_booking_list_statement(filters: BookingListFilters) -> Select[tuple[Booking]]:
    statement = select(Booking)
    if filters.status is not None:
        statement = statement.where(Booking.status == filters.status)
    if filters.date_from is not None:
        statement = statement.where(Booking.booking_date >= filters.date_from)
    if filters.date_to is not None:
        statement = statement.where(Booking.booking_date <= filters.date_to)
    if filters.customer_id is not None:
        statement = statement.where(Booking.user_id == filters.customer_id)
    sort_column = {"booking_date": Booking.booking_date, "created_at": Booking.created_at}[filters.sort_by]
    return statement.order_by(sort_column.asc() if filters.sort_order == "asc" else sort_column.desc())


def build_customer_booking_list_statement(customer_id: object) -> Select[tuple[Booking]]:
    """Scope customer history in SQL, never after records have been loaded."""
    return select(Booking).where(Booking.user_id == customer_id).order_by(Booking.created_at.desc(), Booking.id)
