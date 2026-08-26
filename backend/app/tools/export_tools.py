"""
AI Excel Studio — Export Tools.

Deterministic tool definitions for exporting spreadsheet sheets into multiple formats
(CSV, TSV, JSON, PDF, HTML) registered in ToolRegistry.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from app.application.services.export_service import ExportService
from app.core.constants import ToolPermission
from app.core.logging import get_logger
from app.tools.registry import ToolDefinition, ToolParameter, ToolRegistry

logger = get_logger(__name__)


def register_export_tools(registry: ToolRegistry | None = None) -> None:
    """Register Export tools in the global ToolRegistry."""
    reg = registry or ToolRegistry()

    # 1. export_sheet_to_csv
    reg.register(ToolDefinition(
        name="export_sheet_to_csv",
        description="Export a workbook sheet as a standard CSV or TSV file.",
        permission=ToolPermission.FILE_CREATE,
        parameters=[
            ToolParameter(name="file_path", type="string", description="Source workbook file path (.xlsx).", required=True),
            ToolParameter(name="sheet_name", type="string", description="Source sheet name.", required=True),
            ToolParameter(name="target_path", type="string", description="Target destination file path (.csv or .tsv).", required=True),
            ToolParameter(name="delimiter", type="string", description="Delimiter character (default ',').", required=False, default=","),
        ],
        handler=_handle_export_sheet_to_csv,
    ))

    # 2. export_sheet_to_json
    reg.register(ToolDefinition(
        name="export_sheet_to_json",
        description="Export a workbook sheet as a structured JSON file.",
        permission=ToolPermission.FILE_CREATE,
        parameters=[
            ToolParameter(name="file_path", type="string", description="Source workbook file path (.xlsx).", required=True),
            ToolParameter(name="sheet_name", type="string", description="Source sheet name.", required=True),
            ToolParameter(name="target_path", type="string", description="Target destination file path (.json).", required=True),
        ],
        handler=_handle_export_sheet_to_json,
    ))

    # 3. export_sheet_to_pdf
    reg.register(ToolDefinition(
        name="export_sheet_to_pdf",
        description="Export a workbook sheet as a styled printable PDF report.",
        permission=ToolPermission.FILE_CREATE,
        parameters=[
            ToolParameter(name="file_path", type="string", description="Source workbook file path (.xlsx).", required=True),
            ToolParameter(name="sheet_name", type="string", description="Source sheet name.", required=True),
            ToolParameter(name="target_path", type="string", description="Target destination file path (.pdf).", required=True),
            ToolParameter(name="title", type="string", description="Optional report document title.", required=False, default=None),
        ],
        handler=_handle_export_sheet_to_pdf,
    ))

    # 4. export_sheet_to_html
    reg.register(ToolDefinition(
        name="export_sheet_to_html",
        description="Export a workbook sheet as an interactive standalone HTML web page.",
        permission=ToolPermission.FILE_CREATE,
        parameters=[
            ToolParameter(name="file_path", type="string", description="Source workbook file path (.xlsx).", required=True),
            ToolParameter(name="sheet_name", type="string", description="Source sheet name.", required=True),
            ToolParameter(name="target_path", type="string", description="Target destination file path (.html).", required=True),
            ToolParameter(name="title", type="string", description="Optional report title.", required=False, default=None),
        ],
        handler=_handle_export_sheet_to_html,
    ))

    logger.info("Registered Export tools", count=4)


# ----------------------------------------------------------------------
# Tool Handlers
# ----------------------------------------------------------------------

def _handle_export_sheet_to_csv(
    file_path: str,
    sheet_name: str,
    target_path: str,
    delimiter: str = ",",
) -> dict[str, Any]:
    saved = ExportService.export_sheet_to_csv(
        file_path=Path(file_path),
        sheet_name=sheet_name,
        target_path=Path(target_path),
        delimiter=delimiter,
    )
    return {
        "success": True,
        "format": "csv" if delimiter == "," else "tsv",
        "file_path": str(saved),
        "sheet_name": sheet_name,
    }


def _handle_export_sheet_to_json(
    file_path: str,
    sheet_name: str,
    target_path: str,
) -> dict[str, Any]:
    saved = ExportService.export_sheet_to_json(
        file_path=Path(file_path),
        sheet_name=sheet_name,
        target_path=Path(target_path),
    )
    return {
        "success": True,
        "format": "json",
        "file_path": str(saved),
        "sheet_name": sheet_name,
    }


def _handle_export_sheet_to_pdf(
    file_path: str,
    sheet_name: str,
    target_path: str,
    title: str | None = None,
) -> dict[str, Any]:
    saved = ExportService.export_sheet_to_pdf(
        file_path=Path(file_path),
        sheet_name=sheet_name,
        target_path=Path(target_path),
        title=title,
    )
    return {
        "success": True,
        "format": "pdf",
        "file_path": str(saved),
        "sheet_name": sheet_name,
    }


def _handle_export_sheet_to_html(
    file_path: str,
    sheet_name: str,
    target_path: str,
    title: str | None = None,
) -> dict[str, Any]:
    saved = ExportService.export_sheet_to_html(
        file_path=Path(file_path),
        sheet_name=sheet_name,
        target_path=Path(target_path),
        title=title,
    )
    return {
        "success": True,
        "format": "html",
        "file_path": str(saved),
        "sheet_name": sheet_name,
    }
