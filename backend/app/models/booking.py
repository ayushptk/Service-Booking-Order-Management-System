"""Booking ORM entity and PostgreSQL scheduling guarantees."""

from __future__ import annotations

from datetime import date, time
from decimal import Decimal
from uuid import UUID, uuid4

from sqlalchemy import CheckConstraint, Date, Enum, ForeignKey, Index, Numeric, Text, Time, event, inspect, text
from sqlalchemy.dialects.postgresql import ExcludeConstraint
from sqlalchemy.orm import Mapped, relationship, mapped_column
from sqlalchemy.types import Uuid

from app.db.base import Base
from app.models.enums import BookingStatus
from app.models.mixins import TimestampMixin


class Booking(TimestampMixin, Base):
    """A scheduled service reservation with an immutable charged-price snapshot."""

    __tablename__ = "bookings"
    __table_args__ = (
        CheckConstraint("end_time > start_time", name="time_order"),
        CheckConstraint("price_snapshot >= 0", name="price_nonneg"),
        Index("idx_bookings_user_date", "user_id", text("booking_date DESC"), text("start_time DESC")),
        Index("idx_bookings_service_date_status", "service_id", "booking_date", "status"),
        ExcludeConstraint(
            ("service_id", "="),
            (text("tsrange(booking_date + start_time, booking_date + end_time, '[)')"), "&&"),
            where=text("status <> 'CANCELLED'"),
            name="excl_bookings_no_overlap",
            using="gist",
        ),
    )

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    user_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    service_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("services.id", ondelete="RESTRICT"), nullable=False
    )
    booking_date: Mapped[date] = mapped_column(Date, nullable=False)
    start_time: Mapped[time] = mapped_column(Time, nullable=False)
    end_time: Mapped[time] = mapped_column(Time, nullable=False)
    price_snapshot: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[BookingStatus] = mapped_column(
        Enum(BookingStatus, name="booking_status", native_enum=True, create_constraint=True),
        nullable=False,
        default=BookingStatus.PENDING,
        server_default=BookingStatus.PENDING.value,
    )

    user: Mapped["User"] = relationship(back_populates="bookings")
    service: Mapped["Service"] = relationship(back_populates="bookings")


@event.listens_for(Booking, "before_update")
def _prevent_price_snapshot_change(_mapper: object, _connection: object, target: Booking) -> None:
    """Disallow ORM updates that would rewrite historical booking revenue."""
    if inspect(target).attrs.price_snapshot.history.has_changes():
        raise ValueError("price_snapshot is immutable after booking creation")
