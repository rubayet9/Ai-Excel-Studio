"""
AI Excel Studio — Data Cleaning & Transformation Routes.

Provides REST endpoints for applying data transformations to workbook sheets,
dry-run previewing transformations, and outlier anomaly detection.
"""

from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Annotated, Any, Literal

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_db_session
from app.application.services.cleaning_service import DataCleaningService
from app.application.services.excel_service import ExcelService
from app.application.services.pandas_service import PandasService
from app.core.exceptions import AppError
from app.infrastructure.database.models.workbook import WorkbookVersion
from app.infrastructure.database.repositories.file_repo import FileRepository, WorkbookRepository

router = APIRouter()


class CleaningApplyRequest(BaseModel):
    """Schema for applying a data cleaning operation to a workbook sheet."""

    workbook_id: int
    sheet_name: str | None = None
    operation: Literal[
        "clean_whitespace",
        "change_case",
        "deduplicate_exact",
        "deduplicate_fuzzy",
        "standardize_dates",
        "standardize_phone_numbers",
        "split_column",
        "merge_columns",
        "impute_missing",
        "filter_rows",
    ]
    params: dict[str, Any] = Field(default_factory=dict)
    change_summary: str | None = None


class CleaningPreviewRequest(BaseModel):
    """Schema for dry-run previewing a cleaning transformation."""

    headers: list[str]
    rows: list[list[Any]]
    operation: Literal[
        "clean_whitespace",
        "change_case",
        "deduplicate_exact",
        "deduplicate_fuzzy",
        "standardize_dates",
        "standardize_phone_numbers",
        "split_column",
        "merge_columns",
        "impute_missing",
        "filter_rows",
    ]
    params: dict[str, Any] = Field(default_factory=dict)


class OutlierDetectRequest(BaseModel):
    """Schema for detecting outliers in a workbook sheet."""

    workbook_id: int
    sheet_name: str | None = None
    columns: list[str]
    method: Literal["iqr", "zscore"] = "iqr"
    threshold: float = 1.5


@router.post("/cleaning/apply", status_code=status.HTTP_200_OK)
async def apply_cleaning_operation(
    request: CleaningApplyRequest,
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> dict[str, Any]:
    """Apply a data cleaning operation to a workbook sheet and save a new version."""
    wb_repo = WorkbookRepository(session)
    workbook = await wb_repo.get_with_versions(request.workbook_id)
    if not workbook:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Workbook with ID {request.workbook_id} not found.",
        )

    file_repo = FileRepository(session)
    file_record = await file_repo.get_by_id(workbook.file_id)
    if not file_record:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Underlying file with ID {workbook.file_id} not found.",
        )

    file_path = file_record.path
    sheet_name = request.sheet_name or "Sheet1"

    try:
        df = PandasService.read_sheet(file_path, sheet_name=sheet_name)
        initial_rows = len(df)
        df_clean = _dispatch_cleaning(df, request.operation, request.params)

        # Write updated sheet to workbook
        PandasService.write_sheet(df_clean, file_path, sheet_name=sheet_name)

        # Update SHA256 and metadata
        p = Path(file_path)
        file_record.sha256 = hashlib.sha256(p.read_bytes()).hexdigest()
        file_record.size_bytes = p.stat().st_size

        # Create WorkbookVersion
        next_ver = (len(workbook.versions) + 1) if workbook.versions else 1
        summary = request.change_summary or f"Applied {request.operation} on {sheet_name}"
        version = WorkbookVersion(
            workbook_id=workbook.id,
            version_number=next_ver,
            file_id=workbook.file_id,
            change_summary=summary,
        )
        session.add(version)
        await session.flush()

        preview = ExcelService.get_preview(file_path, sheet=sheet_name, page=1, page_size=50)

        return {
            "success": True,
            "operation": request.operation,
            "version_number": next_ver,
            "initial_rows": initial_rows,
            "final_rows": len(df_clean),
            "preview": preview,
        }
    except AppError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(exc)) from exc


@router.post("/cleaning/preview", status_code=status.HTTP_200_OK)
async def preview_cleaning_operation(request: CleaningPreviewRequest) -> dict[str, Any]:
    """Perform a dry-run transformation on tabular data in-memory without modifying files."""
    import pandas as pd

    try:
        df = pd.DataFrame(request.rows, columns=request.headers)
        df_clean = _dispatch_cleaning(df, request.operation, request.params)

        return {
            "success": True,
            "operation": request.operation,
            "headers": list(df_clean.columns),
            "rows": df_clean.values.tolist(),
            "total_rows": len(df_clean),
        }
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


@router.post("/cleaning/outliers", status_code=status.HTTP_200_OK)
async def detect_outliers_endpoint(
    request: OutlierDetectRequest,
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> dict[str, Any]:
    """Detect statistical outliers in numeric columns of a workbook sheet."""
    wb_repo = WorkbookRepository(session)
    workbook = await wb_repo.get_by_id(request.workbook_id)
    if not workbook:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Workbook with ID {request.workbook_id} not found.",
        )

    file_repo = FileRepository(session)
    file_record = await file_repo.get_by_id(workbook.file_id)
    if not file_record:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Underlying file with ID {workbook.file_id} not found.",
        )

    df = PandasService.read_sheet(file_record.path, sheet_name=request.sheet_name)
    results = DataCleaningService.detect_outliers(
        df,
        columns=request.columns,
        method=request.method,
        threshold=request.threshold,
    )
    return {
        "success": True,
        "workbook_id": request.workbook_id,
        "sheet_name": request.sheet_name,
        "method": request.method,
        "threshold": request.threshold,
        "outliers": results,
    }


def _dispatch_cleaning(df: Any, operation: str, params: dict[str, Any]) -> Any:
    """Dispatch cleaning operation on DataFrame with provided parameters."""
    if operation == "clean_whitespace":
        return DataCleaningService.clean_whitespace(
            df,
            columns=params.get("columns"),
            mode=params.get("mode", "all"),
        )
    elif operation == "change_case":
        return DataCleaningService.change_case(
            df,
            columns=params.get("columns", []),
            case_type=params.get("case_type", "title"),
        )
    elif operation == "deduplicate_exact":
        return DataCleaningService.deduplicate_exact(
            df,
            subset=params.get("subset"),
            keep=params.get("keep", "first"),
        )
    elif operation == "deduplicate_fuzzy":
        return DataCleaningService.deduplicate_fuzzy(
            df,
            column=params.get("column", ""),
            threshold=float(params.get("threshold", 85.0)),
            keep=params.get("keep", "first"),
        )
    elif operation == "standardize_dates":
        return DataCleaningService.standardize_dates(
            df,
            columns=params.get("columns", []),
            target_format=params.get("target_format", "%Y-%m-%d"),
        )
    elif operation == "standardize_phone_numbers":
        return DataCleaningService.standardize_phone_numbers(
            df,
            columns=params.get("columns", []),
            default_region=params.get("default_region", "US"),
            format_type=params.get("format_type", "E164"),
        )
    elif operation == "split_column":
        return DataCleaningService.split_column(
            df,
            column=params.get("column", ""),
            delimiter=params.get("delimiter", ","),
            new_column_names=params.get("new_column_names"),
            max_splits=params.get("max_splits", -1),
        )
    elif operation == "merge_columns":
        return DataCleaningService.merge_columns(
            df,
            columns=params.get("columns", []),
            new_column_name=params.get("new_column_name", "Merged"),
            separator=params.get("separator", " "),
            drop_originals=params.get("drop_originals", False),
        )
    elif operation == "impute_missing":
        return DataCleaningService.impute_missing_values(
            df,
            columns=params.get("columns", []),
            strategy=params.get("strategy", "constant"),
            fill_value=params.get("fill_value", ""),
        )
    elif operation == "filter_rows":
        return DataCleaningService.filter_and_delete_rows(
            df,
            column=params.get("column", ""),
            operator=params.get("operator", "=="),
            value=params.get("value"),
        )
    else:
        raise AppError(f"Unsupported operation '{operation}'", error_code="INVALID_OPERATION", status_code=400)
