"""
AI Excel Studio — Project & Workspace Pydantic Schemas.
"""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class WorkspaceBase(BaseModel):
    """Base workspace schema."""

    name: str = Field(default="Default Workspace", max_length=200)
    description: str | None = None
    path: str


class WorkspaceCreate(WorkspaceBase):
    """Schema for creating a workspace."""

    pass


class WorkspaceRead(WorkspaceBase):
    """Schema for returning workspace details."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    uuid: str
    created_at: datetime
    updated_at: datetime


class ProjectBase(BaseModel):
    """Base project schema."""

    name: str = Field(min_length=1, max_length=255)
    description: str | None = None


class ProjectCreate(ProjectBase):
    """Schema for creating a new project."""

    workspace_id: int | None = None


class ProjectUpdate(BaseModel):
    """Schema for updating an existing project."""

    name: str | None = Field(default=None, min_length=1, max_length=255)
    description: str | None = None


class ProjectRead(ProjectBase):
    """Schema for returning project details."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    uuid: str
    workspace_id: int
    created_at: datetime
    updated_at: datetime
    files_count: int = 0
    workbooks_count: int = 0
