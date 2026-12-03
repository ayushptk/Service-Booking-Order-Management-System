"""Booking creation and safe response schemas."""

from datetime import date, datetime, time
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models.enums import BookingStatus


class BookingCreate(BaseModel):
    """Customer-supplied scheduling data; ownership, price, and status are server-controlled."""

    model_config = ConfigDict(extra="forbid")
    service_id: UUID
    booking_date: date
    start_time: time
    notes: str | None = Field(default=None, max_length=2000)

    @field_validator("booking_date")
    @classmethod
    def booking_date_must_not_be_past(cls, value: date) -> date:
        if value < date.today():
            raise ValueError("booking_date must be today or later")
        return value


class BookingResponse(BaseModel):
    """Safe booking representation; it intentionally omits password or user credential data."""

    model_config = ConfigDict(from_attributes=True)
    id: UUID
    user_id: UUID
    service_id: UUID
    booking_date: date
    start_time: time
    end_time: time
    price_snapshot: Decimal
    notes: str | None
    status: BookingStatus
    created_at: datetime
    updated_at: datetime
