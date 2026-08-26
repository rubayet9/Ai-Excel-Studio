"""
AI Excel Studio — Workbook Pydantic Schemas.
"""

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class WorkbookBase(BaseModel):
    """Base workbook schema."""

    name: str = Field(min_length=1, max_length=255)
    format: str = "xlsx"
    sheet_count: int = 1
    metadata_json: dict[str, Any] | None = None


class WorkbookCreate(WorkbookBase):
    """Schema for creating a workbook (DB record from existing file)."""

    project_id: int
    file_id: int


class WorkbookCreateRequest(BaseModel):
    """Schema for creating a brand-new workbook via API."""

    project_id: int
    name: str = Field(min_length=1, max_length=255)
    sheet_names: list[str] | None = None


class WorkbookVersionRead(BaseModel):
    """Schema for reading workbook version snapshot."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    uuid: str
    workbook_id: int
    version_number: int
    parent_version_id: int | None = None
    operation_id: str | None = None
    file_id: int
    change_summary: str | None = None
    created_at: datetime


class WorkbookRead(WorkbookBase):
    """Schema for returning workbook details."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    uuid: str
    project_id: int
    file_id: int
    created_at: datetime
    updated_at: datetime
    versions: list[WorkbookVersionRead] = []


# ---------------------------------------------------------------------------
# Sheet-level schemas
# ---------------------------------------------------------------------------


class SheetInfo(BaseModel):
    """Summary info about a single sheet."""

    name: str
    row_count: int = 0
    col_count: int = 0


class WorkbookInfo(BaseModel):
    """Full metadata about a workbook file."""

    file_name: str
    format: str
    sheets: list[SheetInfo] = []
    named_ranges: list[str] = []


class CellValue(BaseModel):
    """Value, type and format of a single cell."""

    value: Any = None
    data_type: str = "empty"
    format: str = "General"


class SheetPreview(BaseModel):
    """Paginated preview of sheet data for the UI."""

    sheet_name: str
    headers: list[Any] = []
    rows: list[list[Any]] = []
    total_rows: int = 0
    total_cols: int = 0
    page: int = 1
    page_size: int = 100


class SheetAddRequest(BaseModel):
    """Request to add a new sheet."""

    name: str = Field(min_length=1, max_length=255)
    position: int | None = None


class SheetRenameRequest(BaseModel):
    """Request to rename a sheet."""

    new_name: str = Field(min_length=1, max_length=255)


# ---------------------------------------------------------------------------
# Operation request schemas
# ---------------------------------------------------------------------------


class CellWriteRequest(BaseModel):
    """Request to write value to a single cell."""

    sheet: str
    row: int = Field(ge=1)
    col: int = Field(ge=1)
    value: Any = None
    number_format: str | None = None


class SortRangeRequest(BaseModel):
    """Request to sort a rectangular range by column."""

    sheet: str
    start_row: int = Field(ge=1)
    end_row: int = Field(ge=1)
    start_col: int = Field(ge=1)
    end_col: int = Field(ge=1)
    sort_col: int = Field(ge=1)
    order: str = "asc"


class DeduplicateRequest(BaseModel):
    """Request to remove duplicate rows."""

    sheet: str
    columns: list[int] | None = None
    keep: str = "first"


class FindReplaceRequest(BaseModel):
    """Request to find and replace text."""

    sheet: str
    find_val: str
    replace_val: str
    match_case: bool = False


class FormatRangeRequest(BaseModel):
    """Request to format a range of cells."""

    sheet: str
    start_row: int = Field(ge=1)
    start_col: int = Field(ge=1)
    end_row: int = Field(ge=1)
    end_col: int = Field(ge=1)
    format_dict: dict[str, Any]


class HeaderStyleRequest(BaseModel):
    """Request to apply a header style preset."""

    sheet: str
    style_name: str = "default"

