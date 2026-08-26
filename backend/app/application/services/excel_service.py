"""
AI Excel Studio — Core Excel Service.

Deterministic Excel operations using openpyxl for read/write and optional
XlsxWriter for high-performance bulk writes.  Every save verifies integrity
via SHA-256 hash and re-open validation.

All methods are stateless class methods that operate on file paths or
openpyxl Workbook objects — no hidden state, no AI involvement.
"""

from __future__ import annotations

import hashlib
from copy import copy
from datetime import date, datetime, time
from pathlib import Path
from typing import Any

from openpyxl import Workbook, load_workbook
from openpyxl.cell.cell import Cell
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.worksheet import Worksheet

from app.core.constants import HEADER_ROW_INDEX, MAX_PREVIEW_ROWS
from app.core.exceptions import WorkbookCorruptError, WorkbookError
from app.core.logging import get_logger
from app.domain.excel_enums import (
    CellDataType,
    DuplicateKeep,
    FilterOperator,
    HeaderStyle,
    SortOrder,
)

logger = get_logger(__name__)


# ---------------------------------------------------------------------------
# Header style presets
# ---------------------------------------------------------------------------
_HEADER_STYLES: dict[str, dict[str, Any]] = {
    HeaderStyle.DEFAULT: {
        "font": Font(bold=True, size=11),
        "alignment": Alignment(horizontal="center"),
    },
    HeaderStyle.BOLD_BORDER: {
        "font": Font(bold=True, size=11),
        "border": Border(bottom=Side(style="thin")),
        "alignment": Alignment(horizontal="center"),
    },
    HeaderStyle.BLUE_FILL: {
        "font": Font(bold=True, size=11, color="FFFFFF"),
        "fill": PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid"),
        "alignment": Alignment(horizontal="center"),
    },
    HeaderStyle.DARK_FILL: {
        "font": Font(bold=True, size=11, color="FFFFFF"),
        "fill": PatternFill(start_color="333333", end_color="333333", fill_type="solid"),
        "alignment": Alignment(horizontal="center"),
    },
    HeaderStyle.GREEN_ACCENT: {
        "font": Font(bold=True, size=11, color="FFFFFF"),
        "fill": PatternFill(start_color="70AD47", end_color="70AD47", fill_type="solid"),
        "alignment": Alignment(horizontal="center"),
    },
}


class ExcelService:
    """Deterministic Excel operations backed by openpyxl."""

    # ------------------------------------------------------------------
    # Workbook lifecycle
    # ------------------------------------------------------------------

    @staticmethod
    def create_workbook(
        file_path: Path | str,
        sheet_names: list[str] | None = None,
    ) -> Path:
        """
        Create a new .xlsx workbook with the given sheet names.

        Returns the resolved file path after save + integrity check.
        """
        wb = Workbook()
        if sheet_names:
            # Rename the default sheet to the first name
            default_sheet = wb.active
            if default_sheet is not None:
                default_sheet.title = sheet_names[0]
            # Create additional sheets
            for name in sheet_names[1:]:
                wb.create_sheet(title=name)
        saved_path = ExcelService.save_workbook(wb, file_path)
        logger.info("Created workbook", path=str(saved_path), sheets=sheet_names)
        return saved_path

    @staticmethod
    def open_workbook(
        file_path: Path | str,
        data_only: bool = False,
    ) -> Workbook:
        """
        Open and validate an existing .xlsx workbook.

        Args:
            file_path: Path to the workbook.
            data_only: If True, read cached formula results instead of formulas.

        Raises:
            WorkbookCorruptError: If the file cannot be parsed.
        """
        path = Path(file_path).resolve()
        if not path.exists():
            raise WorkbookError(
                f"Workbook file does not exist: {path.name}",
                details={"path": str(path)},
            )
        try:
            wb = load_workbook(str(path), data_only=data_only)
        except Exception as exc:
            raise WorkbookCorruptError(path.name) from exc
        return wb

    @staticmethod
    def save_workbook(
        wb: Workbook,
        file_path: Path | str,
    ) -> Path:
        """
        Save workbook, compute SHA-256 of the saved file, and verify by
        reopening.  Returns the resolved path.

        Raises:
            WorkbookError: If the integrity check fails.
        """
        path = Path(file_path).resolve()
        path.parent.mkdir(parents=True, exist_ok=True)
        wb.save(str(path))

        # Compute hash of the written file
        sha256 = hashlib.sha256(path.read_bytes()).hexdigest()

        # Validate by reopening
        try:
            load_workbook(str(path))
        except Exception as exc:
            raise WorkbookError(
                f"Integrity check failed after save: {path.name}",
                details={"path": str(path), "sha256": sha256},
            ) from exc

        logger.debug("Saved workbook", path=str(path), sha256=sha256)
        return path

    @staticmethod
    def get_workbook_info(file_path: Path | str) -> dict[str, Any]:
        """
        Return metadata for a workbook without loading all data.

        Returns dict with keys: file_name, format, sheets (list of
        {name, row_count, col_count}), named_ranges.
        """
        wb = ExcelService.open_workbook(file_path, data_only=True)
        sheets_info: list[dict[str, Any]] = []
        for ws in wb.worksheets:
            sheets_info.append({
                "name": ws.title,
                "row_count": ws.max_row or 0,
                "col_count": ws.max_column or 0,
            })
        path = Path(file_path)
        info = {
            "file_name": path.name,
            "format": path.suffix.lstrip("."),
            "sheets": sheets_info,
            "named_ranges": list(wb.defined_names.definedName) if wb.defined_names else [],
        }
        wb.close()
        return info

    # ------------------------------------------------------------------
    # Sheet operations
    # ------------------------------------------------------------------

    @staticmethod
    def add_sheet(
        wb: Workbook,
        name: str,
        position: int | None = None,
    ) -> Worksheet:
        """Add a new sheet to the workbook at the given position."""
        if name in wb.sheetnames:
            raise WorkbookError(
                f"Sheet '{name}' already exists.",
                details={"sheet": name},
            )
        ws = wb.create_sheet(title=name, index=position)
        return ws

    @staticmethod
    def rename_sheet(wb: Workbook, old_name: str, new_name: str) -> None:
        """Rename a sheet."""
        if old_name not in wb.sheetnames:
            raise WorkbookError(
                f"Sheet '{old_name}' not found.",
                details={"sheet": old_name},
            )
        if new_name in wb.sheetnames:
            raise WorkbookError(
                f"Sheet '{new_name}' already exists.",
                details={"sheet": new_name},
            )
        wb[old_name].title = new_name

    @staticmethod
    def delete_sheet(wb: Workbook, name: str) -> None:
        """Delete a sheet from the workbook."""
        if name not in wb.sheetnames:
            raise WorkbookError(
                f"Sheet '{name}' not found.",
                details={"sheet": name},
            )
        if len(wb.sheetnames) <= 1:
            raise WorkbookError(
                "Cannot delete the last remaining sheet.",
                details={"sheet": name},
            )
        del wb[name]

    @staticmethod
    def copy_sheet(wb: Workbook, source_name: str, dest_name: str) -> Worksheet:
        """Duplicate a sheet within the same workbook."""
        if source_name not in wb.sheetnames:
            raise WorkbookError(
                f"Source sheet '{source_name}' not found.",
                details={"sheet": source_name},
            )
        if dest_name in wb.sheetnames:
            raise WorkbookError(
                f"Destination sheet '{dest_name}' already exists.",
                details={"sheet": dest_name},
            )
        source_ws = wb[source_name]
        new_ws = wb.copy_worksheet(source_ws)
        new_ws.title = dest_name
        return new_ws

    @staticmethod
    def list_sheets(file_path: Path | str) -> list[dict[str, Any]]:
        """Return a list of sheets with their row and column counts."""
        wb = ExcelService.open_workbook(file_path, data_only=True)
        sheets: list[dict[str, Any]] = []
        for ws in wb.worksheets:
            sheets.append({
                "name": ws.title,
                "row_count": ws.max_row or 0,
                "col_count": ws.max_column or 0,
            })
        wb.close()
        return sheets

    # ------------------------------------------------------------------
    # Cell / Range — Read
    # ------------------------------------------------------------------

    @staticmethod
    def _detect_cell_type(cell: Cell) -> CellDataType:
        """Detect the logical data type of a cell."""
        if cell.value is None:
            return CellDataType.EMPTY
        if cell.data_type == "f":
            return CellDataType.FORMULA
        if cell.data_type == "e":
            return CellDataType.ERROR
        if isinstance(cell.value, bool):
            return CellDataType.BOOLEAN
        if isinstance(cell.value, (int, float)):
            return CellDataType.NUMBER
        if isinstance(cell.value, (datetime, date, time)):
            return CellDataType.DATE
        return CellDataType.STRING

    @staticmethod
    def _serialise_value(value: Any) -> Any:
        """Convert cell value to a JSON-serialisable form."""
        if value is None:
            return None
        if isinstance(value, (datetime, date)):
            return value.isoformat()
        if isinstance(value, time):
            return value.isoformat()
        return value

    @staticmethod
    def read_cell(
        wb: Workbook,
        sheet: str,
        row: int,
        col: int,
    ) -> dict[str, Any]:
        """
        Read a single cell and return its value, data type, and number format.
        """
        ws = ExcelService._get_sheet(wb, sheet)
        cell = ws.cell(row=row, column=col)
        return {
            "value": ExcelService._serialise_value(cell.value),
            "data_type": ExcelService._detect_cell_type(cell),
            "format": cell.number_format,
        }

    @staticmethod
    def read_range(
        wb: Workbook,
        sheet: str,
        start_row: int,
        start_col: int,
        end_row: int,
        end_col: int,
    ) -> list[list[Any]]:
        """Read a rectangular range and return as a list of lists."""
        ws = ExcelService._get_sheet(wb, sheet)
        data: list[list[Any]] = []
        for row_cells in ws.iter_rows(
            min_row=start_row, max_row=end_row,
            min_col=start_col, max_col=end_col,
        ):
            data.append([ExcelService._serialise_value(c.value) for c in row_cells])
        return data

    @staticmethod
    def get_preview(
        file_path: Path | str,
        sheet: str | None = None,
        max_rows: int = MAX_PREVIEW_ROWS,
        page: int = 1,
        page_size: int | None = None,
    ) -> dict[str, Any]:
        """
        Return a paginated preview of sheet data suitable for the UI.

        Returns dict with: sheet_name, headers, rows, total_rows, total_cols,
        page, page_size.
        """
        wb = ExcelService.open_workbook(file_path, data_only=True)
        ws: Worksheet
        if sheet:
            ws = ExcelService._get_sheet(wb, sheet)
        else:
            active = wb.active
            if active is None:
                raise WorkbookError("Workbook has no active sheet.")
            ws = active

        total_rows = ws.max_row or 0
        total_cols = ws.max_column or 0

        effective_page_size = page_size or max_rows
        start_row = HEADER_ROW_INDEX + 1 + (page - 1) * effective_page_size
        end_row = min(start_row + effective_page_size - 1, total_rows)

        # Read headers from first row
        headers: list[Any] = []
        if total_rows > 0 and total_cols > 0:
            for cell in ws[HEADER_ROW_INDEX]:
                headers.append(ExcelService._serialise_value(cell.value))

        # Read data rows
        rows: list[list[Any]] = []
        if start_row <= total_rows:
            for row_cells in ws.iter_rows(
                min_row=start_row, max_row=end_row,
                min_col=1, max_col=total_cols,
            ):
                rows.append([ExcelService._serialise_value(c.value) for c in row_cells])

        wb.close()
        return {
            "sheet_name": ws.title,
            "headers": headers,
            "rows": rows,
            "total_rows": total_rows,
            "total_cols": total_cols,
            "page": page,
            "page_size": effective_page_size,
        }

    # ------------------------------------------------------------------
    # Cell / Range — Write
    # ------------------------------------------------------------------

    @staticmethod
    def write_cell(
        wb: Workbook,
        sheet: str,
        row: int,
        col: int,
        value: Any,
        number_format: str | None = None,
    ) -> None:
        """Write a single cell value with optional number format."""
        ws = ExcelService._get_sheet(wb, sheet)
        cell = ws.cell(row=row, column=col, value=value)
        if number_format:
            cell.number_format = number_format

    @staticmethod
    def write_range(
        wb: Workbook,
        sheet: str,
        start_row: int,
        start_col: int,
        data_2d: list[list[Any]],
    ) -> None:
        """Bulk-write a 2D array starting at the given position."""
        ws = ExcelService._get_sheet(wb, sheet)
        for r_offset, row_data in enumerate(data_2d):
            for c_offset, value in enumerate(row_data):
                ws.cell(
                    row=start_row + r_offset,
                    column=start_col + c_offset,
                    value=value,
                )

    # ------------------------------------------------------------------
    # Data Operations (deterministic)
    # ------------------------------------------------------------------

    @staticmethod
    def sort_range(
        wb: Workbook,
        sheet: str,
        start_row: int,
        end_row: int,
        start_col: int,
        end_col: int,
        sort_col: int,
        order: SortOrder = SortOrder.ASC,
    ) -> None:
        """Sort rows in a range by the specified column."""
        ws = ExcelService._get_sheet(wb, sheet)

        # Read all rows in the range
        rows_data: list[list[Any]] = []
        rows_formats: list[list[str | None]] = []
        for r in range(start_row, end_row + 1):
            row_vals: list[Any] = []
            row_fmts: list[str | None] = []
            for c in range(start_col, end_col + 1):
                cell = ws.cell(row=r, column=c)
                row_vals.append(cell.value)
                row_fmts.append(cell.number_format)
            rows_data.append(row_vals)
            rows_formats.append(row_fmts)

        # Sort by the target column (index within range)
        sort_idx = sort_col - start_col
        reverse = order == SortOrder.DESC

        def sort_key(row: list[Any]) -> Any:
            val = row[sort_idx]
            if val is None:
                return (1, "")  # Nulls last
            return (0, val)

        sorted_indices = sorted(
            range(len(rows_data)),
            key=lambda i: sort_key(rows_data[i]),
            reverse=reverse,
        )

        # Write sorted data back
        for new_idx, old_idx in enumerate(sorted_indices):
            r = start_row + new_idx
            for c_offset, value in enumerate(rows_data[old_idx]):
                cell = ws.cell(row=r, column=start_col + c_offset, value=value)
                fmt = rows_formats[old_idx][c_offset]
                if fmt:
                    cell.number_format = fmt

    @staticmethod
    def filter_rows(
        wb: Workbook,
        sheet: str,
        col: int,
        operator: FilterOperator,
        value: Any,
        header_row: int = HEADER_ROW_INDEX,
    ) -> list[list[Any]]:
        """
        Filter rows matching criteria. Returns matching rows as list of lists.
        Does NOT modify the workbook — returns data only.
        """
        ws = ExcelService._get_sheet(wb, sheet)
        total_rows = ws.max_row or 0
        total_cols = ws.max_column or 0
        if total_rows <= header_row:
            return []

        result: list[list[Any]] = []
        for r in range(header_row + 1, total_rows + 1):
            cell_value = ws.cell(row=r, column=col).value
            if ExcelService._matches_filter(cell_value, operator, value):
                row_data = [
                    ExcelService._serialise_value(ws.cell(row=r, column=c).value)
                    for c in range(1, total_cols + 1)
                ]
                result.append(row_data)
        return result

    @staticmethod
    def _matches_filter(cell_value: Any, operator: FilterOperator, value: Any) -> bool:
        """Check if a cell value matches the filter condition."""
        if operator == FilterOperator.IS_EMPTY:
            return cell_value is None or (isinstance(cell_value, str) and cell_value.strip() == "")
        if operator == FilterOperator.IS_NOT_EMPTY:
            return cell_value is not None and not (isinstance(cell_value, str) and cell_value.strip() == "")
        if operator == FilterOperator.EQUALS:
            return cell_value == value
        if operator == FilterOperator.NOT_EQUALS:
            return cell_value != value
        if operator == FilterOperator.CONTAINS:
            return isinstance(cell_value, str) and str(value) in cell_value
        if operator == FilterOperator.NOT_CONTAINS:
            return not isinstance(cell_value, str) or str(value) not in cell_value
        if operator == FilterOperator.STARTS_WITH:
            return isinstance(cell_value, str) and cell_value.startswith(str(value))
        if operator == FilterOperator.ENDS_WITH:
            return isinstance(cell_value, str) and cell_value.endswith(str(value))
        if operator in (FilterOperator.GREATER_THAN, FilterOperator.LESS_THAN,
                        FilterOperator.GREATER_EQUAL, FilterOperator.LESS_EQUAL):
            if cell_value is None or value is None:
                return False
            try:
                cv = float(cell_value) if not isinstance(cell_value, (int, float)) else cell_value
                fv = float(value) if not isinstance(value, (int, float)) else value
            except (ValueError, TypeError):
                return False
            if operator == FilterOperator.GREATER_THAN:
                return cv > fv
            if operator == FilterOperator.LESS_THAN:
                return cv < fv
            if operator == FilterOperator.GREATER_EQUAL:
                return cv >= fv
            return cv <= fv
        if operator == FilterOperator.BETWEEN:
            if not isinstance(value, (list, tuple)) or len(value) != 2:
                return False
            try:
                cv = float(cell_value) if not isinstance(cell_value, (int, float)) else cell_value
                return float(value[0]) <= cv <= float(value[1])
            except (ValueError, TypeError):
                return False
        if operator == FilterOperator.IN_LIST:
            if not isinstance(value, (list, tuple)):
                return False
            return cell_value in value
        return False

    @staticmethod
    def deduplicate(
        wb: Workbook,
        sheet: str,
        columns: list[int] | None = None,
        keep: DuplicateKeep = DuplicateKeep.FIRST,
        header_row: int = HEADER_ROW_INDEX,
    ) -> int:
        """
        Remove duplicate rows in-place based on specified columns.

        Returns the number of rows removed.
        """
        ws = ExcelService._get_sheet(wb, sheet)
        total_rows = ws.max_row or 0
        total_cols = ws.max_column or 0
        if total_rows <= header_row:
            return 0

        # Read all data rows
        all_rows: list[tuple[int, list[Any]]] = []
        for r in range(header_row + 1, total_rows + 1):
            row_data = [ws.cell(row=r, column=c).value for c in range(1, total_cols + 1)]
            all_rows.append((r, row_data))

        # Determine key columns (0-indexed into row_data)
        key_cols = [c - 1 for c in columns] if columns else list(range(total_cols))

        # Find unique rows
        seen: set[tuple[Any, ...]] = set()
        keep_indices: list[int] = []

        if keep == DuplicateKeep.FIRST:
            for idx, (_, row_data) in enumerate(all_rows):
                key = tuple(row_data[c] for c in key_cols)
                if key not in seen:
                    seen.add(key)
                    keep_indices.append(idx)
        else:
            # Keep last: iterate in reverse
            for idx in range(len(all_rows) - 1, -1, -1):
                _, row_data = all_rows[idx]
                key = tuple(row_data[c] for c in key_cols)
                if key not in seen:
                    seen.add(key)
                    keep_indices.append(idx)
            keep_indices.reverse()

        removed = len(all_rows) - len(keep_indices)
        if removed == 0:
            return 0

        # Read header
        headers = [ws.cell(row=header_row, column=c).value for c in range(1, total_cols + 1)]

        # Clear sheet data (preserve header formatting)
        for r in range(header_row + 1, total_rows + 1):
            for c in range(1, total_cols + 1):
                ws.cell(row=r, column=c, value=None)

        # Write back unique rows
        for new_idx, keep_idx in enumerate(keep_indices):
            _, row_data = all_rows[keep_idx]
            r = header_row + 1 + new_idx
            for c, value in enumerate(row_data, start=1):
                ws.cell(row=r, column=c, value=value)

        # Ensure headers are preserved (they shouldn't have changed, but be safe)
        for c, hdr in enumerate(headers, start=1):
            ws.cell(row=header_row, column=c, value=hdr)

        return removed

    @staticmethod
    def find_replace(
        wb: Workbook,
        sheet: str,
        find_val: str,
        replace_val: str,
        start_row: int | None = None,
        start_col: int | None = None,
        end_row: int | None = None,
        end_col: int | None = None,
        match_case: bool = False,
    ) -> int:
        """
        Find and replace text values in a range. Returns count of replacements.
        """
        ws = ExcelService._get_sheet(wb, sheet)
        sr = start_row or 1
        sc = start_col or 1
        er = end_row or (ws.max_row or 1)
        ec = end_col or (ws.max_column or 1)

        count = 0
        for r in range(sr, er + 1):
            for c in range(sc, ec + 1):
                cell = ws.cell(row=r, column=c)
                if isinstance(cell.value, str):
                    if match_case:
                        if find_val in cell.value:
                            cell.value = cell.value.replace(find_val, replace_val)
                            count += 1
                    else:
                        lower_find = find_val.lower()
                        if lower_find in cell.value.lower():
                            # Case-insensitive replace
                            import re as _re
                            cell.value = _re.sub(
                                _re.escape(find_val), replace_val, cell.value, flags=_re.IGNORECASE
                            )
                            count += 1
        return count

    @staticmethod
    def insert_rows(wb: Workbook, sheet: str, position: int, count: int = 1) -> None:
        """Insert blank rows at the given position."""
        ws = ExcelService._get_sheet(wb, sheet)
        ws.insert_rows(position, count)

    @staticmethod
    def delete_rows(wb: Workbook, sheet: str, start: int, end: int) -> None:
        """Delete rows from start to end (inclusive)."""
        ws = ExcelService._get_sheet(wb, sheet)
        ws.delete_rows(start, end - start + 1)

    @staticmethod
    def insert_columns(wb: Workbook, sheet: str, position: int, count: int = 1) -> None:
        """Insert blank columns at the given position."""
        ws = ExcelService._get_sheet(wb, sheet)
        ws.insert_cols(position, count)

    @staticmethod
    def delete_columns(wb: Workbook, sheet: str, start: int, end: int) -> None:
        """Delete columns from start to end (inclusive)."""
        ws = ExcelService._get_sheet(wb, sheet)
        ws.delete_cols(start, end - start + 1)

    # ------------------------------------------------------------------
    # Formatting
    # ------------------------------------------------------------------

    @staticmethod
    def set_cell_format(
        wb: Workbook,
        sheet: str,
        start_row: int,
        start_col: int,
        end_row: int,
        end_col: int,
        format_dict: dict[str, Any],
    ) -> None:
        """
        Apply formatting to a range of cells.

        format_dict can contain:
            - number_format: str (e.g. '#,##0.00', '0%')
            - font_bold: bool
            - font_size: int
            - font_color: str (hex without #)
            - fill_color: str (hex without #)
            - alignment: str ('left', 'center', 'right')
            - border: bool (apply thin border all sides)
        """
        ws = ExcelService._get_sheet(wb, sheet)
        for r in range(start_row, end_row + 1):
            for c in range(start_col, end_col + 1):
                cell = ws.cell(row=r, column=c)
                ExcelService._apply_format(cell, format_dict)

    @staticmethod
    def _apply_format(cell: Cell, fmt: dict[str, Any]) -> None:
        """Apply a format dictionary to a single cell."""
        if "number_format" in fmt:
            cell.number_format = fmt["number_format"]

        if any(k.startswith("font_") for k in fmt):
            existing_font = cell.font
            cell.font = Font(
                bold=fmt.get("font_bold", existing_font.bold),
                size=fmt.get("font_size", existing_font.size),
                color=fmt.get("font_color", existing_font.color),
                name=existing_font.name,
                italic=existing_font.italic,
            )

        if "fill_color" in fmt:
            cell.fill = PatternFill(
                start_color=fmt["fill_color"],
                end_color=fmt["fill_color"],
                fill_type="solid",
            )

        if "alignment" in fmt:
            cell.alignment = Alignment(horizontal=fmt["alignment"])

        if fmt.get("border"):
            thin_side = Side(style="thin")
            cell.border = Border(
                top=thin_side, bottom=thin_side,
                left=thin_side, right=thin_side,
            )

    @staticmethod
    def auto_fit_columns(
        wb: Workbook,
        sheet: str,
        min_width: int = 8,
        max_width: int = 60,
    ) -> None:
        """Auto-size column widths based on content length."""
        ws = ExcelService._get_sheet(wb, sheet)
        for col_cells in ws.columns:
            max_length = 0
            col_letter = get_column_letter(col_cells[0].column)
            for cell in col_cells:
                if cell.value is not None:
                    max_length = max(max_length, len(str(cell.value)))
            adjusted = max(min_width, min(max_length + 2, max_width))
            ws.column_dimensions[col_letter].width = adjusted

    @staticmethod
    def apply_header_style(
        wb: Workbook,
        sheet: str,
        style_name: HeaderStyle = HeaderStyle.DEFAULT,
        header_row: int = HEADER_ROW_INDEX,
    ) -> None:
        """Apply a predefined style preset to the header row."""
        ws = ExcelService._get_sheet(wb, sheet)
        style = _HEADER_STYLES.get(style_name)
        if not style:
            raise WorkbookError(
                f"Unknown header style: {style_name}",
                details={"style": style_name},
            )

        total_cols = ws.max_column or 0
        for c in range(1, total_cols + 1):
            cell = ws.cell(row=header_row, column=c)
            if "font" in style:
                cell.font = copy(style["font"])
            if "fill" in style:
                cell.fill = copy(style["fill"])
            if "alignment" in style:
                cell.alignment = copy(style["alignment"])
            if "border" in style:
                cell.border = copy(style["border"])

    @staticmethod
    def set_column_width(
        wb: Workbook,
        sheet: str,
        col: int,
        width: float,
    ) -> None:
        """Set an explicit column width."""
        ws = ExcelService._get_sheet(wb, sheet)
        col_letter = get_column_letter(col)
        ws.column_dimensions[col_letter].width = width

    @staticmethod
    def merge_cells(
        wb: Workbook,
        sheet: str,
        start_row: int,
        start_col: int,
        end_row: int,
        end_col: int,
    ) -> None:
        """Merge a range of cells."""
        ws = ExcelService._get_sheet(wb, sheet)
        ws.merge_cells(
            start_row=start_row, start_column=start_col,
            end_row=end_row, end_column=end_col,
        )

    @staticmethod
    def unmerge_cells(
        wb: Workbook,
        sheet: str,
        start_row: int,
        start_col: int,
        end_row: int,
        end_col: int,
    ) -> None:
        """Unmerge a range of cells."""
        ws = ExcelService._get_sheet(wb, sheet)
        ws.unmerge_cells(
            start_row=start_row, start_column=start_col,
            end_row=end_row, end_column=end_col,
        )

    # ------------------------------------------------------------------
    # Formulas
    # ------------------------------------------------------------------

    @staticmethod
    def set_formula(
        wb: Workbook,
        sheet: str,
        row: int,
        col: int,
        formula: str,
    ) -> None:
        """Write a formula string to a cell (must start with =)."""
        ws = ExcelService._get_sheet(wb, sheet)
        if not formula.startswith("="):
            formula = f"={formula}"
        ws.cell(row=row, column=col, value=formula)

    @staticmethod
    def fill_formula_down(
        wb: Workbook,
        sheet: str,
        source_row: int,
        col: int,
        num_rows: int,
    ) -> None:
        """
        Copy formula from source_row down for num_rows.
        Adjusts row references automatically using openpyxl's Translator.
        """
        ws = ExcelService._get_sheet(wb, sheet)
        source_cell = ws.cell(row=source_row, column=col)
        if source_cell.data_type != "f" and not (
            isinstance(source_cell.value, str) and source_cell.value.startswith("=")
        ):
            raise WorkbookError(
                f"Cell {get_column_letter(col)}{source_row} does not contain a formula.",
                details={"row": source_row, "col": col},
            )

        from openpyxl.formula.translate import Translator

        formula = str(source_cell.value)
        source_coord = f"{get_column_letter(col)}{source_row}"
        for offset in range(1, num_rows + 1):
            target_row = source_row + offset
            target_coord = f"{get_column_letter(col)}{target_row}"
            translated = Translator(formula, origin=source_coord).translate_formula(target_coord)
            ws.cell(row=target_row, column=col, value=translated)

    # ------------------------------------------------------------------
    # Validation
    # ------------------------------------------------------------------

    @staticmethod
    def validate_workbook(file_path: Path | str) -> dict[str, Any]:
        """
        Validate a workbook file by reopening it and returning basic info.

        Returns dict with: valid (bool), sheets, total_rows, total_cols.
        Raises WorkbookCorruptError if validation fails.
        """
        wb = ExcelService.open_workbook(file_path, data_only=True)
        total_rows = 0
        total_cols = 0
        sheets: list[str] = []
        for ws in wb.worksheets:
            sheets.append(ws.title)
            total_rows += ws.max_row or 0
            total_cols = max(total_cols, ws.max_column or 0)
        wb.close()
        return {
            "valid": True,
            "sheets": sheets,
            "total_rows": total_rows,
            "total_cols": total_cols,
        }

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _get_sheet(wb: Workbook, sheet: str) -> Worksheet:
        """Get a worksheet by name, raising WorkbookError if not found."""
        if sheet not in wb.sheetnames:
            raise WorkbookError(
                f"Sheet '{sheet}' not found in workbook.",
                details={"sheet": sheet, "available": wb.sheetnames},
            )
        return wb[sheet]
