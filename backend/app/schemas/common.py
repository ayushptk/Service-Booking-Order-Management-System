"""Shared Pydantic schemas for consistent API responses and pagination."""

from typing import Any, Generic, TypeVar

from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    """Standard health check payload."""

    status: str = "ok"
    service: str
    environment: str
    version: str


class DatabaseHealthResponse(HealthResponse):
    """Health check payload including database connectivity state."""

    database: str = "connected"


class MessageResponse(BaseModel):
    """Standard message response payload."""

    message: str


class ErrorDetail(BaseModel):
    """Structured error body returned by global exception handlers."""

    code: str
    message: str
    details: Any = None


class ErrorResponse(BaseModel):
    """Top-level error response envelope."""

    error: ErrorDetail


ERROR_RESPONSES = {
    400: {"model": ErrorResponse, "description": "Invalid request or business-rule violation."},
    401: {"model": ErrorResponse, "description": "Missing, expired, or invalid authentication credentials."},
    403: {"model": ErrorResponse, "description": "Authenticated principal lacks required permission."},
    404: {"model": ErrorResponse, "description": "Requested resource was not found or is unavailable."},
    409: {"model": ErrorResponse, "description": "Duplicate resource or concurrent booking conflict."},
    422: {"model": ErrorResponse, "description": "Request schema validation failed."},
    500: {"model": ErrorResponse, "description": "Unexpected server error; no internal details are exposed."},
}


class PaginationParams(BaseModel):
    """Validated pagination parameters for list endpoints."""

    limit: int = Field(default=20, ge=1, le=100)
    offset: int = Field(default=0, ge=0)


class PageParams(BaseModel):
    """Bounded one-based pagination parameters for collection endpoints."""

    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=20, ge=1, le=100)

    @property
    def offset(self) -> int:
        return (self.page - 1) * self.page_size


ItemT = TypeVar("ItemT")


class PaginatedResponse(BaseModel, Generic[ItemT]):
    """Consistent database-backed paginated collection response."""

    items: list[ItemT]
    total: int
    page: int
    page_size: int
    total_pages: int
