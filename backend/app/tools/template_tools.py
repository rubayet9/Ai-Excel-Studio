"""
AI Excel Studio — Template Tools.

Deterministic tool definitions for listing and instantiating spreadsheet templates
registered in ToolRegistry for AI command orchestration.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from app.application.services.template_service import TemplateService
from app.core.constants import ToolPermission
from app.core.logging import get_logger
from app.tools.registry import ToolDefinition, ToolParameter, ToolRegistry

logger = get_logger(__name__)


def register_template_tools(registry: ToolRegistry | None = None) -> None:
    """Register Template tools in the global ToolRegistry."""
    reg = registry or ToolRegistry()

    # 1. list_templates
    reg.register(ToolDefinition(
        name="list_templates",
        description="List all available built-in Excel templates with categories and descriptions.",
        permission=ToolPermission.READ_ONLY,
        parameters=[],
        handler=_handle_list_templates,
    ))

    # 2. create_workbook_from_template
    reg.register(ToolDefinition(
        name="create_workbook_from_template",
        description="Instantiate a new Excel workbook file from a built-in template (e.g. 'financial_pnl', 'sales_invoice').",
        permission=ToolPermission.FILE_CREATE,
        parameters=[
            ToolParameter(name="template_id", type="string", description="ID of the template (e.g. 'financial_pnl', 'sales_invoice', 'lead_tracker').", required=True),
            ToolParameter(name="file_path", type="string", description="Target destination file path (.xlsx).", required=True),
            ToolParameter(name="sheet_name", type="string", description="Optional custom sheet name.", required=False, default=None),
        ],
        handler=_handle_create_workbook_from_template,
    ))

    logger.info("Registered Template tools", count=2)


# ----------------------------------------------------------------------
# Tool Handlers
# ----------------------------------------------------------------------

def _handle_list_templates() -> dict[str, Any]:
    templates = TemplateService.list_templates()
    return {
        "success": True,
        "total_templates": len(templates),
        "templates": templates,
    }


def _handle_create_workbook_from_template(
    template_id: str,
    file_path: str,
    sheet_name: str | None = None,
) -> dict[str, Any]:
    saved_path = TemplateService.instantiate_template(
        template_id=template_id,
        file_path=Path(file_path),
        sheet_name=sheet_name,
    )
    meta = TemplateService.get_template(template_id)
    return {
        "success": True,
        "template_id": template_id,
        "template_name": meta["name"],
        "file_path": str(saved_path),
        "sheet_name": sheet_name or meta["sheet_name"],
    }
