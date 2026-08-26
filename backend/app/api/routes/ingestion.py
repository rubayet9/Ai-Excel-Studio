"""
AI Excel Studio — Document Ingestion API Routes.

Endpoints for uploading PDFs and Images, extracting table previews, and converting to Excel workbooks.
"""

import contextlib
from pathlib import Path
from typing import Annotated, Any

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_db_session
from app.application.services.ingestion_service import IngestionService
from app.core.config import settings
from app.core.exceptions import AppError
from app.infrastructure.database.repositories.file_repo import FileRepository, WorkbookRepository
from app.infrastructure.database.repositories.project_repo import ProjectRepository
from app.infrastructure.filesystem.path_service import PathService
from app.schemas.workbook import WorkbookRead

router = APIRouter()


class ConvertRequest(BaseModel):
    """Schema for converting an already uploaded file to an Excel workbook."""

    project_id: int
    file_id: int
    workbook_name: str | None = None


@router.post("/ingestion/extract")
async def extract_document_preview(
    session: Annotated[AsyncSession, Depends(get_db_session)],
    file: Annotated[UploadFile | None, File()] = None,
    file_id: Annotated[int | None, Form()] = None,
    project_id: Annotated[int | None, Form()] = None,
) -> dict[str, Any]:
    """
    Extract structured table preview from an uploaded document (PDF or Image)
    or an existing file in the project.
    """
    ingestion_service = IngestionService(session)

    if file:
        temp_dir = settings.temp_dir / "ingestion_previews"
        temp_dir.mkdir(parents=True, exist_ok=True)
        temp_path = temp_dir / file.filename

        content = await file.read()
        with open(temp_path, "wb") as f:
            f.write(content)

        try:
            return await ingestion_service.extract_preview(temp_path)
        finally:
            if temp_path.exists():
                with contextlib.suppress(Exception):
                    temp_path.unlink()
    elif file_id:
        file_repo = FileRepository(session)
        file_record = await file_repo.get_by_id(file_id)
        if not file_record or not Path(file_record.storage_path).exists():
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"File with ID {file_id} not found on disk.",
            )
        return await ingestion_service.extract_preview(file_record.storage_path)
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Either a file upload or a file_id must be provided.",
        )


@router.post("/ingestion/convert", response_model=WorkbookRead, status_code=status.HTTP_201_CREATED)
async def convert_document(
    request: ConvertRequest,
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> WorkbookRead:
    """Convert an existing document (PDF or Image) into a registered project Excel workbook."""
    file_repo = FileRepository(session)
    source_file = await file_repo.get_by_id(request.file_id)
    if not source_file:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Source file with ID {request.file_id} not found.",
        )

    ingestion_service = IngestionService(session)
    try:
        _, workbook = await ingestion_service.convert_to_new_workbook(
            project_id=request.project_id,
            source_file_path=source_file.storage_path,
            workbook_name=request.workbook_name,
        )

        wb_repo = WorkbookRepository(session)
        wb_full = await wb_repo.get_with_versions(workbook.id)
        return WorkbookRead.model_validate(wb_full or workbook)
    except AppError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc


@router.post("/ingestion/upload-and-convert", response_model=WorkbookRead, status_code=status.HTTP_201_CREATED)
async def upload_and_convert(
    project_id: Annotated[int, Form()],
    file: UploadFile,
    session: Annotated[AsyncSession, Depends(get_db_session)],
    workbook_name: Annotated[str | None, Form()] = None,
) -> WorkbookRead:
    """Upload a PDF or Image file and convert it directly into a project Excel workbook."""
    proj_repo = ProjectRepository(session)
    project = await proj_repo.get_by_id(project_id)
    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Project with ID {project_id} not found.",
        )

    upload_dir = PathService.get_project_uploads_dir(project.uuid)
    upload_dir.mkdir(parents=True, exist_ok=True)
    temp_path = upload_dir / file.filename

    content = await file.read()
    with open(temp_path, "wb") as f:
        f.write(content)

    ingestion_service = IngestionService(session)
    try:
        _, workbook = await ingestion_service.convert_to_new_workbook(
            project_id=project_id,
            source_file_path=temp_path,
            workbook_name=workbook_name,
        )

        wb_repo = WorkbookRepository(session)
        wb_full = await wb_repo.get_with_versions(workbook.id)
        return WorkbookRead.model_validate(wb_full or workbook)
    except AppError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc

