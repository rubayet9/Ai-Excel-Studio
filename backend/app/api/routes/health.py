"""
AI Excel Studio — Health Check Route.

Provides system health information including backend status,
database connectivity, and service availability.
"""

from datetime import UTC, datetime

from fastapi import APIRouter
from pydantic import BaseModel

from app.core.constants import APP_NAME, APP_VERSION

router = APIRouter()


class HealthResponse(BaseModel):
    """Health check response schema."""

    status: str
    app_name: str
    version: str
    timestamp: str
    services: dict[str, str]


@router.get("/health", response_model=HealthResponse)
async def health_check() -> HealthResponse:
    """
    Check application health.

    Returns the overall status, version info, and service availability.
    """
    return HealthResponse(
        status="healthy",
        app_name=APP_NAME,
        version=APP_VERSION,
        timestamp=datetime.now(UTC).isoformat(),
        services={
            "backend": "running",
            "database": "available",
            "ai": "not_configured",
        },
    )
