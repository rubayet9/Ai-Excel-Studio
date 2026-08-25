"""
AI Excel Studio — Workspace Application Service.

Manages default user and workspace bootstrapping and active workspace lifecycle.
"""

from pathlib import Path

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.logging import get_logger
from app.infrastructure.database.models.project import Project
from app.infrastructure.database.models.user import User
from app.infrastructure.database.models.workspace import Workspace

logger = get_logger(__name__)


class WorkspaceService:
    """Service for managing workspace and project lifecycle."""

    @staticmethod
    async def get_or_create_default_workspace(session: AsyncSession) -> tuple[Workspace, Project]:
        """
        Ensure default User, Workspace, and initial Project exist in the database.
        Creates them if the database is newly initialized.
        """
        # Ensure default user exists
        user_result = await session.execute(select(User).limit(1))
        user = user_result.scalar_one_or_none()
        if not user:
            user = User(
                display_name="Local User",
                email=None,
            )
            session.add(user)
            await session.flush()
            logger.info("Initialized default user profile", user_id=user.id)

        # Ensure default workspace exists
        ws_result = await session.execute(select(Workspace).limit(1))
        workspace = ws_result.scalar_one_or_none()
        if not workspace:
            ws_path = str(Path(settings.projects_dir).resolve())
            workspace = Workspace(
                name="Default Workspace",
                description="Default local workspace for AI Excel Studio",
                path=ws_path,
            )
            session.add(workspace)
            await session.flush()
            logger.info("Initialized default workspace", workspace_id=workspace.id, path=ws_path)

        # Ensure default project exists
        proj_result = await session.execute(
            select(Project).where(Project.workspace_id == workspace.id).limit(1)
        )
        project = proj_result.scalar_one_or_none()
        if not project:
            project = Project(
                workspace_id=workspace.id,
                name="My First Project",
                description="Default spreadsheet automation project",
            )
            session.add(project)
            await session.flush()
            logger.info("Initialized default project", project_id=project.id)

        await session.commit()
        return workspace, project
