"""FastAPI application entry point."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.router import api_router
from app.core.config import get_settings
from app.core.exceptions import register_exception_handlers
from app.db.session import dispose_engine, get_engine
from app.schemas.common import HealthResponse

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(_application: FastAPI) -> AsyncIterator[None]:
    """Manage application startup diagnostics and clean database pool disposal."""
    active_settings = get_settings()
    if active_settings.is_database_configured:
        logger.info("Configured database target: %s", active_settings.safe_database_url)
        get_engine()
    else:
        logger.warning("Database connection is not configured in environment settings")

    try:
        yield
    finally:
        dispose_engine()


def create_app() -> FastAPI:
    """Create and configure the FastAPI application instance."""
    active_settings = get_settings()
    application = FastAPI(
        title=active_settings.app_name,
        version=active_settings.app_version,
        description=(
            "ServiceHub booking API. Authenticate with a short-lived bearer token from "
            "`POST /api/v1/auth/login`, then send `Authorization: Bearer <token>`. "
            "All errors use the `{error: {code, message, details}}` envelope."
        ),
        openapi_tags=[
            {"name": "authentication", "description": "Registration, login, and authenticated identity."},
            {"name": "services", "description": "Public service browsing and administrator catalog management."},
            {"name": "bookings", "description": "Customer booking creation and lifecycle operations."},
            {"name": "admin", "description": "Administrator reporting and filtered listings."},
            {"name": "health", "description": "Application and database health probes."},
        ],
        debug=active_settings.debug,
        openapi_url=f"{active_settings.api_v1_prefix}/openapi.json",
        docs_url="/docs",
        redoc_url="/redoc",
        lifespan=lifespan,
    )

    application.add_middleware(
        CORSMiddleware,
        allow_origins=[active_settings.frontend_url],
        # Bearer tokens are sent explicitly in Authorization headers; no browser
        # cookie credential mode is required for the current authentication design.
        allow_credentials=False,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    register_exception_handlers(application)

    application.include_router(api_router, prefix=active_settings.api_v1_prefix)

    @application.get("/", tags=["root"])
    def read_root() -> dict[str, str]:
        """Return basic API metadata and documentation links."""
        return {
            "message": f"Welcome to {active_settings.app_name}",
            "version": active_settings.app_version,
            "api_v1": active_settings.api_v1_prefix,
            "docs": "/docs",
            "health": f"{active_settings.api_v1_prefix}/health",
            "db_health": f"{active_settings.api_v1_prefix}/health/db",
        }

    @application.get("/health", response_model=HealthResponse, tags=["health"])
    def root_health_check() -> HealthResponse:
        """Unversioned health probe for infrastructure and container checks."""
        return HealthResponse(
            status="ok",
            service=active_settings.app_name,
            environment=active_settings.environment,
            version=active_settings.app_version,
        )

    return application


app = create_app()
