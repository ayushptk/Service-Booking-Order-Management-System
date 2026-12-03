"""Booking status transition request schema."""

from pydantic import BaseModel, ConfigDict

from app.models.enums import BookingStatus


class BookingStatusUpdate(BaseModel):
    """Admin-selected target state; server validates the transition."""

    model_config = ConfigDict(extra="forbid")
    status: BookingStatus
