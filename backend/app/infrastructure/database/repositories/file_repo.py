"""
AI Excel Studio — File & Workbook Repositories.
"""

from collections.abc import Sequence

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.infrastructure.database.models.file import File
from app.infrastructure.database.models.workbook import Workbook, WorkbookVersion
from app.infrastructure.database.repositories.base import BaseRepository


class FileRepository(BaseRepository[File]):
    """Repository for file tracking and integrity operations."""

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(File, session)

    async def get_by_sha256(self, project_id: int, sha256_hash: str) -> File | None:
        """Find a file in a project by its SHA-256 hash."""
        result = await self.session.execute(
            select(File).where(
                File.project_id == project_id,
                File.sha256 == sha256_hash,
            )
        )
        return result.scalar_one_or_none()

    async def list_by_project(
        self,
        project_id: int,
        source_type: str | None = None,
    ) -> Sequence[File]:
        """List files in a project, optionally filtered by source type."""
        stmt = select(File).where(File.project_id == project_id)
        if source_type:
            stmt = stmt.where(File.source_type == source_type)
        stmt = stmt.order_by(File.created_at.desc())
        result = await self.session.execute(stmt)
        return result.scalars().all()


class WorkbookRepository(BaseRepository[Workbook]):
    """Repository for workbooks and version history operations."""

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(Workbook, session)

    async def get_with_versions(self, workbook_id: int) -> Workbook | None:
        """Fetch workbook with all version snapshots preloaded."""
        result = await self.session.execute(
            select(Workbook)
            .options(
                selectinload(Workbook.versions),
                selectinload(Workbook.file),
            )
            .where(Workbook.id == workbook_id)
        )
        return result.scalar_one_or_none()

    async def get_latest_version(self, workbook_id: int) -> WorkbookVersion | None:
        """Get the highest version number snapshot for a workbook."""
        result = await self.session.execute(
            select(WorkbookVersion)
            .where(WorkbookVersion.workbook_id == workbook_id)
            .order_by(WorkbookVersion.version_number.desc())
            .limit(1)
        )
        return result.scalar_one_or_none()

    async def create_version(
        self,
        workbook_id: int,
        file_id: int,
        version_number: int,
        parent_version_id: int | None = None,
        operation_id: str | None = None,
        change_summary: str | None = None,
    ) -> WorkbookVersion:
        """Create a new immutable workbook version snapshot."""
        version = WorkbookVersion(
            workbook_id=workbook_id,
            file_id=file_id,
            version_number=version_number,
            parent_version_id=parent_version_id,
            operation_id=operation_id,
            change_summary=change_summary,
        )
        self.session.add(version)
        await self.session.flush()
        await self.session.refresh(version)
        return version
