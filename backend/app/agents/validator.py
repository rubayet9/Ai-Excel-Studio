"""
AI Excel Studio — Plan Validator & Safety Checker.

Validates AI-generated execution plans against the deterministic ToolRegistry,
enforces parameter types, permission levels, rate limits, and safety rules.
"""


from pydantic import BaseModel, Field

from app.core.constants import MAX_TOOL_CALLS_PER_JOB, ToolPermission
from app.core.logging import get_logger
from app.schemas.ai import ExecutionPlanSchema
from app.tools.registry import ToolNotFoundError, ToolRegistry, ToolValidationError

logger = get_logger(__name__)


class PlanValidationResult(BaseModel):
    """Result of plan validation."""

    valid: bool
    requires_confirmation: bool = False
    errors: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    validated_plan: ExecutionPlanSchema | None = None


class PlanValidator:
    """Validator for AI-generated ExecutionPlanSchema."""

    def __init__(self, registry: ToolRegistry | None = None) -> None:
        self.registry = registry or ToolRegistry()

    def validate_plan(
        self,
        plan: ExecutionPlanSchema,
        max_tool_calls: int = MAX_TOOL_CALLS_PER_JOB,
    ) -> PlanValidationResult:
        """
        Validate an ExecutionPlanSchema.

        Checks:
        1. Non-empty steps & rate limits (<= max_tool_calls)
        2. Tool existence in registry
        3. Parameter types, required params, and enum constraints
        4. Identifies destructive operations (sets requires_confirmation=True)
        """
        errors: list[str] = []
        warnings: list[str] = []
        requires_confirmation = plan.requires_confirmation

        if not plan.steps:
            errors.append("Plan contains no execution steps.")
            return PlanValidationResult(valid=False, errors=errors)

        if len(plan.steps) > max_tool_calls:
            errors.append(
                f"Plan step count ({len(plan.steps)}) exceeds maximum allowed "
                f"limit of {max_tool_calls} steps per job."
            )

        validated_steps = []
        for idx, step in enumerate(plan.steps):
            step_id = step.id or f"step-{idx + 1}"

            # 1. Check tool exists
            try:
                tool_def = self.registry.get(step.tool)
            except ToolNotFoundError:
                errors.append(
                    f"Step '{step_id}': Tool '{step.tool}' is not a registered tool."
                )
                continue

            # 2. Check destructive permissions
            if tool_def.permission == ToolPermission.DESTRUCTIVE:
                requires_confirmation = True
                warnings.append(
                    f"Step '{step_id}' calls destructive tool '{step.tool}' "
                    f"— requires user confirmation."
                )

            # 3. Validate parameters against tool schema
            try:
                self.registry.validate_params(tool_def, step.arguments)
            except ToolValidationError as val_err:
                errors.append(f"Step '{step_id}': {val_err.message}")
            except Exception as exc:
                errors.append(f"Step '{step_id}': Parameter validation failed: {exc}")

            validated_steps.append(step)

        is_valid = len(errors) == 0

        # Return updated plan with confirmation flag if needed
        updated_plan = plan.model_copy(
            update={"requires_confirmation": requires_confirmation}
        )

        return PlanValidationResult(
            valid=is_valid,
            requires_confirmation=requires_confirmation,
            errors=errors,
            warnings=warnings,
            validated_plan=updated_plan if is_valid else None,
        )
