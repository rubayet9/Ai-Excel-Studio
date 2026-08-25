"""
AI Excel Studio — File Management Service.

Handles uploading, copying, SHA-256 integrity calculation, MIME validation,
and working-copy creation (preserving original uploads).
"""

import hashlib
import re
import shutil
import uuid
from pathlib import Path

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.constants import ALLOWED_UPLOAD_EXTENSIONS, MIME_TYPE_MAP, SourceType
from app.core.exceptions import (
    AppFileNotFoundError,
    FileTooLargeError,
    FileValidationError,
)
from app.infrastructure.database.models.file import File
from app.infrastructure.database.models.project import Project
from app.infrastructure.database.repositories.file_repo import FileRepository
from app.infrastructure.filesystem.path_service import PathService


class FileService:
    """Service for managing physical files and corresponding File database records."""

    @staticmethod
    def compute_sha256(data: bytes) -> str:
        """Compute SHA-256 checksum string for given binary bytes."""
        hasher = hashlib.sha256()
        hasher.update(data)
        return hasher.hexdigest()

    @staticmethod
    def sanitize_filename(filename: str) -> str:
        """Sanitize filename to prevent directory traversal and illegal characters."""
        clean = Path(filename).name
        # Remove any characters that are not alphanumeric, dot, underscore, or hyphen
        clean = re.sub(r"[^\w.\-]", "_", clean)
        return clean or "unnamed_file"

    @classmethod
    def validate_file(
        cls,
        filename: str,
        size_bytes: int,
        mime_type: str | None = None,
    ) -> tuple[str, str]:
        """
        Validate file extension, size, and MIME type against security policies.

        Returns:
            tuple[str, str]: (sanitized_filename, resolved_mime_type)
        """
        clean_name = cls.sanitize_filename(filename)
        ext = Path(clean_name).suffix.lower()

        if ext not in ALLOWED_UPLOAD_EXTENSIONS:
            allowed_str = ", ".join(sorted(ALLOWED_UPLOAD_EXTENSIONS))
            raise FileValidationError(
                f"File extension '{ext}' is not supported. Allowed: {allowed_str}",
                details={"filename": filename, "extension": ext},
            )

        max_bytes = settings.MAX_UPLOAD_MB * 1024 * 1024
        if size_bytes > max_bytes:
            size_mb = size_bytes / (1024 * 1024)
            raise FileTooLargeError(size_mb, settings.MAX_UPLOAD_MB)

        resolved_mime = mime_type or MIME_TYPE_MAP.get(ext, "application/octet-stream")
        return clean_name, resolved_mime

    @classmethod
    async def save_upload(
        cls,
        session: AsyncSession,
        project: Project,
        original_filename: str,
        file_bytes: bytes,
        mime_type: str | None = None,
    ) -> File:
        """
        Save an incoming uploaded file into the project's immutable uploads directory
        and create a database File record with its SHA-256 hash.
        """
        clean_name, resolved_mime = cls.validate_file(
            original_filename, len(file_bytes), mime_type
        )
        sha256_hash = cls.compute_sha256(file_bytes)

        # Generate unique storage filename
        stored_name = f"{uuid.uuid4().hex[:12]}_{clean_name}"
        uploads_dir = PathService.get_project_uploads_dir(project.uuid)
        target_path = uploads_dir / stored_name

        # Write file to disk
        target_path.write_bytes(file_bytes)

        # Create database record
        file_repo = FileRepository(session)
        file_record = await file_repo.create(
            project_id=project.id,
            original_name=clean_name,
            stored_name=stored_name,
            mime_type=resolved_mime,
            size_bytes=len(file_bytes),
            sha256=sha256_hash,
            source_type=SourceType.UPLOAD,
            path=str(target_path.resolve()),
        )
        await session.commit()
        return file_record

    @classmethod
    async def create_working_copy(
        cls,
        session: AsyncSession,
        source_file: File,
        project: Project,
        label: str = "working_copy",
    ) -> File:
        """
        Create a working copy of a file in the project's working directory.
        Original uploaded files are preserved untouched.
        """
        src_path = Path(source_file.path).resolve()
        if not src_path.exists():
            raise AppFileNotFoundError(source_file.original_name)

        file_bytes = src_path.read_bytes()
        sha256_hash = cls.compute_sha256(file_bytes)

        ext = src_path.suffix
        clean_label = cls.sanitize_filename(label)
        stored_name = f"{uuid.uuid4().hex[:12]}_{clean_label}{ext}"
        working_dir = PathService.get_project_working_dir(project.uuid)
        dest_path = working_dir / stored_name

        shutil.copy2(src_path, dest_path)

        file_repo = FileRepository(session)
        working_file = await file_repo.create(
            project_id=project.id,
            original_name=f"{clean_label}{ext}",
            stored_name=stored_name,
            mime_type=source_file.mime_type,
            size_bytes=len(file_bytes),
            sha256=sha256_hash,
            source_type=SourceType.GENERATED,
            path=str(dest_path.resolve()),
        )
        await session.commit()
        return working_file

    @classmethod
    async def save_generated_file(
        cls,
        session: AsyncSession,
        project: Project,
        filename: str,
        file_bytes: bytes,
        mime_type: str | None = None,
        source_type: str = SourceType.GENERATED,
    ) -> File:
        """
        Save a generated file (e.g. cleaned spreadsheet, export artifact)
        to the project's working or exports directory.
        """
        clean_name, resolved_mime = cls.validate_file(
            filename, len(file_bytes), mime_type
        )
        sha256_hash = cls.compute_sha256(file_bytes)

        stored_name = f"{uuid.uuid4().hex[:12]}_{clean_name}"
        if source_type == SourceType.GENERATED:
            target_dir = PathService.get_project_working_dir(project.uuid)
        else:
            target_dir = PathService.get_project_exports_dir(project.uuid)

        target_path = target_dir / stored_name
        target_path.write_bytes(file_bytes)

        file_repo = FileRepository(session)
        file_record = await file_repo.create(
            project_id=project.id,
            original_name=clean_name,
            stored_name=stored_name,
            mime_type=resolved_mime,
            size_bytes=len(file_bytes),
            sha256=sha256_hash,
            source_type=source_type,
            path=str(target_path.resolve()),
        )
        await session.commit()
        return file_record

    @classmethod
    async def delete_file(
        cls,
        session: AsyncSession,
        file_id: int,
    ) -> bool:
        """Delete file record from database and remove its physical file from disk."""
        file_repo = FileRepository(session)
        file_record = await file_repo.get_by_id(file_id)
        if not file_record:
            return False

        file_path = Path(file_record.path).resolve()
        if file_path.exists():
            file_path.unlink(missing_ok=True)

        await file_repo.delete_by_id(file_id)
        await session.commit()
        return True
