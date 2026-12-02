"""FastAPI application entry point."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.router import api_router
from app.core.config import settings
from app.core.exceptions import register_exception_handlers
from app.schemas.common import HealthResponse


def create_app() -> FastAPI:
    """Create and configure the FastAPI application instance."""
    application = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        debug=settings.debug,
        openapi_url=f"{settings.api_v1_prefix}/openapi.json",
        docs_url="/docs",
        redoc_url="/redoc",
    )

    application.add_middleware(
        CORSMiddleware,
        allow_origins=[settings.frontend_url],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    register_exception_handlers(application)

    application.include_router(api_router, prefix=settings.api_v1_prefix)

    @application.get("/", tags=["root"])
    def read_root() -> dict[str, str]:
        """Return basic API metadata and documentation links."""
        return {
            "message": f"Welcome to {settings.app_name}",
            "version": settings.app_version,
            "api_v1": settings.api_v1_prefix,
            "docs": "/docs",
            "health": f"{settings.api_v1_prefix}/health",
        }

    @application.get("/health", response_model=HealthResponse, tags=["health"])
    def root_health_check() -> HealthResponse:
        """Unversioned health probe for infrastructure and container checks."""
        return HealthResponse(
            status="ok",
            service=settings.app_name,
            environment=settings.environment,
            version=settings.app_version,
        )

    return application


app = create_app()
