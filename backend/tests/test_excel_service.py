"""
AI Excel Studio — Excel Service Unit Tests.

Tests all deterministic Excel operations: workbook lifecycle, sheet management,
cell read/write, data operations, formatting, formulas, and validation.
"""

from pathlib import Path

import pytest

from app.application.services.excel_service import ExcelService
from app.core.exceptions import WorkbookCorruptError, WorkbookError
from app.domain.excel_enums import (
    DuplicateKeep,
    FilterOperator,
    HeaderStyle,
    SortOrder,
)


@pytest.fixture
def tmp_workbook(tmp_path: Path) -> Path:
    """Create a temporary workbook with sample data for testing."""
    file_path = tmp_path / "test.xlsx"
    ExcelService.create_workbook(file_path, sheet_names=["Data", "Summary"])

    wb = ExcelService.open_workbook(file_path)
    # Write header + sample data to "Data" sheet
    ExcelService.write_range(wb, "Data", 1, 1, [
        ["Name", "Age", "City", "Score"],
        ["Alice", 30, "New York", 90],
        ["Bob", 25, "London", 85],
        ["Charlie", 35, "Paris", 92],
        ["Diana", 28, "London", 88],
        ["Eve", 30, "New York", 95],
    ])
    ExcelService.save_workbook(wb, file_path)
    return file_path


class TestWorkbookLifecycle:
    """Tests for workbook creation, opening, saving, and info."""

    def test_create_workbook_default_sheet(self, tmp_path: Path) -> None:
        path = tmp_path / "new.xlsx"
        result = ExcelService.create_workbook(path)
        assert result.exists()
        wb = ExcelService.open_workbook(result)
        assert len(wb.sheetnames) == 1
        assert wb.sheetnames[0] == "Sheet"
        wb.close()

    def test_create_workbook_custom_sheets(self, tmp_path: Path) -> None:
        path = tmp_path / "multi.xlsx"
        ExcelService.create_workbook(path, sheet_names=["Sales", "Expenses", "Summary"])
        wb = ExcelService.open_workbook(path)
        assert wb.sheetnames == ["Sales", "Expenses", "Summary"]
        wb.close()

    def test_open_nonexistent_workbook(self, tmp_path: Path) -> None:
        with pytest.raises(WorkbookError, match="does not exist"):
            ExcelService.open_workbook(tmp_path / "missing.xlsx")

    def test_open_corrupt_workbook(self, tmp_path: Path) -> None:
        corrupt_file = tmp_path / "corrupt.xlsx"
        corrupt_file.write_text("this is not a valid xlsx file")
        with pytest.raises(WorkbookCorruptError):
            ExcelService.open_workbook(corrupt_file)

    def test_save_workbook_integrity(self, tmp_path: Path) -> None:
        path = tmp_path / "integrity.xlsx"
        ExcelService.create_workbook(path, ["Sheet1"])
        wb = ExcelService.open_workbook(path)
        ExcelService.write_cell(wb, "Sheet1", 1, 1, "Test")
        saved_path = ExcelService.save_workbook(wb, path)
        assert saved_path.exists()
        # Verify can be reopened
        wb2 = ExcelService.open_workbook(saved_path)
        assert wb2["Sheet1"].cell(1, 1).value == "Test"
        wb2.close()

    def test_get_workbook_info(self, tmp_workbook: Path) -> None:
        info = ExcelService.get_workbook_info(tmp_workbook)
        assert info["file_name"] == "test.xlsx"
        assert info["format"] == "xlsx"
        assert len(info["sheets"]) == 2
        data_sheet = info["sheets"][0]
        assert data_sheet["name"] == "Data"
        assert data_sheet["row_count"] == 6  # header + 5 data rows
        assert data_sheet["col_count"] == 4

    def test_validate_workbook(self, tmp_workbook: Path) -> None:
        result = ExcelService.validate_workbook(tmp_workbook)
        assert result["valid"] is True
        assert "Data" in result["sheets"]
        assert "Summary" in result["sheets"]


class TestSheetOperations:
    """Tests for add, rename, delete, copy, list sheets."""

    def test_add_sheet(self, tmp_workbook: Path) -> None:
        wb = ExcelService.open_workbook(tmp_workbook)
        ExcelService.add_sheet(wb, "NewSheet")
        assert "NewSheet" in wb.sheetnames
        wb.close()

    def test_add_sheet_duplicate_name_fails(self, tmp_workbook: Path) -> None:
        wb = ExcelService.open_workbook(tmp_workbook)
        with pytest.raises(WorkbookError, match="already exists"):
            ExcelService.add_sheet(wb, "Data")
        wb.close()

    def test_add_sheet_at_position(self, tmp_workbook: Path) -> None:
        wb = ExcelService.open_workbook(tmp_workbook)
        ExcelService.add_sheet(wb, "First", position=0)
        assert wb.sheetnames[0] == "First"
        wb.close()

    def test_rename_sheet(self, tmp_workbook: Path) -> None:
        wb = ExcelService.open_workbook(tmp_workbook)
        ExcelService.rename_sheet(wb, "Data", "Records")
        assert "Records" in wb.sheetnames
        assert "Data" not in wb.sheetnames
        wb.close()

    def test_rename_nonexistent_sheet_fails(self, tmp_workbook: Path) -> None:
        wb = ExcelService.open_workbook(tmp_workbook)
        with pytest.raises(WorkbookError, match="not found"):
            ExcelService.rename_sheet(wb, "NoSheet", "Other")
        wb.close()

    def test_delete_sheet(self, tmp_workbook: Path) -> None:
        wb = ExcelService.open_workbook(tmp_workbook)
        ExcelService.delete_sheet(wb, "Summary")
        assert "Summary" not in wb.sheetnames
        wb.close()

    def test_delete_last_sheet_fails(self, tmp_path: Path) -> None:
        path = tmp_path / "single.xlsx"
        ExcelService.create_workbook(path, ["OnlySheet"])
        wb = ExcelService.open_workbook(path)
        with pytest.raises(WorkbookError, match="last remaining"):
            ExcelService.delete_sheet(wb, "OnlySheet")
        wb.close()

    def test_copy_sheet(self, tmp_workbook: Path) -> None:
        wb = ExcelService.open_workbook(tmp_workbook)
        ExcelService.copy_sheet(wb, "Data", "DataBackup")
        assert "DataBackup" in wb.sheetnames
        # Verify data was copied
        cell = wb["DataBackup"].cell(1, 1)
        assert cell.value == "Name"
        wb.close()

    def test_list_sheets(self, tmp_workbook: Path) -> None:
        sheets = ExcelService.list_sheets(tmp_workbook)
        assert len(sheets) == 2
        assert sheets[0]["name"] == "Data"
        assert sheets[1]["name"] == "Summary"


class TestCellReadWrite:
    """Tests for reading and writing cells and ranges."""

    def test_read_cell(self, tmp_workbook: Path) -> None:
        wb = ExcelService.open_workbook(tmp_workbook)
        result = ExcelService.read_cell(wb, "Data", 1, 1)
        assert result["value"] == "Name"
        assert result["data_type"] == "string"
        wb.close()

    def test_read_cell_number(self, tmp_workbook: Path) -> None:
        wb = ExcelService.open_workbook(tmp_workbook)
        result = ExcelService.read_cell(wb, "Data", 2, 2)
        assert result["value"] == 30
        assert result["data_type"] == "number"
        wb.close()

    def test_read_range(self, tmp_workbook: Path) -> None:
        wb = ExcelService.open_workbook(tmp_workbook)
        data = ExcelService.read_range(wb, "Data", 1, 1, 2, 4)
        assert len(data) == 2
        assert data[0] == ["Name", "Age", "City", "Score"]
        assert data[1] == ["Alice", 30, "New York", 90]
        wb.close()

    def test_write_cell(self, tmp_workbook: Path) -> None:
        wb = ExcelService.open_workbook(tmp_workbook)
        ExcelService.write_cell(wb, "Summary", 1, 1, "Total")
        assert wb["Summary"].cell(1, 1).value == "Total"
        wb.close()

    def test_write_cell_with_format(self, tmp_workbook: Path) -> None:
        wb = ExcelService.open_workbook(tmp_workbook)
        ExcelService.write_cell(wb, "Summary", 1, 1, 0.156, number_format="0.00%")
        cell = wb["Summary"].cell(1, 1)
        assert cell.value == 0.156
        assert cell.number_format == "0.00%"
        wb.close()

    def test_write_range(self, tmp_workbook: Path) -> None:
        wb = ExcelService.open_workbook(tmp_workbook)
        ExcelService.write_range(wb, "Summary", 1, 1, [
            ["Category", "Total"],
            ["Sales", 100],
            ["Returns", 20],
        ])
        assert wb["Summary"].cell(1, 1).value == "Category"
        assert wb["Summary"].cell(3, 2).value == 20
        wb.close()

    def test_get_preview(self, tmp_workbook: Path) -> None:
        preview = ExcelService.get_preview(tmp_workbook, "Data")
        assert preview["sheet_name"] == "Data"
        assert preview["headers"] == ["Name", "Age", "City", "Score"]
        assert len(preview["rows"]) == 5  # 5 data rows (header excluded)
        assert preview["total_rows"] == 6  # including header
        assert preview["total_cols"] == 4

    def test_get_preview_pagination(self, tmp_workbook: Path) -> None:
        preview = ExcelService.get_preview(tmp_workbook, "Data", page=1, page_size=2)
        assert len(preview["rows"]) == 2
        assert preview["page"] == 1
        assert preview["page_size"] == 2
        assert preview["rows"][0][0] == "Alice"
        assert preview["rows"][1][0] == "Bob"

    def test_read_nonexistent_sheet_fails(self, tmp_workbook: Path) -> None:
        wb = ExcelService.open_workbook(tmp_workbook)
        with pytest.raises(WorkbookError, match="not found"):
            ExcelService.read_cell(wb, "NoSheet", 1, 1)
        wb.close()


class TestDataOperations:
    """Tests for sort, filter, deduplicate, find/replace."""

    def test_sort_ascending(self, tmp_workbook: Path) -> None:
        wb = ExcelService.open_workbook(tmp_workbook)
        # Sort by Age (col 2), rows 2-6
        ExcelService.sort_range(wb, "Data", 2, 6, 1, 4, sort_col=2, order=SortOrder.ASC)
        ages = [wb["Data"].cell(r, 2).value for r in range(2, 7)]
        assert ages == [25, 28, 30, 30, 35]
        wb.close()

    def test_sort_descending(self, tmp_workbook: Path) -> None:
        wb = ExcelService.open_workbook(tmp_workbook)
        ExcelService.sort_range(wb, "Data", 2, 6, 1, 4, sort_col=4, order=SortOrder.DESC)
        scores = [wb["Data"].cell(r, 4).value for r in range(2, 7)]
        assert scores == [95, 92, 90, 88, 85]
        wb.close()

    def test_filter_equals(self, tmp_workbook: Path) -> None:
        wb = ExcelService.open_workbook(tmp_workbook)
        rows = ExcelService.filter_rows(wb, "Data", col=3, operator=FilterOperator.EQUALS, value="London")
        assert len(rows) == 2
        # Bob and Diana are from London
        names = [r[0] for r in rows]
        assert "Bob" in names
        assert "Diana" in names
        wb.close()

    def test_filter_greater_than(self, tmp_workbook: Path) -> None:
        wb = ExcelService.open_workbook(tmp_workbook)
        rows = ExcelService.filter_rows(wb, "Data", col=4, operator=FilterOperator.GREATER_THAN, value=90)
        assert len(rows) == 2  # Charlie (92) and Eve (95)
        wb.close()

    def test_filter_contains(self, tmp_workbook: Path) -> None:
        wb = ExcelService.open_workbook(tmp_workbook)
        rows = ExcelService.filter_rows(wb, "Data", col=3, operator=FilterOperator.CONTAINS, value="York")
        assert len(rows) == 2  # Alice and Eve
        wb.close()

    def test_filter_is_empty(self, tmp_workbook: Path) -> None:
        wb = ExcelService.open_workbook(tmp_workbook)
        # Summary sheet has no data so filtering Data should have no empty values
        rows = ExcelService.filter_rows(wb, "Data", col=1, operator=FilterOperator.IS_EMPTY, value=None)
        assert len(rows) == 0
        wb.close()

    def test_deduplicate_by_city(self, tmp_workbook: Path) -> None:
        wb = ExcelService.open_workbook(tmp_workbook)
        # Duplicate cities: London (2), New York (2)
        removed = ExcelService.deduplicate(wb, "Data", columns=[3], keep=DuplicateKeep.FIRST)
        assert removed == 2
        # Verify 3 unique cities remain
        cities = [wb["Data"].cell(r, 3).value for r in range(2, 5)]
        assert len(set(cities)) == 3
        wb.close()

    def test_deduplicate_all_columns(self, tmp_workbook: Path) -> None:
        wb = ExcelService.open_workbook(tmp_workbook)
        # No full-row duplicates in our data
        removed = ExcelService.deduplicate(wb, "Data")
        assert removed == 0
        wb.close()

    def test_find_replace(self, tmp_workbook: Path) -> None:
        wb = ExcelService.open_workbook(tmp_workbook)
        count = ExcelService.find_replace(wb, "Data", "London", "Berlin")
        assert count == 2
        cities = [wb["Data"].cell(r, 3).value for r in range(2, 7)]
        assert "Berlin" in cities
        assert "London" not in cities
        wb.close()

    def test_find_replace_case_insensitive(self, tmp_workbook: Path) -> None:
        wb = ExcelService.open_workbook(tmp_workbook)
        count = ExcelService.find_replace(wb, "Data", "new york", "NYC", match_case=False)
        assert count == 2
        wb.close()

    def test_insert_rows(self, tmp_workbook: Path) -> None:
        wb = ExcelService.open_workbook(tmp_workbook)
        ExcelService.insert_rows(wb, "Data", position=3, count=2)
        # Row 3 should now be empty (shifted down)
        assert wb["Data"].cell(3, 1).value is None
        # Original row 3 (Bob) should now be at row 5
        assert wb["Data"].cell(5, 1).value == "Bob"
        wb.close()

    def test_delete_rows(self, tmp_workbook: Path) -> None:
        wb = ExcelService.open_workbook(tmp_workbook)
        # Delete row 3 (Bob)
        ExcelService.delete_rows(wb, "Data", 3, 3)
        # Row 3 should now be Charlie
        assert wb["Data"].cell(3, 1).value == "Charlie"
        wb.close()

    def test_insert_columns(self, tmp_workbook: Path) -> None:
        wb = ExcelService.open_workbook(tmp_workbook)
        ExcelService.insert_columns(wb, "Data", position=2, count=1)
        # Column 2 should now be empty
        assert wb["Data"].cell(1, 2).value is None
        # Original col 2 (Age) should now be col 3
        assert wb["Data"].cell(1, 3).value == "Age"
        wb.close()

    def test_delete_columns(self, tmp_workbook: Path) -> None:
        wb = ExcelService.open_workbook(tmp_workbook)
        # Delete col 2 (Age)
        ExcelService.delete_columns(wb, "Data", 2, 2)
        # Col 2 should now be City
        assert wb["Data"].cell(1, 2).value == "City"
        wb.close()


class TestFormatting:
    """Tests for cell formatting operations."""

    def test_set_cell_format_number(self, tmp_workbook: Path) -> None:
        wb = ExcelService.open_workbook(tmp_workbook)
        ExcelService.set_cell_format(wb, "Data", 2, 4, 6, 4, {"number_format": "#,##0.00"})
        assert wb["Data"].cell(2, 4).number_format == "#,##0.00"
        wb.close()

    def test_set_cell_format_bold(self, tmp_workbook: Path) -> None:
        wb = ExcelService.open_workbook(tmp_workbook)
        ExcelService.set_cell_format(wb, "Data", 1, 1, 1, 4, {"font_bold": True})
        assert wb["Data"].cell(1, 1).font.bold is True
        wb.close()

    def test_set_cell_format_fill(self, tmp_workbook: Path) -> None:
        wb = ExcelService.open_workbook(tmp_workbook)
        ExcelService.set_cell_format(wb, "Data", 1, 1, 1, 4, {"fill_color": "4472C4"})
        assert wb["Data"].cell(1, 1).fill.start_color.rgb == "004472C4"
        wb.close()

    def test_auto_fit_columns(self, tmp_workbook: Path) -> None:
        wb = ExcelService.open_workbook(tmp_workbook)
        ExcelService.auto_fit_columns(wb, "Data")
        # Verify column A width was adjusted (Name → ~6 chars + padding)
        from openpyxl.utils import get_column_letter
        col_a_width = wb["Data"].column_dimensions[get_column_letter(1)].width
        assert col_a_width > 0
        wb.close()

    def test_apply_header_style(self, tmp_workbook: Path) -> None:
        wb = ExcelService.open_workbook(tmp_workbook)
        ExcelService.apply_header_style(wb, "Data", HeaderStyle.BLUE_FILL)
        header_cell = wb["Data"].cell(1, 1)
        assert header_cell.font.bold is True
        assert header_cell.font.color.rgb == "00FFFFFF"
        wb.close()

    def test_set_column_width(self, tmp_workbook: Path) -> None:
        wb = ExcelService.open_workbook(tmp_workbook)
        ExcelService.set_column_width(wb, "Data", col=1, width=25.0)
        from openpyxl.utils import get_column_letter
        assert wb["Data"].column_dimensions[get_column_letter(1)].width == 25.0
        wb.close()

    def test_merge_cells(self, tmp_workbook: Path) -> None:
        wb = ExcelService.open_workbook(tmp_workbook)
        ExcelService.write_cell(wb, "Summary", 1, 1, "Merged Title")
        ExcelService.merge_cells(wb, "Summary", 1, 1, 1, 4)
        merged = wb["Summary"].merged_cells.ranges
        assert len(merged) == 1
        wb.close()

    def test_unmerge_cells(self, tmp_workbook: Path) -> None:
        wb = ExcelService.open_workbook(tmp_workbook)
        ExcelService.merge_cells(wb, "Summary", 1, 1, 1, 4)
        ExcelService.unmerge_cells(wb, "Summary", 1, 1, 1, 4)
        merged = wb["Summary"].merged_cells.ranges
        assert len(merged) == 0
        wb.close()


class TestFormulas:
    """Tests for formula write and fill-down."""

    def test_set_formula(self, tmp_workbook: Path) -> None:
        wb = ExcelService.open_workbook(tmp_workbook)
        ExcelService.set_formula(wb, "Data", 2, 5, "=B2+D2")
        cell = wb["Data"].cell(2, 5)
        assert cell.value == "=B2+D2"
        wb.close()

    def test_set_formula_auto_prepend_equals(self, tmp_workbook: Path) -> None:
        wb = ExcelService.open_workbook(tmp_workbook)
        ExcelService.set_formula(wb, "Data", 2, 5, "SUM(D2:D6)")
        cell = wb["Data"].cell(2, 5)
        assert cell.value.startswith("=")
        wb.close()

    def test_fill_formula_down(self, tmp_workbook: Path) -> None:
        wb = ExcelService.open_workbook(tmp_workbook)
        # Write a formula in E2 and fill down 4 rows
        ExcelService.set_formula(wb, "Data", 2, 5, "=B2+D2")
        ExcelService.fill_formula_down(wb, "Data", source_row=2, col=5, num_rows=4)
        # Check that E3 has =B3+D3
        assert wb["Data"].cell(3, 5).value == "=B3+D3"
        assert wb["Data"].cell(6, 5).value == "=B6+D6"
        wb.close()

    def test_fill_formula_down_non_formula_fails(self, tmp_workbook: Path) -> None:
        wb = ExcelService.open_workbook(tmp_workbook)
        with pytest.raises(WorkbookError, match="does not contain a formula"):
            ExcelService.fill_formula_down(wb, "Data", source_row=2, col=1, num_rows=3)
        wb.close()
