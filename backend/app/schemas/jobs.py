"""
AI Excel Studio — Job Pydantic Schemas.
"""

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict


class JobStepBase(BaseModel):
    """Base job step schema."""

    sequence: int
    tool_name: str
    description: str | None = None
    status: str = "queued"
    input_json: dict[str, Any] | None = None
    output_json: dict[str, Any] | None = None
    error_json: dict[str, Any] | None = None


class JobStepRead(JobStepBase):
    """Schema for returning job step execution details."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    uuid: str
    job_id: int
    started_at: datetime | None = None
    finished_at: datetime | None = None
    created_at: datetime


class JobBase(BaseModel):
    """Base job schema."""

    job_type: str = "spreadsheet_automation"
    user_prompt: str | None = None


class JobCreate(JobBase):
    """Schema for submitting an AI job."""

    project_id: int


class JobRead(JobBase):
    """Schema for returning job execution details."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    uuid: str
    project_id: int
    status: str
    progress: float
    plan_json: dict[str, Any] | None = None
    result_json: dict[str, Any] | None = None
    error_json: dict[str, Any] | None = None
    started_at: datetime | None = None
    finished_at: datetime | None = None
    created_at: datetime
    steps: list[JobStepRead] = []
