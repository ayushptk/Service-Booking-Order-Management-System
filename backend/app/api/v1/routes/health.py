"""Health check endpoints for API v1."""

from fastapi import APIRouter

from app.api.deps import DBSession, SettingsDep
from app.db.session import check_db_connection
from app.schemas.common import DatabaseHealthResponse, HealthResponse

router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthResponse)
def health_check(settings: SettingsDep) -> HealthResponse:
    """Return service health metadata using injected application settings."""
    return HealthResponse(
        status="ok",
        service=settings.app_name,
        environment=settings.environment,
        version=settings.app_version,
    )


@router.get("/health/db", response_model=DatabaseHealthResponse)
def database_health_check(settings: SettingsDep, db: DBSession) -> DatabaseHealthResponse:
    """Verify PostgreSQL database connectivity and session lifecycle."""
    check_db_connection(db)
    return DatabaseHealthResponse(
        status="ok",
        service=settings.app_name,
        environment=settings.environment,
        version=settings.app_version,
        database="connected",
    )
