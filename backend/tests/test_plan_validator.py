"""
AI Excel Studio — Plan Validator Unit Tests.

Tests validation of tool existence, parameter checking, safety flags, and rate limits.
"""

import pytest

from app.agents.validator import PlanValidator
from app.schemas.ai import ExecutionPlanSchema, ExecutionStepSchema
from app.tools.excel_tools import register_excel_tools
from app.tools.registry import ToolRegistry


@pytest.fixture(autouse=True)
def setup_tools() -> None:
    ToolRegistry.reset()
    register_excel_tools()


class TestPlanValidator:
    """Tests for PlanValidator safety and schema checks."""

    def test_valid_plan(self) -> None:
        validator = PlanValidator()
        plan = ExecutionPlanSchema(
            intent="create_data",
            summary="Write sample range",
            requires_confirmation=False,
            steps=[
                ExecutionStepSchema(
                    id="step-1",
                    tool="write_cell",
                    description="Write cell value",
                    arguments={
                        "file_path": "test.xlsx",
                        "sheet": "Sheet1",
                        "row": 1,
                        "col": 1,
                        "value": "Header",
                    },
                )
            ],
        )

        result = validator.validate_plan(plan)
        assert result.valid is True
        assert len(result.errors) == 0

    def test_empty_plan_fails(self) -> None:
        validator = PlanValidator()
        plan = ExecutionPlanSchema(
            intent="empty",
            summary="No steps",
            steps=[],
        )

        result = validator.validate_plan(plan)
        assert result.valid is False
        assert "no execution steps" in result.errors[0].lower()

    def test_unregistered_tool_fails(self) -> None:
        validator = PlanValidator()
        plan = ExecutionPlanSchema(
            intent="hack",
            summary="Run arbitrary bash command",
            steps=[
                ExecutionStepSchema(
                    id="step-1",
                    tool="arbitrary_bash_command",
                    arguments={"command": "rm -rf /"},
                )
            ],
        )

        result = validator.validate_plan(plan)
        assert result.valid is False
        assert any("not a registered tool" in e for e in result.errors)

    def test_missing_required_arguments_fails(self) -> None:
        validator = PlanValidator()
        plan = ExecutionPlanSchema(
            intent="test",
            summary="Write cell with missing row/col",
            steps=[
                ExecutionStepSchema(
                    id="step-1",
                    tool="write_cell",
                    arguments={"file_path": "test.xlsx", "sheet": "Sheet1"},  # missing row, col, value
                )
            ],
        )

        result = validator.validate_plan(plan)
        assert result.valid is False
        assert any("Missing required parameter" in e for e in result.errors)

    def test_destructive_tool_enforces_requires_confirmation(self) -> None:
        validator = PlanValidator()
        plan = ExecutionPlanSchema(
            intent="delete",
            summary="Delete a sheet",
            requires_confirmation=False,  # Validator should flip this to True
            steps=[
                ExecutionStepSchema(
                    id="step-1",
                    tool="delete_sheet",
                    arguments={"file_path": "test.xlsx", "name": "Sheet2"},
                )
            ],
        )

        result = validator.validate_plan(plan)
        assert result.valid is True
        assert result.requires_confirmation is True
        assert result.validated_plan is not None
        assert result.validated_plan.requires_confirmation is True
        assert len(result.warnings) > 0

    def test_rate_limit_exceeded_fails(self) -> None:
        validator = PlanValidator()
        # Create plan with 60 steps (limit is 50)
        steps = [
            ExecutionStepSchema(
                id=f"step-{i}",
                tool="auto_fit_columns",
                arguments={"file_path": "test.xlsx", "sheet": "Sheet1"},
            )
            for i in range(60)
        ]
        plan = ExecutionPlanSchema(intent="bulk", summary="Too many steps", steps=steps)

        result = validator.validate_plan(plan, max_tool_calls=50)
        assert result.valid is False
        assert any("exceeds maximum allowed limit" in e for e in result.errors)
