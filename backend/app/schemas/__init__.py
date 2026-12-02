"""Shared Pydantic schemas."""

from app.schemas.common import (
    ErrorDetail,
    ErrorResponse,
    HealthResponse,
    MessageResponse,
    PaginationParams,
)

__all__ = [
    "ErrorDetail",
    "ErrorResponse",
    "HealthResponse",
    "MessageResponse",
    "PaginationParams",
]
