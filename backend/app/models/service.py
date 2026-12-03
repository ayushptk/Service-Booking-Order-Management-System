"""Service catalog ORM entity."""

from __future__ import annotations

from decimal import Decimal
from uuid import UUID, uuid4

from sqlalchemy import Boolean, CheckConstraint, Index, Integer, Numeric, String, Text, text
from sqlalchemy.orm import Mapped, relationship, mapped_column
from sqlalchemy.types import Uuid

from app.db.base import Base
from app.models.mixins import TimestampMixin


class Service(TimestampMixin, Base):
    """A bookable catalog service with its current price and duration."""

    __tablename__ = "services"
    __table_args__ = (
        CheckConstraint("length(btrim(name)) >= 2", name="name_nonempty"),
        CheckConstraint("slug ~ '^[a-z0-9]+(?:-[a-z0-9]+)*$'", name="slug_format"),
        CheckConstraint("price >= 0", name="price_nonneg"),
        CheckConstraint("duration_minutes > 0 AND duration_minutes <= 1440", name="duration_valid"),
        Index("uq_services_slug", "slug", unique=True),
        Index(
            "idx_services_active_name",
            "name",
            postgresql_where=text("is_active = TRUE"),
            sqlite_where=text("is_active = 1"),
        ),
    )

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    name: Mapped[str] = mapped_column(String(150), nullable=False)
    slug: Mapped[str] = mapped_column(String(160), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    price: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    duration_minutes: Mapped[int] = mapped_column(Integer, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default="true")

    bookings: Mapped[list["Booking"]] = relationship(back_populates="service", passive_deletes=True)
