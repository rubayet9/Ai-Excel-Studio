"""
AI Excel Studio — AI Orchestrator.

Coordinates LLM plan generation, plan validation, auto-repair loops (up to 3 attempts),
and deterministic execution dispatch via the ToolRegistry.
"""

from typing import Any

from app.agents.providers.base import AIProvider
from app.agents.providers.factory import ProviderFactory
from app.agents.validator import PlanValidator
from app.core.constants import MAX_REPAIR_ATTEMPTS
from app.core.exceptions import AppError
from app.core.logging import get_logger
from app.schemas.ai import ExecutionPlanSchema
from app.tools.registry import ToolExecutionResult, ToolRegistry

logger = get_logger(__name__)


class AIOrchestrator:
    """Orchestrates AI planning, validation, error recovery, and execution."""

    def __init__(
        self,
        provider: AIProvider | None = None,
        registry: ToolRegistry | None = None,
        validator: PlanValidator | None = None,
    ) -> None:
        self.provider = provider or ProviderFactory.get_provider()
        self.registry = registry or ToolRegistry()
        self.validator = validator or PlanValidator(self.registry)

    async def generate_and_validate_plan(
        self,
        user_prompt: str,
        context: dict[str, Any] | None = None,
    ) -> ExecutionPlanSchema:
        """
        Generate and validate an execution plan for a user prompt.

        If initial plan validation fails, initiates automatic repair attempts.
        """
        ctx = context or {}
        available_tools = self.registry.list_schemas()

        logger.info("Generating AI execution plan", prompt=user_prompt[:80])
        plan = await self.provider.generate_plan(user_prompt, ctx, available_tools)

        # Validate generated plan
        val_result = self.validator.validate_plan(plan)
        if val_result.valid and val_result.validated_plan:
            return val_result.validated_plan

        # Attempt auto-repair on validation failure
        logger.warning(
            "Initial AI plan validation failed. Initiating auto-repair",
            errors=val_result.errors,
        )

        current_plan = plan
        for attempt in range(1, MAX_REPAIR_ATTEMPTS + 1):
            error_summary = "; ".join(val_result.errors)
            current_plan = await self.provider.repair_plan(
                user_prompt=user_prompt,
                failed_plan=current_plan,
                failed_step_index=0,
                error_message=error_summary,
                available_tools=available_tools,
            )

            val_result = self.validator.validate_plan(current_plan)
            if val_result.valid and val_result.validated_plan:
                logger.info("Auto-repair succeeded on attempt", attempt=attempt)
                return val_result.validated_plan

        raise AppError(
            f"Failed to generate a valid AI plan after {MAX_REPAIR_ATTEMPTS} repair attempts: "
            f"{'; '.join(val_result.errors)}",
            code="PLAN_VALIDATION_FAILED",
            details={"errors": val_result.errors},
        )

    def execute_step(
        self,
        tool_name: str,
        arguments: dict[str, Any],
        operation_id: str | None = None,
    ) -> ToolExecutionResult:
        """Execute a single deterministic tool step through the registry."""
        return self.registry.execute(tool_name, arguments, operation_id=operation_id)

    async def repair_plan_after_step_failure(
        self,
        user_prompt: str,
        failed_plan: ExecutionPlanSchema,
        failed_step_index: int,
        error_message: str,
    ) -> ExecutionPlanSchema:
        """Generate a repaired plan after a runtime tool execution failure."""
        available_tools = self.registry.list_schemas()
        repaired_plan = await self.provider.repair_plan(
            user_prompt=user_prompt,
            failed_plan=failed_plan,
            failed_step_index=failed_step_index,
            error_message=error_message,
            available_tools=available_tools,
        )

        val_result = self.validator.validate_plan(repaired_plan)
        if not val_result.valid:
            raise AppError(
                f"Repaired plan is invalid: {'; '.join(val_result.errors)}",
                code="REPAIR_PLAN_INVALID",
            )

        return val_result.validated_plan or repaired_plan
