"""
AI Excel Studio — Templates API Routes.

Endpoints for browsing professional spreadsheet templates and instantiating them
into project workbooks with auto-formatting, formulas, and version snapshots.
"""

from __future__ import annotations

from pathlib import Path
from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_db_session
from app.application.services.excel_service import ExcelService
from app.application.services.template_service import TemplateService
from app.core.exceptions import AppError
from app.infrastructure.database.repositories.file_repo import WorkbookRepository
from app.infrastructure.database.repositories.project_repo import ProjectRepository
from app.infrastructure.filesystem.file_service import FileService
from app.infrastructure.filesystem.path_service import PathService

router = APIRouter()


# ----------------------------------------------------------------------
# Request / Response Schemas
# ----------------------------------------------------------------------

class TemplateInstantiateRequest(BaseModel):
    project_id: int = Field(..., description="Project ID to create workbook in")
    workbook_name: str | None = Field(default=None, description="Custom name for the new workbook")
    sheet_name: str | None = Field(default=None, description="Optional custom sheet name")


# ----------------------------------------------------------------------
# API Endpoints
# ----------------------------------------------------------------------

@router.get("/templates", status_code=status.HTTP_200_OK)
async def list_templates() -> dict[str, Any]:
    """List all available built-in Excel templates."""
    templates = TemplateService.list_templates()
    return {
        "success": True,
        "total_templates": len(templates),
        "templates": templates,
    }


@router.get("/templates/{template_id}", status_code=status.HTTP_200_OK)
async def get_template_detail(template_id: str) -> dict[str, Any]:
    """Get metadata for a specific template."""
    try:
        meta = TemplateService.get_template(template_id)
        return {
            "success": True,
            "template": meta,
        }
    except AppError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc


@router.post("/templates/{template_id}/instantiate", status_code=status.HTTP_201_CREATED)
async def instantiate_template(
    template_id: str,
    request: TemplateInstantiateRequest,
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> dict[str, Any]:
    """
    Instantiate a built-in template as a new project workbook with formulas and styles.
    """
    proj_repo = ProjectRepository(session)
    project = await proj_repo.get_by_id(request.project_id)
    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Project with ID {request.project_id} not found.",
        )

    try:
        meta = TemplateService.get_template(template_id)
        wb_name = request.workbook_name or meta["name"]
        file_name = wb_name if wb_name.endswith(".xlsx") else f"{wb_name}.xlsx"
        working_dir = PathService.get_project_working_dir(project.uuid)
        target_path = working_dir / file_name

        sheet_name = request.sheet_name or meta["sheet_name"]
        TemplateService.instantiate_template(
            template_id=template_id,
            file_path=target_path,
            sheet_name=sheet_name,
        )

        file_bytes = target_path.read_bytes()
        file_record = await FileService.save_generated_file(
            session=session,
            project=project,
            filename=file_name,
            file_bytes=file_bytes,
            source_type="generated",
        )

        wb_repo = WorkbookRepository(session)
        created_wb = await wb_repo.create(
            project_id=request.project_id,
            file_id=file_record.id,
            name=wb_name.replace(".xlsx", ""),
            format="xlsx",
            sheet_count=1,
        )

        await wb_repo.create_version(
            workbook_id=created_wb.id,
            file_id=file_record.id,
            version_number=1,
            change_summary=f"Created workbook from '{meta['name']}' template",
        )
        await session.commit()

        preview = ExcelService.get_preview(
            Path(file_record.path),
            sheet=sheet_name,
            page=1,
            page_size=50,
        )

        return {
            "success": True,
            "workbook_id": created_wb.id,
            "workbook_name": created_wb.name,
            "sheet_name": sheet_name,
            "template_id": template_id,
            "version_number": 1,
            "preview": preview,
        }
    except AppError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(exc)) from exc
