"""
AI Excel Studio — Projects API Routes.

Handles creating, listing, viewing, updating, and deleting projects.
"""

import shutil
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_db_session
from app.infrastructure.database.repositories.project_repo import (
    ProjectRepository,
    WorkspaceRepository,
)
from app.infrastructure.filesystem.path_service import PathService
from app.schemas.project import ProjectCreate, ProjectRead, ProjectUpdate

router = APIRouter()


@router.get("/projects", response_model=list[ProjectRead])
async def list_projects(
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> list[ProjectRead]:
    """List all projects in the default workspace with file counts."""
    proj_repo = ProjectRepository(session)
    projects = await proj_repo.list_all()

    result: list[ProjectRead] = []
    for p in projects:
        detailed = await proj_repo.get_with_files_and_workbooks(p.id)
        if detailed:
            result.append(
                ProjectRead(
                    id=detailed.id,
                    uuid=detailed.uuid,
                    workspace_id=detailed.workspace_id,
                    name=detailed.name,
                    description=detailed.description,
                    created_at=detailed.created_at,
                    updated_at=detailed.updated_at,
                    files_count=len(detailed.files),
                    workbooks_count=len(detailed.workbooks),
                )
            )
    return result


@router.post("/projects", response_model=ProjectRead, status_code=status.HTTP_201_CREATED)
async def create_project(
    data: ProjectCreate,
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> ProjectRead:
    """Create a new spreadsheet automation project."""
    ws_repo = WorkspaceRepository(session)
    proj_repo = ProjectRepository(session)

    # Resolve workspace
    workspace_id = data.workspace_id
    if not workspace_id:
        workspaces = await ws_repo.list_all(limit=1)
        if not workspaces:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No active workspace found to attach project.",
            )
        workspace_id = workspaces[0].id

    project = await proj_repo.create(
        workspace_id=workspace_id,
        name=data.name,
        description=data.description,
    )
    # Ensure physical project directories exist
    PathService.get_project_root(project.uuid)
    await session.commit()

    return ProjectRead(
        id=project.id,
        uuid=project.uuid,
        workspace_id=project.workspace_id,
        name=project.name,
        description=project.description,
        created_at=project.created_at,
        updated_at=project.updated_at,
        files_count=0,
        workbooks_count=0,
    )


@router.get("/projects/{project_id}", response_model=ProjectRead)
async def get_project(
    project_id: int,
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> ProjectRead:
    """Get project details by ID."""
    proj_repo = ProjectRepository(session)
    project = await proj_repo.get_with_files_and_workbooks(project_id)
    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Project with ID {project_id} not found.",
        )

    return ProjectRead(
        id=project.id,
        uuid=project.uuid,
        workspace_id=project.workspace_id,
        name=project.name,
        description=project.description,
        created_at=project.created_at,
        updated_at=project.updated_at,
        files_count=len(project.files),
        workbooks_count=len(project.workbooks),
    )


@router.patch("/projects/{project_id}", response_model=ProjectRead)
async def update_project(
    project_id: int,
    data: ProjectUpdate,
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> ProjectRead:
    """Update project name or description."""
    proj_repo = ProjectRepository(session)
    project = await proj_repo.get_by_id(project_id)
    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Project with ID {project_id} not found.",
        )

    update_dict = data.model_dump(exclude_unset=True)
    updated = await proj_repo.update(project, **update_dict)
    await session.commit()

    detailed = await proj_repo.get_with_files_and_workbooks(updated.id)
    return ProjectRead(
        id=updated.id,
        uuid=updated.uuid,
        workspace_id=updated.workspace_id,
        name=updated.name,
        description=updated.description,
        created_at=updated.created_at,
        updated_at=updated.updated_at,
        files_count=len(detailed.files) if detailed else 0,
        workbooks_count=len(detailed.workbooks) if detailed else 0,
    )


@router.delete("/projects/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_project(
    project_id: int,
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> None:
    """Delete project and remove its files from disk."""
    proj_repo = ProjectRepository(session)
    project = await proj_repo.get_by_id(project_id)
    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Project with ID {project_id} not found.",
        )

    # Delete physical project directory
    project_dir = PathService.get_project_root(project.uuid)
    if project_dir.exists():
        shutil.rmtree(project_dir, ignore_errors=True)

    await proj_repo.delete_by_id(project_id)
    await session.commit()
