"""
AI Excel Studio — Export API Routes.

Endpoints for exporting Excel workbooks and sheets into multiple formats (CSV, TSV, JSON, PDF, HTML, XLSX)
with SHA-256 integrity tracking, file persistence, and download streaming.
"""

from __future__ import annotations

from pathlib import Path
from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_db_session
from app.application.services.export_service import ExportService
from app.core.exceptions import AppError
from app.infrastructure.database.models.export import Export
from app.infrastructure.database.repositories.file_repo import FileRepository, WorkbookRepository
from app.infrastructure.database.repositories.project_repo import ProjectRepository
from app.infrastructure.filesystem.file_service import FileService
from app.infrastructure.filesystem.path_service import PathService

router = APIRouter()

MIME_MAP: dict[str, str] = {
    "xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    "csv": "text/csv; charset=utf-8",
    "tsv": "text/tab-separated-values; charset=utf-8",
    "json": "application/json; charset=utf-8",
    "html": "text/html; charset=utf-8",
    "pdf": "application/pdf",
}


# ----------------------------------------------------------------------
# Request / Response Schemas
# ----------------------------------------------------------------------

class ExportRequest(BaseModel):
    format: str = Field(..., description="Export format: 'xlsx', 'csv', 'tsv', 'json', 'pdf', 'html'")
    sheet_name: str | None = Field(default=None, description="Specific sheet to export (default: first sheet)")
    title: str | None = Field(default=None, description="Optional title for PDF / HTML reports")
    job_id: int | None = Field(default=None, description="Optional associated job ID")


# ----------------------------------------------------------------------
# API Endpoints
# ----------------------------------------------------------------------

@router.post("/workbooks/{workbook_id}/export", status_code=status.HTTP_201_CREATED)
async def export_workbook(
    workbook_id: int,
    request: ExportRequest,
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> dict[str, Any]:
    """
    Export a workbook or sheet into the requested format (CSV, TSV, JSON, PDF, HTML, XLSX).
    Saves the artifact into the project exports directory and records it in the database.
    """
    wb_repo = WorkbookRepository(session)
    workbook = await wb_repo.get_by_id(workbook_id)
    if not workbook:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Workbook with ID {workbook_id} not found.",
        )

    proj_repo = ProjectRepository(session)
    project = await proj_repo.get_by_id(workbook.project_id)
    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Associated project with ID {workbook.project_id} not found.",
        )

    file_repo = FileRepository(session)
    source_file = await file_repo.get_by_id(workbook.file_id)
    if not source_file:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Source file with ID {workbook.file_id} not found.",
        )

    source_path = Path(source_file.path)
    fmt = request.format.lower().strip().lstrip(".")
    sheet_suffix = f"_{request.sheet_name}" if request.sheet_name else ""
    out_filename = f"{workbook.name}{sheet_suffix}.{fmt}"

    exports_dir = PathService.get_project_exports_dir(project.uuid)
    temp_target_path = exports_dir / out_filename

    try:
        ExportService.export_workbook(
            file_path=source_path,
            export_format=fmt,
            target_path=temp_target_path,
            sheet_name=request.sheet_name,
            title=request.title,
        )

        file_bytes = temp_target_path.read_bytes()
        mime_type = MIME_MAP.get(fmt, "application/octet-stream")

        # Save File DB record
        file_record = await FileService.save_generated_file(
            session=session,
            project=project,
            filename=out_filename,
            file_bytes=file_bytes,
            mime_type=mime_type,
            source_type="export",
        )

        # Save Export DB record
        export_record = Export(
            file_id=file_record.id,
            job_id=request.job_id,
            format=fmt,
            export_settings_json={
                "sheet_name": request.sheet_name,
                "title": request.title,
                "original_workbook_id": workbook.id,
                "original_workbook_name": workbook.name,
            },
        )
        session.add(export_record)
        await session.commit()
        await session.refresh(export_record)

        return {
            "success": True,
            "export_id": export_record.id,
            "file_id": file_record.id,
            "filename": out_filename,
            "format": fmt,
            "size_bytes": len(file_bytes),
            "sha256": file_record.sha256,
            "download_url": f"/api/v1/exports/{export_record.id}/download",
        }
    except AppError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(exc)) from exc


@router.get("/exports/{export_id}/download")
async def download_export(
    export_id: int,
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> FileResponse:
    """Download an exported artifact file."""
    stmt = select(Export).where(Export.id == export_id)
    result = await session.execute(stmt)
    export_record = result.scalar_one_or_none()
    if not export_record:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Export with ID {export_id} not found.",
        )

    file_repo = FileRepository(session)
    file_record = await file_repo.get_by_id(export_record.file_id)
    if not file_record:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"File with ID {export_record.file_id} not found.",
        )

    file_path = Path(file_record.path)
    if not file_path.exists():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Exported file not found on disk at {file_record.path}",
        )

    media_type = file_record.mime_type or MIME_MAP.get(export_record.format, "application/octet-stream")
    return FileResponse(
        path=str(file_path),
        media_type=media_type,
        filename=file_record.original_name,
    )


@router.get("/workbooks/{workbook_id}/download")
async def download_workbook(
    workbook_id: int,
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> FileResponse:
    """Download a workbook directly in XLSX format."""
    wb_repo = WorkbookRepository(session)
    workbook = await wb_repo.get_by_id(workbook_id)
    if not workbook:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Workbook with ID {workbook_id} not found.",
        )

    file_repo = FileRepository(session)
    file_record = await file_repo.get_by_id(workbook.file_id)
    if not file_record:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Underlying file with ID {workbook.file_id} not found.",
        )

    file_path = Path(file_record.path)
    if not file_path.exists():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Workbook file not found on disk at {file_record.path}",
        )

    filename = f"{workbook.name}.xlsx" if not workbook.name.endswith(".xlsx") else workbook.name
    return FileResponse(
        path=str(file_path),
        media_type=MIME_MAP["xlsx"],
        filename=filename,
    )
