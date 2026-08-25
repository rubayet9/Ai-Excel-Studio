"""
AI Excel Studio — File Pydantic Schemas.
"""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class FileBase(BaseModel):
    """Base file schema."""

    original_name: str
    stored_name: str
    mime_type: str
    size_bytes: int = Field(ge=0)
    sha256: str = Field(min_length=64, max_length=64)
    source_type: str = "upload"
    path: str


class FileCreate(FileBase):
    """Schema for creating a file record."""

    project_id: int


class FileRead(FileBase):
    """Schema for returning file details."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    uuid: str
    project_id: int
    created_at: datetime
    updated_at: datetime
