"""
AI Excel Studio — pandas Integration Service.

Bridges pandas DataFrames with openpyxl workbooks for data transformation,
CSV/TSV import-export, and data profiling (column stats / summaries for AI context).
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd
from openpyxl import Workbook

from app.core.constants import HEADER_ROW_INDEX, MAX_SAMPLE_ROWS_FOR_AI
from app.core.exceptions import WorkbookError
from app.core.logging import get_logger

logger = get_logger(__name__)


class PandasService:
    """Service for DataFrame ↔ Excel bridging and data profiling."""

    # ------------------------------------------------------------------
    # Read
    # ------------------------------------------------------------------

    @staticmethod
    def read_sheet_as_dataframe(
        file_path: Path | str,
        sheet: str | None = None,
        sheet_name: str | None = None,
        header_row: int = HEADER_ROW_INDEX,
    ) -> pd.DataFrame:
        """
        Load an Excel sheet into a pandas DataFrame.

        Args:
            file_path: Path to the .xlsx file.
            sheet: Sheet name (or None for the first sheet).
            sheet_name: Alias for sheet parameter.
            header_row: 1-indexed row number containing headers.
        """
        target_sheet = sheet_name if sheet_name is not None else sheet
        path = Path(file_path).resolve()
        if not path.exists():
            raise WorkbookError(
                f"File does not exist: {path.name}",
                details={"path": str(path)},
            )
        try:
            df = pd.read_excel(
                str(path),
                sheet_name=target_sheet or 0,
                header=header_row - 1,  # pandas uses 0-indexed
                engine="openpyxl",
            )
        except Exception as exc:
            raise WorkbookError(
                f"Failed to read sheet as DataFrame: {exc}",
                details={"path": str(path), "sheet": sheet},
            ) from exc
        return df

    # ------------------------------------------------------------------
    # Write
    # ------------------------------------------------------------------

    @staticmethod
    def write_dataframe_to_sheet(
        df: pd.DataFrame,
        file_path: Path | str,
        sheet: str = "Sheet1",
        sheet_name: str | None = None,
        start_row: int = 1,
        include_header: bool = True,
        if_sheet_exists: str = "replace",
    ) -> Path:
        """
        Write a DataFrame to a specific sheet in an Excel file.

        If the file doesn't exist, a new workbook is created.

        Args:
            df: The DataFrame to write.
            file_path: Target .xlsx path.
            sheet: Sheet name to write to.
            sheet_name: Alias for sheet parameter.
            start_row: 1-indexed starting row.
            include_header: Whether to write column headers.
            if_sheet_exists: 'replace', 'overlay', or 'new' (appended name).

        Returns:
            The resolved path of the saved file.
        """
        target_sheet = sheet_name if sheet_name is not None else sheet
        path = Path(file_path).resolve()
        path.parent.mkdir(parents=True, exist_ok=True)

        mode = "a" if path.exists() else "w"
        try:
            with pd.ExcelWriter(
                str(path),
                engine="openpyxl",
                mode=mode,
                if_sheet_exists=if_sheet_exists if mode == "a" else None,
            ) as writer:
                df.to_excel(
                    writer,
                    sheet_name=target_sheet,
                    index=False,
                    header=include_header,
                    startrow=start_row - 1,  # pandas uses 0-indexed
                )
        except Exception as exc:
            raise WorkbookError(
                f"Failed to write DataFrame to sheet: {exc}",
                details={"path": str(path), "sheet": sheet},
            ) from exc

        logger.debug(
            "Wrote DataFrame to sheet",
            path=str(path),
            sheet=target_sheet,
            rows=len(df),
            cols=len(df.columns),
        )
        return path

    # Convenience aliases
    read_sheet = read_sheet_as_dataframe
    write_sheet = write_dataframe_to_sheet

    @staticmethod
    def write_dataframe_to_workbook(
        wb: Workbook,
        sheet: str,
        df: pd.DataFrame,
        start_row: int = 1,
        start_col: int = 1,
        include_header: bool = True,
    ) -> None:
        """
        Write a DataFrame directly into an openpyxl Workbook sheet object.

        Unlike write_dataframe_to_sheet, this does NOT save the file —
        the caller is responsible for calling ExcelService.save_workbook().
        """
        if sheet not in wb.sheetnames:
            raise WorkbookError(
                f"Sheet '{sheet}' not found.",
                details={"sheet": sheet},
            )
        ws = wb[sheet]

        current_row = start_row
        if include_header:
            for c_offset, col_name in enumerate(df.columns):
                ws.cell(row=current_row, column=start_col + c_offset, value=str(col_name))
            current_row += 1

        for _, data_row in df.iterrows():
            for c_offset, value in enumerate(data_row):
                # Convert numpy types to native Python
                cell_value = _to_native(value)
                ws.cell(row=current_row, column=start_col + c_offset, value=cell_value)
            current_row += 1

    # ------------------------------------------------------------------
    # CSV Import / Export
    # ------------------------------------------------------------------

    @staticmethod
    def csv_to_dataframe(
        file_path: Path | str,
        encoding: str = "utf-8",
        delimiter: str = ",",
    ) -> pd.DataFrame:
        """Import a CSV or TSV file into a DataFrame."""
        path = Path(file_path).resolve()
        if not path.exists():
            raise WorkbookError(
                f"CSV file does not exist: {path.name}",
                details={"path": str(path)},
            )
        try:
            df = pd.read_csv(str(path), encoding=encoding, sep=delimiter)
        except Exception as exc:
            raise WorkbookError(
                f"Failed to read CSV: {exc}",
                details={"path": str(path)},
            ) from exc
        return df

    @staticmethod
    def dataframe_to_csv(
        df: pd.DataFrame,
        output_path: Path | str,
        encoding: str = "utf-8",
        delimiter: str = ",",
    ) -> Path:
        """Export a DataFrame to CSV."""
        path = Path(output_path).resolve()
        path.parent.mkdir(parents=True, exist_ok=True)
        try:
            df.to_csv(str(path), index=False, encoding=encoding, sep=delimiter)
        except Exception as exc:
            raise WorkbookError(
                f"Failed to write CSV: {exc}",
                details={"path": str(path)},
            ) from exc
        return path

    # ------------------------------------------------------------------
    # Data Profiling (for AI context)
    # ------------------------------------------------------------------

    @staticmethod
    def get_column_stats(df: pd.DataFrame, column: str) -> dict[str, Any]:
        """
        Return basic statistics for a single column.

        Returns dict with: count, unique, nulls, dtype, and optionally
        min, max, mean (for numerics).
        """
        if column not in df.columns:
            raise WorkbookError(
                f"Column '{column}' not found in DataFrame.",
                details={"column": column, "available": list(df.columns)},
            )
        col = df[column]
        stats: dict[str, Any] = {
            "column": column,
            "count": int(col.count()),
            "unique": int(col.nunique()),
            "nulls": int(col.isna().sum()),
            "dtype": str(col.dtype),
        }
        if pd.api.types.is_numeric_dtype(col):
            stats["min"] = _to_native(col.min())
            stats["max"] = _to_native(col.max())
            stats["mean"] = _to_native(col.mean())
            stats["std"] = _to_native(col.std())
        return stats

    @staticmethod
    def get_data_summary(
        df: pd.DataFrame,
        max_sample_rows: int = MAX_SAMPLE_ROWS_FOR_AI,
    ) -> dict[str, Any]:
        """
        Return a compact summary of a DataFrame suitable for AI context.

        Includes shape, column dtypes, null counts, and a sample of rows.
        """
        columns_info: list[dict[str, Any]] = []
        for col_name in df.columns:
            col = df[col_name]
            info: dict[str, Any] = {
                "name": str(col_name),
                "dtype": str(col.dtype),
                "nulls": int(col.isna().sum()),
                "unique": int(col.nunique()),
            }
            if pd.api.types.is_numeric_dtype(col):
                info["min"] = _to_native(col.min())
                info["max"] = _to_native(col.max())
            columns_info.append(info)

        sample = df.head(max_sample_rows)
        sample_rows: list[dict[str, Any]] = []
        for _, row in sample.iterrows():
            sample_rows.append({str(k): _to_native(v) for k, v in row.items()})

        return {
            "rows": len(df),
            "cols": len(df.columns),
            "columns": columns_info,
            "sample_rows": sample_rows,
        }


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _to_native(value: Any) -> Any:
    """Convert numpy/pandas types to native Python for JSON serialisation."""
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return None
    if hasattr(value, "item"):
        return value.item()
    return value
