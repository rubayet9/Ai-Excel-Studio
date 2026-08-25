"""
AI Excel Studio — Files API Routes.

Handles file uploads, metadata retrieval, downloads, and deletion.
"""

from pathlib import Path
from typing import Annotated

from fastapi import (
    APIRouter,
    Depends,
    Form,
    HTTPException,
    UploadFile,
    status,
)
from fastapi import (
    File as FastAPIFile,
)
from fastapi.responses import FileResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_db_session
from app.infrastructure.database.repositories.file_repo import FileRepository
from app.infrastructure.database.repositories.project_repo import ProjectRepository
from app.infrastructure.filesystem.file_service import FileService
from app.schemas.files import FileRead

router = APIRouter()


@router.post("/files/upload", response_model=FileRead, status_code=status.HTTP_201_CREATED)
async def upload_file(
    project_id: Annotated[int, Form()],
    file: Annotated[UploadFile, FastAPIFile()],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> FileRead:
    """
    Upload a file (XLSX, CSV, PDF, JPG, PNG) into a project.
    Validates file extension, MIME type, size limit, and computes SHA-256 hash.
    Preserves original file in the project's immutable uploads/ directory.
    """
    proj_repo = ProjectRepository(session)
    project = await proj_repo.get_by_id(project_id)
    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Project with ID {project_id} not found.",
        )

    file_bytes = await file.read()
    if not file_bytes:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded file is empty (0 bytes).",
        )

    file_record = await FileService.save_upload(
        session=session,
        project=project,
        original_filename=file.filename or "uploaded_file",
        file_bytes=file_bytes,
        mime_type=file.content_type,
    )

    return FileRead.model_validate(file_record)


@router.get("/files/{file_id}", response_model=FileRead)
async def get_file_metadata(
    file_id: int,
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> FileRead:
    """Get metadata for a specific file."""
    file_repo = FileRepository(session)
    file_record = await file_repo.get_by_id(file_id)
    if not file_record:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"File with ID {file_id} not found.",
        )
    return FileRead.model_validate(file_record)


@router.get("/files/{file_id}/download")
async def download_file(
    file_id: int,
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> FileResponse:
    """Download a file by ID."""
    file_repo = FileRepository(session)
    file_record = await file_repo.get_by_id(file_id)
    if not file_record:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"File with ID {file_id} not found.",
        )

    file_path = Path(file_record.path).resolve()
    if not file_path.exists():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Physical file '{file_record.original_name}' not found on disk.",
        )

    return FileResponse(
        path=str(file_path),
        filename=file_record.original_name,
        media_type=file_record.mime_type,
    )


@router.get("/files/project/{project_id}", response_model=list[FileRead])
async def list_project_files(
    project_id: int,
    session: Annotated[AsyncSession, Depends(get_db_session)],
    source_type: str | None = None,
) -> list[FileRead]:
    """List all files in a project, optionally filtered by source type."""
    file_repo = FileRepository(session)
    files = await file_repo.list_by_project(project_id=project_id, source_type=source_type)
    return [FileRead.model_validate(f) for f in files]


@router.delete("/files/{file_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_file(
    file_id: int,
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> None:
    """Delete a file record and remove it from disk."""
    success = await FileService.delete_file(session=session, file_id=file_id)
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"File with ID {file_id} not found.",
        )
