"""
AI Excel Studio — Unified Document Ingestion Service.

Coordinates PDF and Image ingestion, validates document integrity, generates Excel workbooks,
and integrates with project file storage and database.
"""

from pathlib import Path
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.application.services.excel_service import ExcelService
from app.application.services.image_ingestion_service import ImageIngestionService
from app.application.services.pdf_ingestion_service import PDFIngestionService
from app.core.constants import SourceType
from app.core.exceptions import AppError
from app.core.logging import get_logger
from app.infrastructure.database.models.file import File
from app.infrastructure.database.models.workbook import Workbook
from app.infrastructure.database.repositories.file_repo import FileRepository, WorkbookRepository
from app.infrastructure.database.repositories.project_repo import ProjectRepository
from app.infrastructure.filesystem.file_service import FileService
from app.infrastructure.filesystem.path_service import PathService

logger = get_logger(__name__)

SUPPORTED_PDF_EXTENSIONS = {".pdf"}
SUPPORTED_IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".bmp", ".tiff", ".webp"}


class IngestionService:
    """Service managing document uploads, table extractions, and workbook registrations."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.file_repo = FileRepository(session)
        self.wb_repo = WorkbookRepository(session)
        self.proj_repo = ProjectRepository(session)

    async def extract_preview(
        self,
        file_path: str | Path,
    ) -> dict[str, Any]:
        """Extract a preview of tabular data from a PDF or Image."""
        path = Path(file_path)
        ext = path.suffix.lower()

        if ext in SUPPORTED_PDF_EXTENSIONS:
            tables = PDFIngestionService.extract_tables_from_pdf(path)
            return {
                "file_type": "pdf",
                "tables": tables,
                "total_tables": len(tables),
            }
        elif ext in SUPPORTED_IMAGE_EXTENSIONS:
            image_data = await ImageIngestionService.extract_tables_from_image(path)
            return {
                "file_type": "image",
                "tables": [image_data],
                "total_tables": 1,
            }
        else:
            raise AppError(
                f"Unsupported document format '{ext}'. Supported: PDF, PNG, JPG, BMP, TIFF.",
                code="UNSUPPORTED_FORMAT",
            )

    async def convert_to_new_workbook(
        self,
        project_id: int,
        source_file_path: str | Path,
        workbook_name: str | None = None,
    ) -> tuple[File, Workbook]:
        """
        Extract document tables and convert to a new project Excel workbook.

        Creates file record, stores working copy, calculates SHA-256 hash, and saves Workbook with version.
        """
        src_path = Path(source_file_path)
        if not src_path.exists():
            raise AppError(f"Source file not found: {src_path}", code="FILE_NOT_FOUND")

        project = await self.proj_repo.get_by_id(project_id)
        if not project:
            raise AppError(f"Project with ID {project_id} not found.", code="PROJECT_NOT_FOUND")

        ext = src_path.suffix.lower()
        base_name = workbook_name or f"{src_path.stem}_converted"
        if not base_name.endswith(".xlsx"):
            base_name += ".xlsx"

        working_dir = PathService.get_project_working_dir(project.uuid)
        dest_path = working_dir / base_name

        if ext in SUPPORTED_PDF_EXTENSIONS:
            PDFIngestionService.pdf_to_workbook(src_path, dest_path)
        elif ext in SUPPORTED_IMAGE_EXTENSIONS:
            await ImageIngestionService.image_to_workbook(src_path, dest_path)
        else:
            raise AppError(f"Unsupported document format: {ext}", code="UNSUPPORTED_FORMAT")

        file_bytes = dest_path.read_bytes()
        file_record = await FileService.save_generated_file(
            session=self.session,
            project=project,
            filename=base_name,
            file_bytes=file_bytes,
            source_type=SourceType.IMPORTED,
        )

        # Inspect sheet names
        wb_info = ExcelService.get_workbook_info(dest_path)
        sheet_names = wb_info.get("sheet_names", ["Sheet1"])

        # Create Workbook record
        workbook = await self.wb_repo.create(
            project_id=project.id,
            file_id=file_record.id,
            name=base_name.replace(".xlsx", ""),
            format="xlsx",
            sheet_count=len(sheet_names),
        )

        # Create version 1 snapshot
        await self.wb_repo.create_version(
            workbook_id=workbook.id,
            file_id=file_record.id,
            version_number=1,
            change_summary=f"Converted from {src_path.name}",
        )

        await self.session.commit()
        await self.session.refresh(file_record)
        await self.session.refresh(workbook)

        logger.info(
            "Converted document to workbook",
            project_id=project_id,
            source=src_path.name,
            workbook_id=workbook.id,
        )

        return file_record, workbook
