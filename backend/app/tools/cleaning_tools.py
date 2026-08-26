"""
AI Excel Studio — Deterministic Data Cleaning & Transformation Tools.

Registers data cleaning, deduplication, date/phone normalization, and transformation
tools in the ToolRegistry with explicit schemas and permission levels.
"""

from __future__ import annotations

from typing import Any

from app.application.services.cleaning_service import DataCleaningService
from app.application.services.pandas_service import PandasService
from app.core.constants import ToolPermission
from app.tools.registry import ToolDefinition, ToolParameter, ToolRegistry


def register_cleaning_tools(registry: ToolRegistry | None = None) -> None:
    """Register all data cleaning and transformation tools into the ToolRegistry."""
    reg = registry or ToolRegistry()

    # 1. clean_whitespace
    reg.register(ToolDefinition(
        name="clean_whitespace",
        description="Clean whitespace (strip leading/trailing and collapse multiple spaces) in sheet columns.",
        permission=ToolPermission.DATA_MODIFY,
        parameters=[
            ToolParameter(name="file_path", type="string", description="Path to the Excel workbook file.", required=True),
            ToolParameter(name="sheet_name", type="string", description="Name of the worksheet to clean.", required=False, default=None),
            ToolParameter(name="columns", type="array", description="List of column names to clean (defaults to all text columns).", required=False, default=None),
            ToolParameter(name="mode", type="string", description="Cleaning mode ('strip', 'collapse', 'all').", required=False, default="all", enum=["strip", "collapse", "all"]),
        ],
        handler=_handle_clean_whitespace,
    ))

    # 2. change_column_case
    reg.register(ToolDefinition(
        name="change_column_case",
        description="Convert text casing of specified columns to lower, upper, title, sentence, snake, or camel case.",
        permission=ToolPermission.DATA_MODIFY,
        parameters=[
            ToolParameter(name="file_path", type="string", description="Path to the Excel workbook file.", required=True),
            ToolParameter(name="sheet_name", type="string", description="Name of the worksheet.", required=False, default=None),
            ToolParameter(name="columns", type="array", description="List of column names to transform.", required=True),
            ToolParameter(name="case_type", type="string", description="Casing type.", required=False, default="title", enum=["lower", "upper", "title", "sentence", "snake", "camel"]),
        ],
        handler=_handle_change_column_case,
    ))

    # 3. deduplicate_rows
    reg.register(ToolDefinition(
        name="deduplicate_rows",
        description="Remove exact duplicate rows from a worksheet based on all or specified subset of columns.",
        permission=ToolPermission.DATA_MODIFY,
        parameters=[
            ToolParameter(name="file_path", type="string", description="Path to the Excel workbook file.", required=True),
            ToolParameter(name="sheet_name", type="string", description="Name of the worksheet.", required=False, default=None),
            ToolParameter(name="subset", type="array", description="Optional list of column names to check for duplicates.", required=False, default=None),
            ToolParameter(name="keep", type="string", description="Which duplicate to keep ('first', 'last', 'none').", required=False, default="first", enum=["first", "last", "none"]),
        ],
        handler=_handle_deduplicate_rows,
    ))

    # 4. fuzzy_deduplicate_rows
    reg.register(ToolDefinition(
        name="fuzzy_deduplicate_rows",
        description="Remove near-duplicate rows using fuzzy text matching with RapidFuzz on a specific column.",
        permission=ToolPermission.DATA_MODIFY,
        parameters=[
            ToolParameter(name="file_path", type="string", description="Path to the Excel workbook file.", required=True),
            ToolParameter(name="sheet_name", type="string", description="Name of the worksheet.", required=False, default=None),
            ToolParameter(name="column", type="string", description="Column to calculate similarity on (e.g. 'Company Name', 'Customer').", required=True),
            ToolParameter(name="threshold", type="number", description="Similarity threshold percentage (0-100, default 85.0).", required=False, default=85.0),
            ToolParameter(name="keep", type="string", description="Which duplicate to keep ('first', 'last').", required=False, default="first", enum=["first", "last"]),
        ],
        handler=_handle_fuzzy_deduplicate_rows,
    ))

    # 5. standardize_dates
    reg.register(ToolDefinition(
        name="standardize_dates",
        description="Parse and normalize varied date strings into a uniform target date format (e.g. YYYY-MM-DD).",
        permission=ToolPermission.DATA_MODIFY,
        parameters=[
            ToolParameter(name="file_path", type="string", description="Path to the Excel workbook file.", required=True),
            ToolParameter(name="sheet_name", type="string", description="Name of the worksheet.", required=False, default=None),
            ToolParameter(name="columns", type="array", description="List of column names containing dates.", required=True),
            ToolParameter(name="target_format", type="string", description="Desired strftime format (e.g. '%Y-%m-%d').", required=False, default="%Y-%m-%d"),
        ],
        handler=_handle_standardize_dates,
    ))

    # 6. standardize_phone_numbers
    reg.register(ToolDefinition(
        name="standardize_phone_numbers",
        description="Parse and standardize phone numbers to standard E.164, National, or International formatting.",
        permission=ToolPermission.DATA_MODIFY,
        parameters=[
            ToolParameter(name="file_path", type="string", description="Path to the Excel workbook file.", required=True),
            ToolParameter(name="sheet_name", type="string", description="Name of the worksheet.", required=False, default=None),
            ToolParameter(name="columns", type="array", description="List of column names containing phone numbers.", required=True),
            ToolParameter(name="default_region", type="string", description="Two-letter ISO country code fallback (e.g. 'US', 'GB', 'CA').", required=False, default="US"),
            ToolParameter(name="format_type", type="string", description="Format standard ('E164', 'NATIONAL', 'INTERNATIONAL').", required=False, default="E164", enum=["E164", "NATIONAL", "INTERNATIONAL"]),
        ],
        handler=_handle_standardize_phone_numbers,
    ))

    # 7. split_column
    reg.register(ToolDefinition(
        name="split_column",
        description="Split a text column into multiple columns by delimiter (e.g. Full Name -> First Name, Last Name).",
        permission=ToolPermission.DATA_MODIFY,
        parameters=[
            ToolParameter(name="file_path", type="string", description="Path to the Excel workbook file.", required=True),
            ToolParameter(name="sheet_name", type="string", description="Name of the worksheet.", required=False, default=None),
            ToolParameter(name="column", type="string", description="Column to split.", required=True),
            ToolParameter(name="delimiter", type="string", description="Delimiter character or string (default ',').", required=False, default=","),
            ToolParameter(name="new_column_names", type="array", description="Optional names for newly created columns.", required=False, default=None),
            ToolParameter(name="max_splits", type="integer", description="Maximum number of splits (-1 for unlimited).", required=False, default=-1),
        ],
        handler=_handle_split_column,
    ))

    # 8. merge_columns
    reg.register(ToolDefinition(
        name="merge_columns",
        description="Concatenate multiple columns into a single column with a separator.",
        permission=ToolPermission.DATA_MODIFY,
        parameters=[
            ToolParameter(name="file_path", type="string", description="Path to the Excel workbook file.", required=True),
            ToolParameter(name="sheet_name", type="string", description="Name of the worksheet.", required=False, default=None),
            ToolParameter(name="columns", type="array", description="List of columns to merge in order.", required=True),
            ToolParameter(name="new_column_name", type="string", description="Name of the newly merged column.", required=True),
            ToolParameter(name="separator", type="string", description="Separator between joined values (default ' ').", required=False, default=" "),
            ToolParameter(name="drop_originals", type="boolean", description="Whether to delete original source columns.", required=False, default=False),
        ],
        handler=_handle_merge_columns,
    ))

    # 9. detect_outliers
    reg.register(ToolDefinition(
        name="detect_outliers",
        description="Statistically detect outliers/anomalies in numeric columns using IQR or Z-Score.",
        permission=ToolPermission.READ_ONLY,
        parameters=[
            ToolParameter(name="file_path", type="string", description="Path to the Excel workbook file.", required=True),
            ToolParameter(name="sheet_name", type="string", description="Name of the worksheet.", required=False, default=None),
            ToolParameter(name="columns", type="array", description="List of numeric columns to analyze.", required=True),
            ToolParameter(name="method", type="string", description="Detection method ('iqr' or 'zscore').", required=False, default="iqr", enum=["iqr", "zscore"]),
            ToolParameter(name="threshold", type="number", description="Threshold multiplier (1.5 for IQR, 3.0 for Z-Score).", required=False, default=1.5),
        ],
        handler=_handle_detect_outliers,
    ))

    # 10. impute_missing_values
    reg.register(ToolDefinition(
        name="impute_missing_values",
        description="Fill missing/null values across columns using mean, median, mode, forward fill, backward fill, or constant.",
        permission=ToolPermission.DATA_MODIFY,
        parameters=[
            ToolParameter(name="file_path", type="string", description="Path to the Excel workbook file.", required=True),
            ToolParameter(name="sheet_name", type="string", description="Name of the worksheet.", required=False, default=None),
            ToolParameter(name="columns", type="array", description="Columns to impute missing values for.", required=True),
            ToolParameter(name="strategy", type="string", description="Imputation strategy.", required=False, default="constant", enum=["mean", "median", "mode", "forward", "backward", "constant"]),
            ToolParameter(name="fill_value", type="string", description="Value to fill if strategy is 'constant'.", required=False, default=""),
        ],
        handler=_handle_impute_missing_values,
    ))

    # 11. filter_rows
    reg.register(ToolDefinition(
        name="filter_rows",
        description="Filter and delete rows matching a comparison condition on a column.",
        permission=ToolPermission.DATA_MODIFY,
        parameters=[
            ToolParameter(name="file_path", type="string", description="Path to the Excel workbook file.", required=True),
            ToolParameter(name="sheet_name", type="string", description="Name of the worksheet.", required=False, default=None),
            ToolParameter(name="column", type="string", description="Column to evaluate.", required=True),
            ToolParameter(name="operator", type="string", description="Comparison operator.", required=True, enum=["==", "!=", ">", "<", ">=", "<=", "contains", "is_null", "is_not_null"]),
            ToolParameter(name="value", type="string", description="Value to compare against.", required=False, default=None),
        ],
        handler=_handle_filter_rows,
    ))


# ----------------------------------------------------------------------
# Tool Handlers
# ----------------------------------------------------------------------

def _handle_clean_whitespace(
    file_path: str,
    sheet_name: str | None = None,
    columns: list[str] | None = None,
    mode: str = "all",
) -> dict[str, Any]:
    df = PandasService.read_sheet(file_path, sheet_name=sheet_name)
    df_clean = DataCleaningService.clean_whitespace(df, columns=columns, mode=mode)  # type: ignore[arg-type]
    PandasService.write_sheet(df_clean, file_path, sheet_name=sheet_name or "Sheet1")
    return {
        "success": True,
        "operation": "clean_whitespace",
        "columns_cleaned": columns or list(df_clean.columns),
        "total_rows": len(df_clean),
    }


def _handle_change_column_case(
    file_path: str,
    columns: list[str],
    sheet_name: str | None = None,
    case_type: str = "title",
) -> dict[str, Any]:
    df = PandasService.read_sheet(file_path, sheet_name=sheet_name)
    df_clean = DataCleaningService.change_case(df, columns=columns, case_type=case_type)  # type: ignore[arg-type]
    PandasService.write_sheet(df_clean, file_path, sheet_name=sheet_name or "Sheet1")
    return {
        "success": True,
        "operation": "change_column_case",
        "case_type": case_type,
        "columns": columns,
        "total_rows": len(df_clean),
    }


def _handle_deduplicate_rows(
    file_path: str,
    sheet_name: str | None = None,
    subset: list[str] | None = None,
    keep: str = "first",
) -> dict[str, Any]:
    df = PandasService.read_sheet(file_path, sheet_name=sheet_name)
    initial_count = len(df)
    df_clean = DataCleaningService.deduplicate_exact(df, subset=subset, keep=keep)  # type: ignore[arg-type]
    PandasService.write_sheet(df_clean, file_path, sheet_name=sheet_name or "Sheet1")
    return {
        "success": True,
        "operation": "deduplicate_rows",
        "initial_rows": initial_count,
        "remaining_rows": len(df_clean),
        "removed_duplicates": initial_count - len(df_clean),
    }


def _handle_fuzzy_deduplicate_rows(
    file_path: str,
    column: str,
    sheet_name: str | None = None,
    threshold: float = 85.0,
    keep: str = "first",
) -> dict[str, Any]:
    df = PandasService.read_sheet(file_path, sheet_name=sheet_name)
    initial_count = len(df)
    df_clean = DataCleaningService.deduplicate_fuzzy(df, column=column, threshold=threshold, keep=keep)  # type: ignore[arg-type]
    PandasService.write_sheet(df_clean, file_path, sheet_name=sheet_name or "Sheet1")
    return {
        "success": True,
        "operation": "fuzzy_deduplicate_rows",
        "column": column,
        "threshold": threshold,
        "initial_rows": initial_count,
        "remaining_rows": len(df_clean),
        "removed_duplicates": initial_count - len(df_clean),
    }


def _handle_standardize_dates(
    file_path: str,
    columns: list[str],
    sheet_name: str | None = None,
    target_format: str = "%Y-%m-%d",
) -> dict[str, Any]:
    df = PandasService.read_sheet(file_path, sheet_name=sheet_name)
    df_clean = DataCleaningService.standardize_dates(df, columns=columns, target_format=target_format)
    PandasService.write_sheet(df_clean, file_path, sheet_name=sheet_name or "Sheet1")
    return {
        "success": True,
        "operation": "standardize_dates",
        "columns": columns,
        "target_format": target_format,
        "total_rows": len(df_clean),
    }


def _handle_standardize_phone_numbers(
    file_path: str,
    columns: list[str],
    sheet_name: str | None = None,
    default_region: str = "US",
    format_type: str = "E164",
) -> dict[str, Any]:
    df = PandasService.read_sheet(file_path, sheet_name=sheet_name)
    df_clean = DataCleaningService.standardize_phone_numbers(
        df, columns=columns, default_region=default_region, format_type=format_type  # type: ignore[arg-type]
    )
    PandasService.write_sheet(df_clean, file_path, sheet_name=sheet_name or "Sheet1")
    return {
        "success": True,
        "operation": "standardize_phone_numbers",
        "columns": columns,
        "region": default_region,
        "format": format_type,
        "total_rows": len(df_clean),
    }


def _handle_split_column(
    file_path: str,
    column: str,
    sheet_name: str | None = None,
    delimiter: str = ",",
    new_column_names: list[str] | None = None,
    max_splits: int = -1,
) -> dict[str, Any]:
    df = PandasService.read_sheet(file_path, sheet_name=sheet_name)
    df_clean = DataCleaningService.split_column(
        df, column=column, delimiter=delimiter, new_column_names=new_column_names, max_splits=max_splits
    )
    PandasService.write_sheet(df_clean, file_path, sheet_name=sheet_name or "Sheet1")
    return {
        "success": True,
        "operation": "split_column",
        "original_column": column,
        "columns_after_split": list(df_clean.columns),
        "total_rows": len(df_clean),
    }


def _handle_merge_columns(
    file_path: str,
    columns: list[str],
    new_column_name: str,
    sheet_name: str | None = None,
    separator: str = " ",
    drop_originals: bool = False,
) -> dict[str, Any]:
    df = PandasService.read_sheet(file_path, sheet_name=sheet_name)
    df_clean = DataCleaningService.merge_columns(
        df, columns=columns, new_column_name=new_column_name, separator=separator, drop_originals=drop_originals
    )
    PandasService.write_sheet(df_clean, file_path, sheet_name=sheet_name or "Sheet1")
    return {
        "success": True,
        "operation": "merge_columns",
        "source_columns": columns,
        "merged_column": new_column_name,
        "total_rows": len(df_clean),
    }


def _handle_detect_outliers(
    file_path: str,
    columns: list[str],
    sheet_name: str | None = None,
    method: str = "iqr",
    threshold: float = 1.5,
) -> dict[str, Any]:
    df = PandasService.read_sheet(file_path, sheet_name=sheet_name)
    results = DataCleaningService.detect_outliers(
        df, columns=columns, method=method, threshold=threshold  # type: ignore[arg-type]
    )
    return {
        "success": True,
        "operation": "detect_outliers",
        "method": method,
        "threshold": threshold,
        "outliers": results,
    }


def _handle_impute_missing_values(
    file_path: str,
    columns: list[str],
    sheet_name: str | None = None,
    strategy: str = "constant",
    fill_value: Any = "",
) -> dict[str, Any]:
    df = PandasService.read_sheet(file_path, sheet_name=sheet_name)
    df_clean = DataCleaningService.impute_missing_values(
        df, columns=columns, strategy=strategy, fill_value=fill_value  # type: ignore[arg-type]
    )
    PandasService.write_sheet(df_clean, file_path, sheet_name=sheet_name or "Sheet1")
    return {
        "success": True,
        "operation": "impute_missing_values",
        "columns": columns,
        "strategy": strategy,
        "total_rows": len(df_clean),
    }


def _handle_filter_rows(
    file_path: str,
    column: str,
    operator: str,
    sheet_name: str | None = None,
    value: Any = None,
) -> dict[str, Any]:
    df = PandasService.read_sheet(file_path, sheet_name=sheet_name)
    initial_count = len(df)
    df_clean = DataCleaningService.filter_and_delete_rows(
        df, column=column, operator=operator, value=value  # type: ignore[arg-type]
    )
    PandasService.write_sheet(df_clean, file_path, sheet_name=sheet_name or "Sheet1")
    return {
        "success": True,
        "operation": "filter_rows",
        "column": column,
        "operator": operator,
        "initial_rows": initial_count,
        "remaining_rows": len(df_clean),
        "deleted_rows": initial_count - len(df_clean),
    }
