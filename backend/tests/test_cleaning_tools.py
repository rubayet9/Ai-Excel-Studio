"""
AI Excel Studio — Tests for Registered Cleaning Tools.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

from app.application.services.pandas_service import PandasService
from app.tools.cleaning_tools import register_cleaning_tools
from app.tools.excel_tools import register_excel_tools
from app.tools.registry import ToolRegistry


@pytest.fixture(autouse=True)
def setup_tools() -> None:
    registry = ToolRegistry()
    registry.clear()
    register_excel_tools(registry)
    register_cleaning_tools(registry)


def create_sample_workbook(file_path: Path) -> Path:
    df = pd.DataFrame({
        "Name": ["  Alice ", "Bob   ", "  Alice ", "David"],
        "City": ["NEW YORK", "chicago", "NEW YORK", "austin"],
        "Phone": ["(415) 555-1234", "312-555-6789", "(415) 555-1234", "5125559999"],
    })
    return PandasService.write_sheet(df, file_path, sheet_name="Data")


def test_tool_clean_whitespace(tmp_path: Path) -> None:
    wb_path = create_sample_workbook(tmp_path / "test_wb.xlsx")
    registry = ToolRegistry()

    result = registry.execute(
        "clean_whitespace",
        params={
            "file_path": str(wb_path),
            "sheet_name": "Data",
            "columns": ["Name"],
            "mode": "all",
        },
    )
    assert result.success is True

    df = PandasService.read_sheet(wb_path, sheet_name="Data")
    assert df["Name"].tolist() == ["Alice", "Bob", "Alice", "David"]


def test_tool_deduplicate_rows(tmp_path: Path) -> None:
    wb_path = create_sample_workbook(tmp_path / "test_wb.xlsx")
    registry = ToolRegistry()

    result = registry.execute(
        "deduplicate_rows",
        params={
            "file_path": str(wb_path),
            "sheet_name": "Data",
        },
    )
    assert result.success is True
    assert result.result["removed_duplicates"] == 1

    df = PandasService.read_sheet(wb_path, sheet_name="Data")
    assert len(df) == 3


def test_tool_change_column_case(tmp_path: Path) -> None:
    wb_path = create_sample_workbook(tmp_path / "test_wb.xlsx")
    registry = ToolRegistry()

    result = registry.execute(
        "change_column_case",
        params={
            "file_path": str(wb_path),
            "sheet_name": "Data",
            "columns": ["City"],
            "case_type": "title",
        },
    )
    assert result.success is True

    df = PandasService.read_sheet(wb_path, sheet_name="Data")
    assert df["City"].tolist() == ["New York", "Chicago", "New York", "Austin"]


def test_tool_standardize_phone_numbers(tmp_path: Path) -> None:
    wb_path = create_sample_workbook(tmp_path / "test_wb.xlsx")
    registry = ToolRegistry()

    result = registry.execute(
        "standardize_phone_numbers",
        params={
            "file_path": str(wb_path),
            "sheet_name": "Data",
            "columns": ["Phone"],
            "format_type": "E164",
        },
    )
    assert result.success is True

    df = PandasService.read_sheet(wb_path, sheet_name="Data")
    assert str(df["Phone"].iloc[0]).endswith("14155551234")
    assert str(df["Phone"].iloc[1]).endswith("3125556789")
