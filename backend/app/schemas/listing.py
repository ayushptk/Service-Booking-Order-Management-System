"""Whitelisted query parameters shared by catalog and booking list endpoints."""

from datetime import date
from decimal import Decimal
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field, model_validator

from app.models.enums import BookingStatus


class ServiceListFilters(BaseModel):
    search: str | None = Field(default=None, min_length=1, max_length=100)
    min_price: Decimal | None = Field(default=None, ge=0, max_digits=10, decimal_places=2)
    max_price: Decimal | None = Field(default=None, ge=0, max_digits=10, decimal_places=2)
    availability: bool | None = None
    sort_by: Literal["price", "created_at"] = "created_at"
    sort_order: Literal["asc", "desc"] = "desc"

    @model_validator(mode="after")
    def valid_price_range(self) -> "ServiceListFilters":
        if self.min_price is not None and self.max_price is not None and self.min_price > self.max_price:
            raise ValueError("min_price must not exceed max_price")
        return self


class BookingListFilters(BaseModel):
    status: BookingStatus | None = None
    date_from: date | None = None
    date_to: date | None = None
    customer_id: UUID | None = None
    sort_by: Literal["booking_date", "created_at"] = "booking_date"
    sort_order: Literal["asc", "desc"] = "desc"

    @model_validator(mode="after")
    def valid_date_range(self) -> "BookingListFilters":
        if self.date_from is not None and self.date_to is not None and self.date_from > self.date_to:
            raise ValueError("date_from must not exceed date_to")
        return self
