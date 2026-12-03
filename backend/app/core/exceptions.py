"""Application exception hierarchy and FastAPI error handlers."""

import logging
from typing import Any

from fastapi import FastAPI, Request, status
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.core.config import redact_database_url

logger = logging.getLogger(__name__)


class AppException(Exception):
    """Base application exception rendered into a consistent JSON error envelope."""

    def __init__(
        self,
        message: str,
        *,
        status_code: int = status.HTTP_400_BAD_REQUEST,
        code: str = "APP_ERROR",
        details: Any = None,
        headers: dict[str, str] | None = None,
    ) -> None:
        self.message = message
        self.status_code = status_code
        self.code = code
        self.details = details
        self.headers = headers
        super().__init__(message)


class BadRequestError(AppException):
    """Raised when a request violates domain input rules."""

    def __init__(self, message: str = "Bad request", *, details: Any = None) -> None:
        super().__init__(
            message,
            status_code=status.HTTP_400_BAD_REQUEST,
            code="BAD_REQUEST",
            details=details,
        )


class UnauthorizedError(AppException):
    """Raised when authentication credentials are missing or invalid."""

    def __init__(
        self,
        message: str = "Authentication required",
        *,
        details: Any = None,
        headers: dict[str, str] | None = None,
    ) -> None:
        super().__init__(
            message,
            status_code=status.HTTP_401_UNAUTHORIZED,
            code="UNAUTHORIZED",
            details=details,
            headers=headers,
        )


class ForbiddenError(AppException):
    """Raised when an authenticated actor lacks permission for an action."""

    def __init__(self, message: str = "Permission denied", *, details: Any = None) -> None:
        super().__init__(
            message,
            status_code=status.HTTP_403_FORBIDDEN,
            code="FORBIDDEN",
            details=details,
        )


class NotFoundError(AppException):
    """Raised when a requested entity cannot be found."""

    def __init__(self, message: str = "Resource not found", *, details: Any = None) -> None:
        super().__init__(
            message,
            status_code=status.HTTP_404_NOT_FOUND,
            code="NOT_FOUND",
            details=details,
        )


class ResourceNotFoundError(NotFoundError):
    """Raised when a requested resource does not exist or is not visible."""


class ConflictError(AppException):
    """Raised on uniqueness or scheduling conflicts (e.g., overlapping bookings)."""

    def __init__(self, message: str = "Resource conflict", *, details: Any = None) -> None:
        super().__init__(
            message,
            status_code=status.HTTP_409_CONFLICT,
            code="CONFLICT",
            details=details,
        )


class ServiceUnavailableError(AppException):
    """Raised when a required backing dependency is temporarily unavailable."""

    def __init__(self, message: str = "Service unavailable", *, details: Any = None) -> None:
        super().__init__(
            message,
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            code="SERVICE_UNAVAILABLE",
            details=details,
        )


class DuplicateResourceError(ConflictError):
    """Raised when a unique resource attribute already exists."""


class InvalidBookingTransitionError(BadRequestError):
    """Raised when a requested booking lifecycle change violates the matrix."""


class BookingConflictError(ConflictError):
    """Raised when PostgreSQL rejects a conflicting booking time interval."""


class PermissionDeniedError(ForbiddenError):
    """Raised when an authenticated principal lacks resource-level permission."""


def _error_payload(code: str, message: str, details: Any = None) -> dict[str, Any]:
    return {
        "error": {
            "code": code,
            "message": message,
            "details": details,
        }
    }


def register_exception_handlers(app: FastAPI) -> None:
    """Register global exception handlers so all API errors share one envelope."""

    @app.exception_handler(AppException)
    async def handle_app_exception(_request: Request, exc: AppException) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content=jsonable_encoder(_error_payload(exc.code, exc.message, exc.details)),
            headers=exc.headers,
        )

    @app.exception_handler(RequestValidationError)
    async def handle_validation_exception(
        _request: Request,
        exc: RequestValidationError,
    ) -> JSONResponse:
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            content=jsonable_encoder(
                _error_payload(
                    code="VALIDATION_ERROR",
                    message="Request validation failed",
                    details=[{"loc": error["loc"], "type": error["type"], "msg": error["msg"]} for error in exc.errors()],
                )
            ),
        )

    @app.exception_handler(StarletteHTTPException)
    async def handle_http_exception(
        _request: Request,
        exc: StarletteHTTPException,
    ) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content=jsonable_encoder(
                _error_payload(
                    code=f"HTTP_{exc.status_code}",
                    message=str(exc.detail),
                )
            ),
        )

    @app.exception_handler(Exception)
    async def handle_unexpected_exception(
        _request: Request,
        exc: Exception,
    ) -> JSONResponse:
        logger.error(
            "Unhandled application error (%s)",
            type(exc).__name__,
        )
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content=_error_payload(
                code="INTERNAL_SERVER_ERROR",
                message="An unexpected internal error occurred",
            ),
        )
