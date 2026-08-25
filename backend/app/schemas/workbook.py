"""
AI Excel Studio — Workbook Pydantic Schemas.
"""

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class WorkbookBase(BaseModel):
    """Base workbook schema."""

    name: str = Field(min_length=1, max_length=255)
    format: str = "xlsx"
    sheet_count: int = 1
    metadata_json: dict[str, Any] | None = None


class WorkbookCreate(WorkbookBase):
    """Schema for creating a workbook."""

    project_id: int
    file_id: int


class WorkbookVersionRead(BaseModel):
    """Schema for reading workbook version snapshot."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    uuid: str
    workbook_id: int
    version_number: int
    parent_version_id: int | None = None
    operation_id: str | None = None
    file_id: int
    change_summary: str | None = None
    created_at: datetime


class WorkbookRead(WorkbookBase):
    """Schema for returning workbook details."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    uuid: str
    project_id: int
    file_id: int
    created_at: datetime
    updated_at: datetime
    versions: list[WorkbookVersionRead] = []
