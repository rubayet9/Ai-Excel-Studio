"""
AI Excel Studio — Google Places API Routes.

Endpoints for compliant business and lead search via Google Places (New) API,
exporting lead tables to Excel workbooks with full versioning, and configuration checks.
"""

from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_db_session
from app.application.services.excel_service import ExcelService
from app.application.services.places_policy_service import PlacesPolicyService
from app.application.services.places_service import PlacesService
from app.core.exceptions import AppError
from app.infrastructure.database.models.workbook import WorkbookVersion
from app.infrastructure.database.repositories.file_repo import FileRepository, WorkbookRepository
from app.infrastructure.database.repositories.project_repo import ProjectRepository
from app.infrastructure.filesystem.file_service import FileService
from app.infrastructure.filesystem.path_service import PathService

router = APIRouter()


# ----------------------------------------------------------------------
# Request / Response Schemas
# ----------------------------------------------------------------------

class PlacesSearchRequest(BaseModel):
    query: str = Field(..., min_length=2, max_length=255, description="Search query or keyword")
    max_results: int = Field(default=20, ge=1, le=20, description="Max results (1-20)")
    included_type: str | None = Field(default=None, description="Optional Google Places type filter")
    latitude: float | None = Field(default=None, description="Optional center latitude")
    longitude: float | None = Field(default=None, description="Optional center longitude")
    radius_meters: float | None = Field(default=5000.0, ge=100.0, le=50000.0, description="Nearby search radius in meters")


class PlacesExportRequest(BaseModel):
    project_id: int = Field(..., description="Project ID")
    workbook_id: int | None = Field(default=None, description="Existing workbook ID to append into, or None for new workbook")
    workbook_name: str | None = Field(default="Places_Leads", description="Name for newly created workbook")
    sheet_name: str = Field(default="Leads", description="Sheet name to write leads into")
    places: list[dict[str, Any]] = Field(..., min_length=1, description="List of place items to export")


# ----------------------------------------------------------------------
# API Endpoints
# ----------------------------------------------------------------------

@router.get("/places/config", status_code=status.HTTP_200_OK)
async def get_places_config() -> dict[str, Any]:
    """Check if Google Places API is configured."""
    return {
        "is_configured": PlacesService.is_configured(),
        "attribution": PlacesPolicyService.get_attribution(),
    }


@router.post("/places/search", status_code=status.HTTP_200_OK)
async def search_places(request: PlacesSearchRequest) -> dict[str, Any]:
    """Search Google Places by text query or geographical coordinates."""
    try:
        if request.latitude is not None and request.longitude is not None:
            places = await PlacesService.search_nearby(
                latitude=request.latitude,
                longitude=request.longitude,
                radius_meters=request.radius_meters or 5000.0,
                max_results=request.max_results,
            )
        else:
            places = await PlacesService.search_text(
                query=request.query,
                max_results=request.max_results,
                included_type=request.included_type,
            )

        return {
            "success": True,
            "query": request.query,
            "total_results": len(places),
            "places": places,
            "attribution": PlacesPolicyService.get_attribution(),
        }
    except AppError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(exc)) from exc


@router.post("/places/export-to-workbook", status_code=status.HTTP_201_CREATED)
async def export_places_to_workbook(
    request: PlacesExportRequest,
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> dict[str, Any]:
    """
    Export search place results into an Excel workbook.
    If workbook_id is provided, updates or adds the leads sheet to that workbook with a new version snapshot.
    If workbook_id is null, creates a brand-new workbook.
    """
    proj_repo = ProjectRepository(session)
    project = await proj_repo.get_by_id(request.project_id)
    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Project with ID {request.project_id} not found.",
        )

    wb_repo = WorkbookRepository(session)
    file_repo = FileRepository(session)

    try:
        if request.workbook_id:
            # Append / Update existing workbook
            workbook = await wb_repo.get_with_versions(request.workbook_id)
            if not workbook:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Workbook with ID {request.workbook_id} not found.",
                )

            file_record = await file_repo.get_by_id(workbook.file_id)
            if not file_record:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Underlying file with ID {workbook.file_id} not found.",
                )

            file_path = Path(file_record.path)
            PlacesService.populate_leads_sheet(
                places=request.places,
                file_path=file_path,
                sheet_name=request.sheet_name,
            )

            # Update SHA-256 and size
            file_record.sha256 = hashlib.sha256(file_path.read_bytes()).hexdigest()
            file_record.size_bytes = file_path.stat().st_size

            # Create WorkbookVersion
            next_ver = (len(workbook.versions) + 1) if workbook.versions else 1
            version = WorkbookVersion(
                workbook_id=workbook.id,
                version_number=next_ver,
                file_id=workbook.file_id,
                change_summary=f"Exported {len(request.places)} Google Places leads to '{request.sheet_name}'",
            )
            session.add(version)
            await session.flush()

            preview = ExcelService.get_preview(file_path, sheet=request.sheet_name, page=1, page_size=50)

            return {
                "success": True,
                "workbook_id": workbook.id,
                "workbook_name": workbook.name,
                "sheet_name": request.sheet_name,
                "version_number": next_ver,
                "exported_count": len(request.places),
                "preview": preview,
                "attribution": PlacesPolicyService.get_attribution(),
            }
        else:
            # Create new workbook
            working_dir = PathService.get_project_working_dir(project.uuid)
            wb_name = request.workbook_name or "Places_Leads"
            file_name = wb_name if wb_name.endswith(".xlsx") else f"{wb_name}.xlsx"
            file_path = working_dir / file_name

            PlacesService.populate_leads_sheet(
                places=request.places,
                file_path=file_path,
                sheet_name=request.sheet_name,
            )

            # Save File DB record
            file_record = await FileService.save_generated_file(
                session=session,
                project=project,
                filename=file_name,
                file_bytes=file_path.read_bytes(),
                source_type="generated",
            )

            # Create Workbook DB record
            created_wb = await wb_repo.create(
                project_id=request.project_id,
                file_id=file_record.id,
                name=wb_name.replace(".xlsx", ""),
                format="xlsx",
                sheet_count=1,
            )

            # Create Initial Version
            await wb_repo.create_version(
                workbook_id=created_wb.id,
                file_id=file_record.id,
                version_number=1,
                change_summary=f"Initial workbook from Google Places ({len(request.places)} leads)",
            )
            await session.commit()

            preview = ExcelService.get_preview(Path(file_record.path), sheet=request.sheet_name, page=1, page_size=50)

            return {
                "success": True,
                "workbook_id": created_wb.id,
                "workbook_name": created_wb.name,
                "sheet_name": request.sheet_name,
                "version_number": 1,
                "exported_count": len(request.places),
                "preview": preview,
                "attribution": PlacesPolicyService.get_attribution(),
            }
    except AppError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(exc)) from exc
