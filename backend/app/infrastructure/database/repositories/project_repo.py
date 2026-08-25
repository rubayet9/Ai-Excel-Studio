"""
AI Excel Studio — Workspace & Project Repositories.
"""

from collections.abc import Sequence

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.infrastructure.database.models.project import Project
from app.infrastructure.database.models.workspace import Workspace
from app.infrastructure.database.repositories.base import BaseRepository


class WorkspaceRepository(BaseRepository[Workspace]):
    """Repository for workspace data operations."""

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(Workspace, session)

    async def get_with_projects(self, workspace_id: int) -> Workspace | None:
        """Fetch workspace with its projects preloaded."""
        result = await self.session.execute(
            select(Workspace)
            .options(selectinload(Workspace.projects))
            .where(Workspace.id == workspace_id)
        )
        return result.scalar_one_or_none()


class ProjectRepository(BaseRepository[Project]):
    """Repository for project data operations."""

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(Project, session)

    async def list_by_workspace(self, workspace_id: int) -> Sequence[Project]:
        """Fetch all projects belonging to a specific workspace."""
        result = await self.session.execute(
            select(Project)
            .where(Project.workspace_id == workspace_id)
            .order_by(Project.updated_at.desc())
        )
        return result.scalars().all()

    async def get_with_files_and_workbooks(self, project_id: int) -> Project | None:
        """Fetch project with its files and workbooks preloaded."""
        result = await self.session.execute(
            select(Project)
            .options(
                selectinload(Project.files),
                selectinload(Project.workbooks),
            )
            .where(Project.id == project_id)
        )
        return result.scalar_one_or_none()
