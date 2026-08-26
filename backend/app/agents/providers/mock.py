"""
AI Excel Studio — Mock AI Provider for Testing & Offline Execution.

Generates deterministic ExecutionPlanSchema instances without requiring live API keys.
"""

from typing import Any

from app.agents.providers.base import AIProvider
from app.schemas.ai import ExecutionPlanSchema, ExecutionStepSchema


class MockProvider(AIProvider):
    """Deterministic Mock AI Provider for automated tests and offline mode."""

    @property
    def provider_name(self) -> str:
        return "mock"

    async def generate_plan(
        self,
        user_prompt: str,
        context: dict[str, Any],
        available_tools: list[dict[str, Any]],
    ) -> ExecutionPlanSchema:
        prompt_lower = user_prompt.lower()
        file_path = context.get("file_path", "test.xlsx")
        sheet_name = context.get("active_sheet", "Sheet1")

        steps: list[ExecutionStepSchema] = []
        requires_confirmation = False

        if "delete" in prompt_lower or "remove sheet" in prompt_lower:
            requires_confirmation = True
            steps.append(
                ExecutionStepSchema(
                    id="step-1",
                    tool="delete_sheet",
                    description="Delete sheet from workbook",
                    arguments={"file_path": file_path, "name": "OldSheet"},
                )
            )
            intent = "delete_sheet"
            summary = "Delete specified sheet from workbook"

        elif "sort" in prompt_lower:
            steps.append(
                ExecutionStepSchema(
                    id="step-1",
                    tool="sort_range",
                    description="Sort rows ascending by column 2",
                    arguments={
                        "file_path": file_path,
                        "sheet": sheet_name,
                        "start_row": 2,
                        "end_row": 10,
                        "start_col": 1,
                        "end_col": 5,
                        "sort_col": 2,
                        "order": "asc",
                    },
                )
            )
            intent = "sort_data"
            summary = f"Sort data rows in sheet '{sheet_name}' by column 2"

        elif "deduplicate" in prompt_lower or "duplicate" in prompt_lower:
            steps.append(
                ExecutionStepSchema(
                    id="step-1",
                    tool="deduplicate",
                    description="Remove duplicate rows",
                    arguments={
                        "file_path": file_path,
                        "sheet": sheet_name,
                        "columns": None,
                        "keep": "first",
                    },
                )
            )
            intent = "clean_data"
            summary = f"Remove duplicate rows in sheet '{sheet_name}'"

        elif "format" in prompt_lower or "style" in prompt_lower:
            steps.append(
                ExecutionStepSchema(
                    id="step-1",
                    tool="apply_header_style",
                    description="Apply Blue Fill header style",
                    arguments={
                        "file_path": file_path,
                        "sheet": sheet_name,
                        "style_name": "blue_fill",
                    },
                )
            )
            steps.append(
                ExecutionStepSchema(
                    id="step-2",
                    tool="auto_fit_columns",
                    description="Auto-fit column widths",
                    arguments={
                        "file_path": file_path,
                        "sheet": sheet_name,
                    },
                )
            )
            intent = "format_workbook"
            summary = f"Format headers and auto-fit columns in sheet '{sheet_name}'"

        else:
            # Default mock plan: Create and populate a sample table
            steps.append(
                ExecutionStepSchema(
                    id="step-1",
                    tool="write_range",
                    description="Write table headers and sample data",
                    arguments={
                        "file_path": file_path,
                        "sheet": sheet_name,
                        "start_row": 1,
                        "start_col": 1,
                        "data_2d": [
                            ["Category", "Q1", "Q2", "Total"],
                            ["Sales", 1000, 1500, 0],
                            ["Marketing", 400, 500, 0],
                        ],
                    },
                )
            )
            steps.append(
                ExecutionStepSchema(
                    id="step-2",
                    tool="set_formula",
                    description="Calculate Total for Sales",
                    arguments={
                        "file_path": file_path,
                        "sheet": sheet_name,
                        "row": 2,
                        "col": 4,
                        "formula": "=SUM(B2:C2)",
                    },
                )
            )
            steps.append(
                ExecutionStepSchema(
                    id="step-3",
                    tool="apply_header_style",
                    description="Apply professional header styling",
                    arguments={
                        "file_path": file_path,
                        "sheet": sheet_name,
                        "style_name": "blue_fill",
                    },
                )
            )
            intent = "spreadsheet_automation"
            summary = f"Create structured table with formula calculations in '{sheet_name}'"

        return ExecutionPlanSchema(
            intent=intent,
            summary=summary,
            requires_confirmation=requires_confirmation,
            steps=steps,
        )

    async def repair_plan(
        self,
        user_prompt: str,
        failed_plan: ExecutionPlanSchema,
        failed_step_index: int,
        error_message: str,
        available_tools: list[dict[str, Any]],
    ) -> ExecutionPlanSchema:
        # Create a repaired copy of the plan starting from the failed step
        repaired_steps = list(failed_plan.steps)
        if 0 <= failed_step_index < len(repaired_steps):
            failed_step = repaired_steps[failed_step_index]
            # Modify step description indicating repair
            repaired_steps[failed_step_index] = ExecutionStepSchema(
                id=f"{failed_step.id}-repaired",
                tool=failed_step.tool,
                description=f"Repaired: {failed_step.description or ''}",
                arguments=dict(failed_step.arguments),
            )

        return ExecutionPlanSchema(
            intent=f"{failed_plan.intent}_repaired",
            summary=f"Repaired plan addressing error: {error_message}",
            requires_confirmation=failed_plan.requires_confirmation,
            steps=repaired_steps[failed_step_index:],
        )

    async def chat(
        self,
        messages: list[dict[str, str]],
        context: dict[str, Any] | None = None,
    ) -> str:
        last_msg = messages[-1]["content"] if messages else ""
        return (
            f"I understand your request: '{last_msg}'. "
            "I can create formulas, format sheets, clean data, and automate spreadsheet operations. "
            "Click 'Generate Plan' or run an AI command to start."
        )
