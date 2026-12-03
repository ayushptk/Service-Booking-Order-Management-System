"""Enumerations persisted by the Serviceshub database."""

from enum import Enum


class UserRole(str, Enum):
    """Roles available to an application user."""

    CUSTOMER = "CUSTOMER"
    ADMIN = "ADMIN"


class BookingStatus(str, Enum):
    """The lifecycle states for a booking."""

    PENDING = "PENDING"
    CONFIRMED = "CONFIRMED"
    IN_PROGRESS = "IN_PROGRESS"
    COMPLETED = "COMPLETED"
    CANCELLED = "CANCELLED"
