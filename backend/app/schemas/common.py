"""Shared Pydantic schemas for consistent API responses and pagination."""

from typing import Any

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


class PaginationParams(BaseModel):
    """Validated pagination parameters for list endpoints."""

    limit: int = Field(default=20, ge=1, le=100)
    offset: int = Field(default=0, ge=0)
