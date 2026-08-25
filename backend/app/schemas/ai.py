"""
AI Excel Studio — AI & Conversation Pydantic Schemas.
"""

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class ExecutionStepSchema(BaseModel):
    """Schema for an individual tool step in an AI execution plan."""

    id: str = Field(description="Unique step identifier like step-1")
    tool: str = Field(description="Registered tool name")
    description: str | None = Field(default=None, description="Human-readable step description")
    arguments: dict[str, Any] = Field(default_factory=dict, description="Tool input arguments")


class ExecutionPlanSchema(BaseModel):
    """Schema for a complete AI-generated structured execution plan."""

    intent: str = Field(description="High-level category like edit_workbook, create_report")
    summary: str = Field(description="Human readable summary of what will be done")
    requires_confirmation: bool = Field(
        default=False,
        description="Whether this plan contains dangerous operations requiring explicit user confirmation",
    )
    steps: list[ExecutionStepSchema] = Field(
        default_factory=list,
        description="Ordered list of tool execution steps",
    )


class AIMessageRead(BaseModel):
    """Schema for reading an AI message turn."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    uuid: str
    conversation_id: int
    role: str
    content: str
    structured_json: dict[str, Any] | None = None
    created_at: datetime


class AIConversationRead(BaseModel):
    """Schema for reading an AI conversation thread."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    uuid: str
    project_id: int
    provider: str
    model: str
    title: str
    created_at: datetime
    updated_at: datetime
    messages: list[AIMessageRead] = []
