"""
AI Excel Studio — Excel Tool Registrations.

Registers all ExcelService operations as tool definitions in the ToolRegistry.
Each tool maps to a ToolPermission level and declares its parameter schema.

Call `register_excel_tools()` at startup to populate the registry.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from app.application.services.excel_service import ExcelService
from app.core.constants import ToolPermission
from app.core.logging import get_logger
from app.domain.excel_enums import DuplicateKeep, FilterOperator, HeaderStyle, SortOrder
from app.tools.registry import ToolDefinition, ToolParameter, ToolRegistry

logger = get_logger(__name__)


def register_excel_tools(registry: ToolRegistry | None = None) -> None:
    """Register all Excel tool definitions in the global ToolRegistry."""
    registry = registry or ToolRegistry()

    # ==================================================================
    # Workbook Lifecycle — FILE_CREATE
    # ==================================================================

    registry.register(ToolDefinition(
        name="create_workbook",
        description="Create a new .xlsx workbook with specified sheet names.",
        parameters=[
            ToolParameter(name="file_path", type="string", description="Target file path."),
            ToolParameter(
                name="sheet_names", type="array",
                description="List of sheet names to create.", required=False, default=None,
            ),
        ],
        permission=ToolPermission.FILE_CREATE,
        handler=_create_workbook,
    ))

    # ==================================================================
    # Workbook Info — READ_ONLY
    # ==================================================================

    registry.register(ToolDefinition(
        name="get_workbook_info",
        description="Return metadata for a workbook: sheets, row/col counts.",
        parameters=[
            ToolParameter(name="file_path", type="string", description="Path to the workbook."),
        ],
        permission=ToolPermission.READ_ONLY,
        handler=_get_workbook_info,
    ))

    registry.register(ToolDefinition(
        name="validate_workbook",
        description="Validate a workbook by reopening and checking integrity.",
        parameters=[
            ToolParameter(name="file_path", type="string", description="Path to the workbook."),
        ],
        permission=ToolPermission.READ_ONLY,
        handler=_validate_workbook,
    ))

    registry.register(ToolDefinition(
        name="list_sheets",
        description="List all sheets in a workbook with row/column counts.",
        parameters=[
            ToolParameter(name="file_path", type="string", description="Path to the workbook."),
        ],
        permission=ToolPermission.READ_ONLY,
        handler=_list_sheets,
    ))

    registry.register(ToolDefinition(
        name="get_preview",
        description="Return a paginated preview of sheet data for the UI.",
        parameters=[
            ToolParameter(name="file_path", type="string", description="Path to the workbook."),
            ToolParameter(
                name="sheet", type="string", description="Sheet name.",
                required=False, default=None,
            ),
            ToolParameter(
                name="max_rows", type="integer",
                description="Maximum rows to return.", required=False, default=100,
            ),
            ToolParameter(
                name="page", type="integer",
                description="Page number (1-indexed).", required=False, default=1,
            ),
            ToolParameter(
                name="page_size", type="integer",
                description="Rows per page.", required=False, default=None,
            ),
        ],
        permission=ToolPermission.READ_ONLY,
        handler=_get_preview,
    ))

    # ==================================================================
    # Cell / Range Read — READ_ONLY
    # ==================================================================

    registry.register(ToolDefinition(
        name="read_cell",
        description="Read a single cell value, type, and format.",
        parameters=[
            ToolParameter(name="file_path", type="string", description="Path to the workbook."),
            ToolParameter(name="sheet", type="string", description="Sheet name."),
            ToolParameter(name="row", type="integer", description="Row number (1-indexed)."),
            ToolParameter(name="col", type="integer", description="Column number (1-indexed)."),
        ],
        permission=ToolPermission.READ_ONLY,
        handler=_read_cell,
    ))

    registry.register(ToolDefinition(
        name="read_range",
        description="Read a rectangular range as a 2D list.",
        parameters=[
            ToolParameter(name="file_path", type="string", description="Path to the workbook."),
            ToolParameter(name="sheet", type="string", description="Sheet name."),
            ToolParameter(name="start_row", type="integer", description="Start row."),
            ToolParameter(name="start_col", type="integer", description="Start column."),
            ToolParameter(name="end_row", type="integer", description="End row."),
            ToolParameter(name="end_col", type="integer", description="End column."),
        ],
        permission=ToolPermission.READ_ONLY,
        handler=_read_range,
    ))

    # ==================================================================
    # Sheet Operations — DATA_MODIFY
    # ==================================================================

    registry.register(ToolDefinition(
        name="add_sheet",
        description="Add a new sheet to a workbook.",
        parameters=[
            ToolParameter(name="file_path", type="string", description="Path to the workbook."),
            ToolParameter(name="name", type="string", description="New sheet name."),
            ToolParameter(
                name="position", type="integer",
                description="Insert position (0-indexed).", required=False, default=None,
            ),
        ],
        permission=ToolPermission.DATA_MODIFY,
        handler=_add_sheet,
    ))

    registry.register(ToolDefinition(
        name="rename_sheet",
        description="Rename a sheet in a workbook.",
        parameters=[
            ToolParameter(name="file_path", type="string", description="Path to the workbook."),
            ToolParameter(name="old_name", type="string", description="Current sheet name."),
            ToolParameter(name="new_name", type="string", description="New sheet name."),
        ],
        permission=ToolPermission.DATA_MODIFY,
        handler=_rename_sheet,
    ))

    registry.register(ToolDefinition(
        name="delete_sheet",
        description="Delete a sheet from a workbook.",
        parameters=[
            ToolParameter(name="file_path", type="string", description="Path to the workbook."),
            ToolParameter(name="name", type="string", description="Sheet name to delete."),
        ],
        permission=ToolPermission.DESTRUCTIVE,
        handler=_delete_sheet,
    ))

    # ==================================================================
    # Cell / Range Write — DATA_MODIFY
    # ==================================================================

    registry.register(ToolDefinition(
        name="write_cell",
        description="Write a value to a single cell.",
        parameters=[
            ToolParameter(name="file_path", type="string", description="Path to the workbook."),
            ToolParameter(name="sheet", type="string", description="Sheet name."),
            ToolParameter(name="row", type="integer", description="Row number."),
            ToolParameter(name="col", type="integer", description="Column number."),
            ToolParameter(name="value", type="string", description="Value to write."),
            ToolParameter(
                name="number_format", type="string",
                description="Number format.", required=False, default=None,
            ),
        ],
        permission=ToolPermission.DATA_MODIFY,
        handler=_write_cell,
    ))

    registry.register(ToolDefinition(
        name="write_range",
        description="Bulk-write a 2D array to a range.",
        parameters=[
            ToolParameter(name="file_path", type="string", description="Path to the workbook."),
            ToolParameter(name="sheet", type="string", description="Sheet name."),
            ToolParameter(name="start_row", type="integer", description="Start row."),
            ToolParameter(name="start_col", type="integer", description="Start column."),
            ToolParameter(name="data_2d", type="array", description="2D array of values."),
        ],
        permission=ToolPermission.DATA_MODIFY,
        handler=_write_range,
    ))

    # ==================================================================
    # Data Operations — DATA_MODIFY
    # ==================================================================

    registry.register(ToolDefinition(
        name="sort_range",
        description="Sort rows in a range by a column.",
        parameters=[
            ToolParameter(name="file_path", type="string", description="Path to the workbook."),
            ToolParameter(name="sheet", type="string", description="Sheet name."),
            ToolParameter(name="start_row", type="integer", description="First data row."),
            ToolParameter(name="end_row", type="integer", description="Last data row."),
            ToolParameter(name="start_col", type="integer", description="First column."),
            ToolParameter(name="end_col", type="integer", description="Last column."),
            ToolParameter(name="sort_col", type="integer", description="Column to sort by."),
            ToolParameter(
                name="order", type="string", description="Sort order.",
                required=False, default="asc", enum=["asc", "desc"],
            ),
        ],
        permission=ToolPermission.DATA_MODIFY,
        handler=_sort_range,
    ))

    registry.register(ToolDefinition(
        name="filter_rows",
        description="Filter rows matching a condition. Returns matching data (read-only).",
        parameters=[
            ToolParameter(name="file_path", type="string", description="Path to the workbook."),
            ToolParameter(name="sheet", type="string", description="Sheet name."),
            ToolParameter(name="col", type="integer", description="Column to filter on."),
            ToolParameter(name="operator", type="string", description="Filter operator.",
                          enum=[e.value for e in FilterOperator]),
            ToolParameter(name="value", type="string", description="Filter value.",
                          required=False, default=None),
        ],
        permission=ToolPermission.READ_ONLY,
        handler=_filter_rows,
    ))

    registry.register(ToolDefinition(
        name="deduplicate",
        description="Remove duplicate rows in-place.",
        parameters=[
            ToolParameter(name="file_path", type="string", description="Path to the workbook."),
            ToolParameter(name="sheet", type="string", description="Sheet name."),
            ToolParameter(
                name="columns", type="array",
                description="Column numbers to consider.", required=False, default=None,
            ),
            ToolParameter(
                name="keep", type="string", description="Which duplicate to keep.",
                required=False, default="first", enum=["first", "last"],
            ),
        ],
        permission=ToolPermission.DATA_MODIFY,
        handler=_deduplicate,
    ))

    registry.register(ToolDefinition(
        name="find_replace",
        description="Find and replace text values in a range.",
        parameters=[
            ToolParameter(name="file_path", type="string", description="Path to the workbook."),
            ToolParameter(name="sheet", type="string", description="Sheet name."),
            ToolParameter(name="find_val", type="string", description="Text to find."),
            ToolParameter(name="replace_val", type="string", description="Replacement text."),
            ToolParameter(
                name="match_case", type="boolean",
                description="Case-sensitive.", required=False, default=False,
            ),
        ],
        permission=ToolPermission.DATA_MODIFY,
        handler=_find_replace,
    ))

    # ==================================================================
    # Row / Column Operations — DATA_MODIFY
    # ==================================================================

    registry.register(ToolDefinition(
        name="insert_rows",
        description="Insert blank rows at a position.",
        parameters=[
            ToolParameter(name="file_path", type="string", description="Path to the workbook."),
            ToolParameter(name="sheet", type="string", description="Sheet name."),
            ToolParameter(name="position", type="integer", description="Insert position."),
            ToolParameter(
                name="count", type="integer",
                description="Number of rows.", required=False, default=1,
            ),
        ],
        permission=ToolPermission.DATA_MODIFY,
        handler=_insert_rows,
    ))

    registry.register(ToolDefinition(
        name="delete_rows",
        description="Delete rows from start to end (inclusive).",
        parameters=[
            ToolParameter(name="file_path", type="string", description="Path to the workbook."),
            ToolParameter(name="sheet", type="string", description="Sheet name."),
            ToolParameter(name="start", type="integer", description="Start row."),
            ToolParameter(name="end", type="integer", description="End row."),
        ],
        permission=ToolPermission.DESTRUCTIVE,
        handler=_delete_rows,
    ))

    registry.register(ToolDefinition(
        name="insert_columns",
        description="Insert blank columns at a position.",
        parameters=[
            ToolParameter(name="file_path", type="string", description="Path to the workbook."),
            ToolParameter(name="sheet", type="string", description="Sheet name."),
            ToolParameter(name="position", type="integer", description="Insert position."),
            ToolParameter(
                name="count", type="integer",
                description="Number of columns.", required=False, default=1,
            ),
        ],
        permission=ToolPermission.DATA_MODIFY,
        handler=_insert_columns,
    ))

    registry.register(ToolDefinition(
        name="delete_columns",
        description="Delete columns from start to end (inclusive).",
        parameters=[
            ToolParameter(name="file_path", type="string", description="Path to the workbook."),
            ToolParameter(name="sheet", type="string", description="Sheet name."),
            ToolParameter(name="start", type="integer", description="Start column."),
            ToolParameter(name="end", type="integer", description="End column."),
        ],
        permission=ToolPermission.DESTRUCTIVE,
        handler=_delete_columns,
    ))

    # ==================================================================
    # Formatting — DATA_MODIFY
    # ==================================================================

    registry.register(ToolDefinition(
        name="set_cell_format",
        description="Apply formatting to a cell range.",
        parameters=[
            ToolParameter(name="file_path", type="string", description="Path to the workbook."),
            ToolParameter(name="sheet", type="string", description="Sheet name."),
            ToolParameter(name="start_row", type="integer", description="Start row."),
            ToolParameter(name="start_col", type="integer", description="Start column."),
            ToolParameter(name="end_row", type="integer", description="End row."),
            ToolParameter(name="end_col", type="integer", description="End column."),
            ToolParameter(name="format_dict", type="object", description="Format properties."),
        ],
        permission=ToolPermission.DATA_MODIFY,
        handler=_set_cell_format,
    ))

    registry.register(ToolDefinition(
        name="auto_fit_columns",
        description="Auto-size column widths based on content.",
        parameters=[
            ToolParameter(name="file_path", type="string", description="Path to the workbook."),
            ToolParameter(name="sheet", type="string", description="Sheet name."),
        ],
        permission=ToolPermission.DATA_MODIFY,
        handler=_auto_fit_columns,
    ))

    registry.register(ToolDefinition(
        name="apply_header_style",
        description="Apply a predefined style preset to the header row.",
        parameters=[
            ToolParameter(name="file_path", type="string", description="Path to the workbook."),
            ToolParameter(name="sheet", type="string", description="Sheet name."),
            ToolParameter(
                name="style_name", type="string",
                description="Style preset name.",
                required=False, default="default",
                enum=[s.value for s in HeaderStyle],
            ),
        ],
        permission=ToolPermission.DATA_MODIFY,
        handler=_apply_header_style,
    ))

    registry.register(ToolDefinition(
        name="merge_cells",
        description="Merge a range of cells.",
        parameters=[
            ToolParameter(name="file_path", type="string", description="Path to the workbook."),
            ToolParameter(name="sheet", type="string", description="Sheet name."),
            ToolParameter(name="start_row", type="integer", description="Start row."),
            ToolParameter(name="start_col", type="integer", description="Start column."),
            ToolParameter(name="end_row", type="integer", description="End row."),
            ToolParameter(name="end_col", type="integer", description="End column."),
        ],
        permission=ToolPermission.DATA_MODIFY,
        handler=_merge_cells,
    ))

    # ==================================================================
    # Formulas — DATA_MODIFY
    # ==================================================================

    registry.register(ToolDefinition(
        name="set_formula",
        description="Write a formula to a cell.",
        parameters=[
            ToolParameter(name="file_path", type="string", description="Path to the workbook."),
            ToolParameter(name="sheet", type="string", description="Sheet name."),
            ToolParameter(name="row", type="integer", description="Row number."),
            ToolParameter(name="col", type="integer", description="Column number."),
            ToolParameter(name="formula", type="string", description="Formula string."),
        ],
        permission=ToolPermission.DATA_MODIFY,
        handler=_set_formula,
    ))

    registry.register(ToolDefinition(
        name="fill_formula_down",
        description="Copy a formula from a source row down for N rows.",
        parameters=[
            ToolParameter(name="file_path", type="string", description="Path to the workbook."),
            ToolParameter(name="sheet", type="string", description="Sheet name."),
            ToolParameter(name="source_row", type="integer", description="Source row."),
            ToolParameter(name="col", type="integer", description="Column number."),
            ToolParameter(name="num_rows", type="integer", description="Number of rows to fill."),
        ],
        permission=ToolPermission.DATA_MODIFY,
        handler=_fill_formula_down,
    ))

    logger.info("Registered Excel tools", count=len(registry.list_tools()))


# ======================================================================
# Handler wrappers
#
# These thin wrappers open/save workbooks around ExcelService calls so
# that each tool call is atomic: open → operate → save → return.
# ======================================================================

def _create_workbook(file_path: str, sheet_names: list[str] | None = None) -> dict[str, Any]:
    path = ExcelService.create_workbook(Path(file_path), sheet_names)
    return {"path": str(path), "sheets": sheet_names or ["Sheet"]}


def _get_workbook_info(file_path: str) -> dict[str, Any]:
    return ExcelService.get_workbook_info(Path(file_path))


def _validate_workbook(file_path: str) -> dict[str, Any]:
    return ExcelService.validate_workbook(Path(file_path))


def _list_sheets(file_path: str) -> list[dict[str, Any]]:
    return ExcelService.list_sheets(Path(file_path))


def _get_preview(
    file_path: str,
    sheet: str | None = None,
    max_rows: int = 100,
    page: int = 1,
    page_size: int | None = None,
) -> dict[str, Any]:
    return ExcelService.get_preview(Path(file_path), sheet, max_rows, page, page_size)


def _read_cell(file_path: str, sheet: str, row: int, col: int) -> dict[str, Any]:
    wb = ExcelService.open_workbook(Path(file_path))
    result = ExcelService.read_cell(wb, sheet, row, col)
    wb.close()
    return result


def _read_range(
    file_path: str, sheet: str,
    start_row: int, start_col: int,
    end_row: int, end_col: int,
) -> list[list[Any]]:
    wb = ExcelService.open_workbook(Path(file_path))
    result = ExcelService.read_range(wb, sheet, start_row, start_col, end_row, end_col)
    wb.close()
    return result


def _add_sheet(file_path: str, name: str, position: int | None = None) -> dict[str, Any]:
    wb = ExcelService.open_workbook(Path(file_path))
    ExcelService.add_sheet(wb, name, position)
    ExcelService.save_workbook(wb, Path(file_path))
    return {"sheet": name, "position": position}


def _rename_sheet(file_path: str, old_name: str, new_name: str) -> dict[str, Any]:
    wb = ExcelService.open_workbook(Path(file_path))
    ExcelService.rename_sheet(wb, old_name, new_name)
    ExcelService.save_workbook(wb, Path(file_path))
    return {"old_name": old_name, "new_name": new_name}


def _delete_sheet(file_path: str, name: str) -> dict[str, Any]:
    wb = ExcelService.open_workbook(Path(file_path))
    ExcelService.delete_sheet(wb, name)
    ExcelService.save_workbook(wb, Path(file_path))
    return {"deleted": name}


def _write_cell(
    file_path: str, sheet: str,
    row: int, col: int, value: Any,
    number_format: str | None = None,
) -> dict[str, Any]:
    wb = ExcelService.open_workbook(Path(file_path))
    ExcelService.write_cell(wb, sheet, row, col, value, number_format)
    ExcelService.save_workbook(wb, Path(file_path))
    return {"row": row, "col": col, "value": value}


def _write_range(
    file_path: str, sheet: str,
    start_row: int, start_col: int,
    data_2d: list[list[Any]],
) -> dict[str, Any]:
    wb = ExcelService.open_workbook(Path(file_path))
    ExcelService.write_range(wb, sheet, start_row, start_col, data_2d)
    ExcelService.save_workbook(wb, Path(file_path))
    return {"rows_written": len(data_2d)}


def _sort_range(
    file_path: str, sheet: str,
    start_row: int, end_row: int,
    start_col: int, end_col: int,
    sort_col: int, order: str = "asc",
) -> dict[str, Any]:
    wb = ExcelService.open_workbook(Path(file_path))
    ExcelService.sort_range(wb, sheet, start_row, end_row, start_col, end_col, sort_col, SortOrder(order))
    ExcelService.save_workbook(wb, Path(file_path))
    return {"sorted": True, "order": order}


def _filter_rows(
    file_path: str, sheet: str,
    col: int, operator: str,
    value: Any = None,
) -> dict[str, Any]:
    wb = ExcelService.open_workbook(Path(file_path))
    rows = ExcelService.filter_rows(wb, sheet, col, FilterOperator(operator), value)
    wb.close()
    return {"matching_rows": len(rows), "rows": rows}


def _deduplicate(
    file_path: str, sheet: str,
    columns: list[int] | None = None,
    keep: str = "first",
) -> dict[str, Any]:
    wb = ExcelService.open_workbook(Path(file_path))
    removed = ExcelService.deduplicate(wb, sheet, columns, DuplicateKeep(keep))
    ExcelService.save_workbook(wb, Path(file_path))
    return {"rows_removed": removed}


def _find_replace(
    file_path: str, sheet: str,
    find_val: str, replace_val: str,
    match_case: bool = False,
) -> dict[str, Any]:
    wb = ExcelService.open_workbook(Path(file_path))
    count = ExcelService.find_replace(wb, sheet, find_val, replace_val, match_case=match_case)
    ExcelService.save_workbook(wb, Path(file_path))
    return {"replacements": count}


def _insert_rows(file_path: str, sheet: str, position: int, count: int = 1) -> dict[str, Any]:
    wb = ExcelService.open_workbook(Path(file_path))
    ExcelService.insert_rows(wb, sheet, position, count)
    ExcelService.save_workbook(wb, Path(file_path))
    return {"inserted": count, "position": position}


def _delete_rows(file_path: str, sheet: str, start: int, end: int) -> dict[str, Any]:
    wb = ExcelService.open_workbook(Path(file_path))
    ExcelService.delete_rows(wb, sheet, start, end)
    ExcelService.save_workbook(wb, Path(file_path))
    return {"deleted": end - start + 1}


def _insert_columns(file_path: str, sheet: str, position: int, count: int = 1) -> dict[str, Any]:
    wb = ExcelService.open_workbook(Path(file_path))
    ExcelService.insert_columns(wb, sheet, position, count)
    ExcelService.save_workbook(wb, Path(file_path))
    return {"inserted": count, "position": position}


def _delete_columns(file_path: str, sheet: str, start: int, end: int) -> dict[str, Any]:
    wb = ExcelService.open_workbook(Path(file_path))
    ExcelService.delete_columns(wb, sheet, start, end)
    ExcelService.save_workbook(wb, Path(file_path))
    return {"deleted": end - start + 1}


def _set_cell_format(
    file_path: str, sheet: str,
    start_row: int, start_col: int,
    end_row: int, end_col: int,
    format_dict: dict[str, Any],
) -> dict[str, Any]:
    wb = ExcelService.open_workbook(Path(file_path))
    ExcelService.set_cell_format(wb, sheet, start_row, start_col, end_row, end_col, format_dict)
    ExcelService.save_workbook(wb, Path(file_path))
    return {"formatted": True}


def _auto_fit_columns(file_path: str, sheet: str) -> dict[str, Any]:
    wb = ExcelService.open_workbook(Path(file_path))
    ExcelService.auto_fit_columns(wb, sheet)
    ExcelService.save_workbook(wb, Path(file_path))
    return {"auto_fitted": True}


def _apply_header_style(
    file_path: str, sheet: str,
    style_name: str = "default",
) -> dict[str, Any]:
    wb = ExcelService.open_workbook(Path(file_path))
    ExcelService.apply_header_style(wb, sheet, HeaderStyle(style_name))
    ExcelService.save_workbook(wb, Path(file_path))
    return {"style_applied": style_name}


def _merge_cells(
    file_path: str, sheet: str,
    start_row: int, start_col: int,
    end_row: int, end_col: int,
) -> dict[str, Any]:
    wb = ExcelService.open_workbook(Path(file_path))
    ExcelService.merge_cells(wb, sheet, start_row, start_col, end_row, end_col)
    ExcelService.save_workbook(wb, Path(file_path))
    return {"merged": True}


def _set_formula(
    file_path: str, sheet: str,
    row: int, col: int, formula: str,
) -> dict[str, Any]:
    wb = ExcelService.open_workbook(Path(file_path))
    ExcelService.set_formula(wb, sheet, row, col, formula)
    ExcelService.save_workbook(wb, Path(file_path))
    return {"row": row, "col": col, "formula": formula}


def _fill_formula_down(
    file_path: str, sheet: str,
    source_row: int, col: int, num_rows: int,
) -> dict[str, Any]:
    wb = ExcelService.open_workbook(Path(file_path))
    ExcelService.fill_formula_down(wb, sheet, source_row, col, num_rows)
    ExcelService.save_workbook(wb, Path(file_path))
    return {"filled": num_rows}
