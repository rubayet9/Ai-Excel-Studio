"""
AI Excel Studio — AI Provider Abstract Base Class.

Defines the pluggable LLM interface for planning, auto-repair, and chat.
Never hard-codes provider-specific logic into the rest of the application.
"""

from abc import ABC, abstractmethod
from typing import Any

from app.schemas.ai import ExecutionPlanSchema


class AIProvider(ABC):
    """Abstract interface for LLM providers."""

    @property
    @abstractmethod
    def provider_name(self) -> str:
        """Name of the provider (e.g. 'gemini', 'mock')."""
        ...

    @abstractmethod
    async def generate_plan(
        self,
        user_prompt: str,
        context: dict[str, Any],
        available_tools: list[dict[str, Any]],
    ) -> ExecutionPlanSchema:
        """
        Generate a structured execution plan from a user prompt.

        Args:
            user_prompt: Natural language request from user.
            context: Context dict (e.g., active workbook metadata, sample rows).
            available_tools: List of tool JSON schemas from ToolRegistry.

        Returns:
            Structured ExecutionPlanSchema with ordered tool steps.
        """
        ...

    @abstractmethod
    async def repair_plan(
        self,
        user_prompt: str,
        failed_plan: ExecutionPlanSchema,
        failed_step_index: int,
        error_message: str,
        available_tools: list[dict[str, Any]],
    ) -> ExecutionPlanSchema:
        """
        Repair a failed execution plan after a tool execution error.

        Args:
            user_prompt: Original user request.
            failed_plan: The plan that encountered a failure.
            failed_step_index: 0-indexed position of the failed step.
            error_message: Error returned by the failed tool handler.
            available_tools: List of tool JSON schemas.

        Returns:
            Repaired ExecutionPlanSchema to continue execution.
        """
        ...

    @abstractmethod
    async def chat(
        self,
        messages: list[dict[str, str]],
        context: dict[str, Any] | None = None,
    ) -> str:
        """
        Interactive conversational chat response.

        Args:
            messages: List of message dicts with 'role' and 'content'.
            context: Optional contextual information.

        Returns:
            Assistant's response text.
        """
        ...
