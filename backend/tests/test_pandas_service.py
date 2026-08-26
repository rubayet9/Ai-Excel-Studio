"""
AI Excel Studio — pandas Service Unit Tests.

Tests DataFrame ↔ Excel bridging, CSV import/export, and data profiling.
"""

from pathlib import Path

import pandas as pd
import pytest

from app.application.services.excel_service import ExcelService
from app.application.services.pandas_service import PandasService
from app.core.exceptions import WorkbookError


@pytest.fixture
def sample_df() -> pd.DataFrame:
    """Create a sample DataFrame for testing."""
    return pd.DataFrame({
        "Name": ["Alice", "Bob", "Charlie", "Diana"],
        "Age": [30, 25, 35, 28],
        "City": ["New York", "London", "Paris", "London"],
        "Score": [90.5, 85.0, 92.3, 88.7],
    })


@pytest.fixture
def sample_xlsx(tmp_path: Path, sample_df: pd.DataFrame) -> Path:
    """Create a sample .xlsx file with a DataFrame."""
    file_path = tmp_path / "sample.xlsx"
    PandasService.write_dataframe_to_sheet(sample_df, file_path, sheet="Data")
    return file_path


@pytest.fixture
def sample_csv(tmp_path: Path, sample_df: pd.DataFrame) -> Path:
    """Create a sample .csv file."""
    file_path = tmp_path / "sample.csv"
    PandasService.dataframe_to_csv(sample_df, file_path)
    return file_path


class TestReadSheet:
    """Tests for reading Excel sheets as DataFrames."""

    def test_read_sheet_default(self, sample_xlsx: Path) -> None:
        df = PandasService.read_sheet_as_dataframe(sample_xlsx)
        assert len(df) == 4
        assert list(df.columns) == ["Name", "Age", "City", "Score"]

    def test_read_sheet_by_name(self, sample_xlsx: Path) -> None:
        df = PandasService.read_sheet_as_dataframe(sample_xlsx, sheet="Data")
        assert len(df) == 4
        assert df.iloc[0]["Name"] == "Alice"

    def test_read_sheet_values(self, sample_xlsx: Path) -> None:
        df = PandasService.read_sheet_as_dataframe(sample_xlsx, sheet="Data")
        assert df["Age"].tolist() == [30, 25, 35, 28]
        assert df["City"].tolist() == ["New York", "London", "Paris", "London"]

    def test_read_nonexistent_file(self, tmp_path: Path) -> None:
        with pytest.raises(WorkbookError, match="does not exist"):
            PandasService.read_sheet_as_dataframe(tmp_path / "missing.xlsx")


class TestWriteSheet:
    """Tests for writing DataFrames to Excel sheets."""

    def test_write_and_readback(self, tmp_path: Path, sample_df: pd.DataFrame) -> None:
        file_path = tmp_path / "output.xlsx"
        PandasService.write_dataframe_to_sheet(sample_df, file_path, sheet="Results")
        # Read it back
        df_read = PandasService.read_sheet_as_dataframe(file_path, sheet="Results")
        assert len(df_read) == len(sample_df)
        assert list(df_read.columns) == list(sample_df.columns)

    def test_write_to_workbook_object(self, tmp_path: Path, sample_df: pd.DataFrame) -> None:
        file_path = tmp_path / "wb_write.xlsx"
        ExcelService.create_workbook(file_path, sheet_names=["Output"])
        wb = ExcelService.open_workbook(file_path)
        PandasService.write_dataframe_to_workbook(wb, "Output", sample_df, start_row=1)
        ExcelService.save_workbook(wb, file_path)

        # Read back and verify
        df_read = PandasService.read_sheet_as_dataframe(file_path, sheet="Output")
        assert len(df_read) == 4
        assert df_read.iloc[0]["Name"] == "Alice"

    def test_write_without_header(self, tmp_path: Path, sample_df: pd.DataFrame) -> None:
        file_path = tmp_path / "no_header.xlsx"
        PandasService.write_dataframe_to_sheet(
            sample_df, file_path, sheet="Data", include_header=False,
        )
        # Read with no header — pandas will auto-generate 0, 1, 2, 3
        df_read = pd.read_excel(str(file_path), header=None, engine="openpyxl")
        assert len(df_read) == 4
        assert df_read.iloc[0][0] == "Alice"

    def test_write_to_nonexistent_sheet_in_workbook(
        self, tmp_path: Path, sample_df: pd.DataFrame,
    ) -> None:
        file_path = tmp_path / "test.xlsx"
        ExcelService.create_workbook(file_path, ["Sheet1"])
        wb = ExcelService.open_workbook(file_path)
        with pytest.raises(WorkbookError, match="not found"):
            PandasService.write_dataframe_to_workbook(wb, "NonExistent", sample_df)
        wb.close()


class TestCSV:
    """Tests for CSV import and export."""

    def test_csv_roundtrip(self, tmp_path: Path, sample_df: pd.DataFrame) -> None:
        csv_path = tmp_path / "roundtrip.csv"
        PandasService.dataframe_to_csv(sample_df, csv_path)
        df_read = PandasService.csv_to_dataframe(csv_path)
        assert len(df_read) == len(sample_df)
        assert list(df_read.columns) == list(sample_df.columns)

    def test_csv_custom_delimiter(self, tmp_path: Path, sample_df: pd.DataFrame) -> None:
        tsv_path = tmp_path / "data.tsv"
        PandasService.dataframe_to_csv(sample_df, tsv_path, delimiter="\t")
        df_read = PandasService.csv_to_dataframe(tsv_path, delimiter="\t")
        assert len(df_read) == 4

    def test_csv_nonexistent_file(self, tmp_path: Path) -> None:
        with pytest.raises(WorkbookError, match="does not exist"):
            PandasService.csv_to_dataframe(tmp_path / "missing.csv")


class TestDataProfiling:
    """Tests for column stats and data summary."""

    def test_column_stats_numeric(self, sample_df: pd.DataFrame) -> None:
        stats = PandasService.get_column_stats(sample_df, "Age")
        assert stats["column"] == "Age"
        assert stats["count"] == 4
        assert stats["nulls"] == 0
        assert stats["min"] == 25
        assert stats["max"] == 35
        assert "mean" in stats

    def test_column_stats_string(self, sample_df: pd.DataFrame) -> None:
        stats = PandasService.get_column_stats(sample_df, "City")
        assert stats["column"] == "City"
        assert stats["unique"] == 3  # New York, London, Paris
        assert "mean" not in stats  # strings don't have mean

    def test_column_stats_missing_column(self, sample_df: pd.DataFrame) -> None:
        with pytest.raises(WorkbookError, match="not found"):
            PandasService.get_column_stats(sample_df, "NonExistent")

    def test_data_summary(self, sample_df: pd.DataFrame) -> None:
        summary = PandasService.get_data_summary(sample_df)
        assert summary["rows"] == 4
        assert summary["cols"] == 4
        assert len(summary["columns"]) == 4
        assert len(summary["sample_rows"]) == 4
        # Check column info structure
        name_col = summary["columns"][0]
        assert name_col["name"] == "Name"
        assert "dtype" in name_col
        assert "nulls" in name_col

    def test_data_summary_truncated(self, sample_df: pd.DataFrame) -> None:
        summary = PandasService.get_data_summary(sample_df, max_sample_rows=2)
        assert len(summary["sample_rows"]) == 2
        assert summary["rows"] == 4  # total is still 4
