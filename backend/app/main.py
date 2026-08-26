"""
AI Excel Studio — FastAPI Application Entry Point.

This module creates and configures the FastAPI application instance,
including middleware, exception handlers, CORS, and route registration.
"""

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.routes import (
    ai,
    cleaning,
    diagnostics,
    export,
    files,
    health,
    ingestion,
    jobs,
    places,
    projects,
    templates,
    workbooks,
)
from app.application.services.workspace_service import WorkspaceService
from app.core.config import settings
from app.core.exceptions import AppError
from app.core.logging import get_logger, setup_logging
from app.infrastructure.database.engine import init_db
from app.infrastructure.database.session import async_session_factory
from app.infrastructure.filesystem.cleanup_service import CleanupService

logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncGenerator[None, None]:
    """Application lifespan — startup and shutdown events."""
    setup_logging()
    logger.info(
        "AI Excel Studio backend starting",
        version="0.1.0",
        env=settings.APP_ENV,
    )

    # Initialize database tables and bootstrap default workspace
    await init_db()
    async with async_session_factory() as session:
        await WorkspaceService.get_or_create_default_workspace(session)

    # Execute non-destructive startup temp cleanup
    CleanupService.run_startup_cleanup()

    # Register deterministic tools for AI orchestration
    from app.tools.cleaning_tools import register_cleaning_tools
    from app.tools.excel_tools import register_excel_tools
    from app.tools.export_tools import register_export_tools
    from app.tools.ingestion_tools import register_ingestion_tools
    from app.tools.places_tools import register_places_tools
    from app.tools.template_tools import register_template_tools

    register_excel_tools()
    register_ingestion_tools()
    register_cleaning_tools()
    register_places_tools()
    register_template_tools()
    register_export_tools()

    yield
    logger.info("AI Excel Studio backend shutting down")


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""
    application = FastAPI(
        title="AI Excel Studio",
        description="AI-powered spreadsheet automation backend",
        version="0.1.0",
        docs_url="/api/docs" if settings.APP_ENV == "development" else None,
        redoc_url="/api/redoc" if settings.APP_ENV == "development" else None,
        lifespan=lifespan,
    )

    # --- CORS ---
    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.CORS_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # --- Exception Handlers ---
    @application.exception_handler(AppError)
    async def app_exception_handler(_request: Request, exc: AppError) -> JSONResponse:
        """Handle application-level exceptions with structured error response."""
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "error": {
                    "code": exc.error_code,
                    "message": exc.message,
                    "details": exc.details,
                }
            },
        )

    @application.exception_handler(Exception)
    async def generic_exception_handler(
        _request: Request, exc: Exception
    ) -> JSONResponse:
        """Handle unexpected exceptions — log details, return safe message."""
        logger.error("Unhandled exception", exc_info=exc)
        return JSONResponse(
            status_code=500,
            content={
                "error": {
                    "code": "INTERNAL_ERROR",
                    "message": "An unexpected error occurred. Please try again.",
                    "details": {},
                }
            },
        )

    # --- Routes ---
    application.include_router(health.router, prefix="/api/v1", tags=["Health"])
    application.include_router(projects.router, prefix="/api/v1", tags=["Projects"])
    application.include_router(files.router, prefix="/api/v1", tags=["Files"])
    application.include_router(workbooks.router, prefix="/api/v1", tags=["Workbooks"])
    application.include_router(ai.router, prefix="/api/v1", tags=["AI"])
    application.include_router(jobs.router, prefix="/api/v1", tags=["Jobs"])
    application.include_router(ingestion.router, prefix="/api/v1", tags=["Ingestion"])
    application.include_router(cleaning.router, prefix="/api/v1", tags=["Cleaning"])
    application.include_router(places.router, prefix="/api/v1", tags=["Places"])
    application.include_router(templates.router, prefix="/api/v1", tags=["Templates"])
    application.include_router(export.router, prefix="/api/v1", tags=["Export"])
    application.include_router(diagnostics.router, prefix="/api/v1", tags=["Diagnostics"])

    return application


# Application instance
app: Any = create_app()
