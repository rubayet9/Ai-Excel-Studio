"""
AI Excel Studio — AI Orchestrator Unit Tests.

Tests plan generation, validation, error recovery loop, and tool step execution.
"""

from pathlib import Path

import pytest

from app.agents.orchestrator import AIOrchestrator
from app.agents.providers.mock import MockProvider
from app.application.services.excel_service import ExcelService
from app.schemas.ai import ExecutionPlanSchema
from app.tools.excel_tools import register_excel_tools
from app.tools.registry import ToolRegistry


@pytest.fixture(autouse=True)
def setup_tools() -> None:
    ToolRegistry.reset()
    register_excel_tools()


@pytest.mark.asyncio
class TestAIOrchestrator:
    """Tests for AIOrchestrator plan generation and step execution."""

    async def test_generate_and_validate_plan(self, tmp_path: Path) -> None:
        file_path = tmp_path / "test.xlsx"
        ExcelService.create_workbook(file_path, ["Sheet1"])

        orchestrator = AIOrchestrator(provider=MockProvider())
        plan = await orchestrator.generate_and_validate_plan(
            user_prompt="Create sample table with formulas",
            context={"file_path": str(file_path), "active_sheet": "Sheet1"},
        )

        assert isinstance(plan, ExecutionPlanSchema)
        assert len(plan.steps) > 0

    async def test_execute_step_success(self, tmp_path: Path) -> None:
        file_path = tmp_path / "exec.xlsx"
        ExcelService.create_workbook(file_path, ["Data"])

        orchestrator = AIOrchestrator(provider=MockProvider())
        result = orchestrator.execute_step(
            tool_name="write_cell",
            arguments={
                "file_path": str(file_path),
                "sheet": "Data",
                "row": 1,
                "col": 1,
                "value": "Hello AI",
            },
        )

        assert result.success is True
        assert result.tool_name == "write_cell"

        # Verify on disk
        wb = ExcelService.open_workbook(file_path)
        assert wb["Data"].cell(1, 1).value == "Hello AI"
        wb.close()

    async def test_repair_plan_after_step_failure(self, tmp_path: Path) -> None:
        file_path = tmp_path / "repair.xlsx"
        ExcelService.create_workbook(file_path, ["Data"])

        orchestrator = AIOrchestrator(provider=MockProvider())
        initial_plan = await orchestrator.generate_and_validate_plan(
            user_prompt="Format the sheet",
            context={"file_path": str(file_path), "active_sheet": "Data"},
        )

        repaired = await orchestrator.repair_plan_after_step_failure(
            user_prompt="Format the sheet",
            failed_plan=initial_plan,
            failed_step_index=0,
            error_message="Sample error for testing repair",
        )

        assert isinstance(repaired, ExecutionPlanSchema)
        assert len(repaired.steps) > 0
