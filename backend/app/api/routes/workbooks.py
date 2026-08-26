"""
AI Excel Studio — Workbooks API Routes.

REST endpoints for workbook lifecycle, sheet management, and data preview.
"""

from pathlib import Path
from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_db_session
from app.application.services.excel_service import ExcelService
from app.core.constants import SourceType
from app.core.exceptions import WorkbookCorruptError, WorkbookError
from app.domain.excel_enums import (
    DuplicateKeep,
    HeaderStyle,
    SortOrder,
)
from app.infrastructure.database.repositories.file_repo import (
    FileRepository,
    WorkbookRepository,
)
from app.infrastructure.database.repositories.project_repo import ProjectRepository
from app.infrastructure.filesystem.file_service import FileService
from app.infrastructure.filesystem.path_service import PathService
from app.schemas.workbook import (
    CellWriteRequest,
    DeduplicateRequest,
    FindReplaceRequest,
    FormatRangeRequest,
    HeaderStyleRequest,
    SheetAddRequest,
    SheetInfo,
    SheetPreview,
    SheetRenameRequest,
    SortRangeRequest,
    WorkbookCreateRequest,
    WorkbookInfo,
    WorkbookRead,
)

router = APIRouter()


@router.post(
    "/workbooks",
    response_model=WorkbookRead,
    status_code=status.HTTP_201_CREATED,
)
async def create_workbook(
    request: WorkbookCreateRequest,
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> WorkbookRead:
    """
    Create a brand-new .xlsx workbook in a project.

    1. Validates the project exists
    2. Creates the physical .xlsx file in the project's working directory
    3. Creates a File DB record with SHA-256
    4. Creates a Workbook DB record + initial version snapshot
    """
    proj_repo = ProjectRepository(session)
    project = await proj_repo.get_by_id(request.project_id)
    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Project with ID {request.project_id} not found.",
        )

    # Create physical Excel file
    working_dir = PathService.get_project_working_dir(project.uuid)
    file_name = request.name if request.name.endswith(".xlsx") else f"{request.name}.xlsx"
    file_path = working_dir / file_name

    try:
        ExcelService.create_workbook(file_path, request.sheet_names)
    except WorkbookError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc

    # Save as a File record
    file_bytes = file_path.read_bytes()
    file_record = await FileService.save_generated_file(
        session=session,
        project=project,
        filename=file_name,
        file_bytes=file_bytes,
        source_type=SourceType.GENERATED,
    )

    # Create Workbook record
    sheet_names = request.sheet_names or ["Sheet"]
    wb_repo = WorkbookRepository(session)
    workbook = await wb_repo.create(
        project_id=project.id,
        file_id=file_record.id,
        name=request.name,
        format="xlsx",
        sheet_count=len(sheet_names),
    )

    # Create initial version snapshot
    await wb_repo.create_version(
        workbook_id=workbook.id,
        file_id=file_record.id,
        version_number=1,
        change_summary="Initial workbook creation",
    )
    await session.commit()

    # Reload with versions for response
    workbook = await wb_repo.get_with_versions(workbook.id)
    return WorkbookRead.model_validate(workbook)


@router.get("/workbooks/{workbook_id}", response_model=WorkbookRead)
async def get_workbook(
    workbook_id: int,
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> WorkbookRead:
    """Get workbook metadata and version history."""
    wb_repo = WorkbookRepository(session)
    workbook = await wb_repo.get_with_versions(workbook_id)
    if not workbook:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Workbook with ID {workbook_id} not found.",
        )
    return WorkbookRead.model_validate(workbook)


@router.get("/workbooks/{workbook_id}/info", response_model=WorkbookInfo)
async def get_workbook_info(
    workbook_id: int,
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> WorkbookInfo:
    """Get detailed file-level info (sheets, row/col counts, named ranges)."""
    file_path = await _resolve_workbook_path(workbook_id, session)
    try:
        info = ExcelService.get_workbook_info(file_path)
    except (WorkbookError, WorkbookCorruptError) as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc

    return WorkbookInfo(
        file_name=info["file_name"],
        format=info["format"],
        sheets=[SheetInfo(**s) for s in info["sheets"]],
        named_ranges=[str(nr) for nr in info.get("named_ranges", [])],
    )


@router.get("/workbooks/{workbook_id}/preview", response_model=SheetPreview)
async def preview_workbook(
    workbook_id: int,
    session: Annotated[AsyncSession, Depends(get_db_session)],
    sheet: str | None = None,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=500)] = 100,
) -> SheetPreview:
    """Paginated preview of sheet data for the UI."""
    file_path = await _resolve_workbook_path(workbook_id, session)
    try:
        preview = ExcelService.get_preview(file_path, sheet, page=page, page_size=page_size)
    except WorkbookError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc

    return SheetPreview(**preview)


@router.get("/workbooks/{workbook_id}/sheets", response_model=list[SheetInfo])
async def list_sheets(
    workbook_id: int,
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> list[SheetInfo]:
    """List all sheets in a workbook."""
    file_path = await _resolve_workbook_path(workbook_id, session)
    sheets = ExcelService.list_sheets(file_path)
    return [SheetInfo(**s) for s in sheets]


@router.post(
    "/workbooks/{workbook_id}/sheets",
    response_model=list[SheetInfo],
    status_code=status.HTTP_201_CREATED,
)
async def add_sheet(
    workbook_id: int,
    request: SheetAddRequest,
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> list[SheetInfo]:
    """Add a new sheet to a workbook."""
    file_path = await _resolve_workbook_path(workbook_id, session)
    try:
        wb = ExcelService.open_workbook(file_path)
        ExcelService.add_sheet(wb, request.name, request.position)
        ExcelService.save_workbook(wb, file_path)
    except WorkbookError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc

    # Update sheet_count in DB
    wb_repo = WorkbookRepository(session)
    workbook = await wb_repo.get_by_id(workbook_id)
    if workbook:
        await wb_repo.update(workbook, sheet_count=len(wb.sheetnames))
        await session.commit()

    sheets = ExcelService.list_sheets(file_path)
    return [SheetInfo(**s) for s in sheets]


@router.patch("/workbooks/{workbook_id}/sheets/{sheet_name}", response_model=list[SheetInfo])
async def rename_sheet(
    workbook_id: int,
    sheet_name: str,
    request: SheetRenameRequest,
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> list[SheetInfo]:
    """Rename a sheet in a workbook."""
    file_path = await _resolve_workbook_path(workbook_id, session)
    try:
        wb = ExcelService.open_workbook(file_path)
        ExcelService.rename_sheet(wb, sheet_name, request.new_name)
        ExcelService.save_workbook(wb, file_path)
    except WorkbookError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc

    sheets = ExcelService.list_sheets(file_path)
    return [SheetInfo(**s) for s in sheets]


@router.delete(
    "/workbooks/{workbook_id}/sheets/{sheet_name}",
    response_model=list[SheetInfo],
)
async def delete_sheet(
    workbook_id: int,
    sheet_name: str,
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> list[SheetInfo]:
    """Delete a sheet from a workbook."""
    file_path = await _resolve_workbook_path(workbook_id, session)
    try:
        wb = ExcelService.open_workbook(file_path)
        ExcelService.delete_sheet(wb, name=sheet_name)
        ExcelService.save_workbook(wb, file_path)
    except WorkbookError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc

    # Update sheet_count in DB
    wb_repo = WorkbookRepository(session)
    workbook = await wb_repo.get_by_id(workbook_id)
    if workbook:
        sheets = ExcelService.list_sheets(file_path)
        await wb_repo.update(workbook, sheet_count=len(sheets))
        await session.commit()

    sheets = ExcelService.list_sheets(file_path)
    return [SheetInfo(**s) for s in sheets]


@router.get("/workbooks/project/{project_id}", response_model=list[WorkbookRead])
async def list_project_workbooks(
    project_id: int,
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> list[WorkbookRead]:
    """List all workbooks in a project."""
    from sqlalchemy import select
    from sqlalchemy.orm import selectinload

    from app.infrastructure.database.models.workbook import Workbook

    result = await session.execute(
        select(Workbook)
        .options(selectinload(Workbook.versions), selectinload(Workbook.file))
        .where(Workbook.project_id == project_id)
        .order_by(Workbook.created_at.desc())
    )
    workbooks = result.scalars().all()
    return [WorkbookRead.model_validate(wb) for wb in workbooks]


# ---------------------------------------------------------------------------
# Direct Cell & Range Operations (Interactive Spreadsheet UI)
# ---------------------------------------------------------------------------


@router.post("/workbooks/{workbook_id}/cells/write", response_model=dict[str, Any])
async def write_cell(
    workbook_id: int,
    request: CellWriteRequest,
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> dict[str, Any]:
    """Write a value to a cell in a workbook sheet."""
    file_path = await _resolve_workbook_path(workbook_id, session)
    try:
        wb = ExcelService.open_workbook(file_path)
        # Check if value is a formula
        val_str = str(request.value) if request.value is not None else ""
        if val_str.startswith("="):
            ExcelService.set_formula(wb, request.sheet, request.row, request.col, val_str)
        else:
            ExcelService.write_cell(
                wb, request.sheet, request.row, request.col, request.value, request.number_format
            )
        ExcelService.save_workbook(wb, file_path)
    except WorkbookError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc

    return {"success": True, "row": request.row, "col": request.col, "value": request.value}


@router.post("/workbooks/{workbook_id}/operations/sort", response_model=dict[str, Any])
async def sort_range(
    workbook_id: int,
    request: SortRangeRequest,
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> dict[str, Any]:
    """Sort a range of rows in a workbook sheet."""
    file_path = await _resolve_workbook_path(workbook_id, session)
    try:
        wb = ExcelService.open_workbook(file_path)
        ExcelService.sort_range(
            wb,
            request.sheet,
            request.start_row,
            request.end_row,
            request.start_col,
            request.end_col,
            request.sort_col,
            SortOrder(request.order),
        )
        ExcelService.save_workbook(wb, file_path)
    except (WorkbookError, ValueError) as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc

    return {"success": True, "order": request.order}


@router.post("/workbooks/{workbook_id}/operations/deduplicate", response_model=dict[str, Any])
async def deduplicate(
    workbook_id: int,
    request: DeduplicateRequest,
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> dict[str, Any]:
    """Remove duplicate rows from a sheet."""
    file_path = await _resolve_workbook_path(workbook_id, session)
    try:
        wb = ExcelService.open_workbook(file_path)
        removed = ExcelService.deduplicate(
            wb,
            request.sheet,
            request.columns,
            DuplicateKeep(request.keep),
        )
        ExcelService.save_workbook(wb, file_path)
    except (WorkbookError, ValueError) as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc

    return {"success": True, "rows_removed": removed}


@router.post("/workbooks/{workbook_id}/operations/find-replace", response_model=dict[str, Any])
async def find_replace(
    workbook_id: int,
    request: FindReplaceRequest,
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> dict[str, Any]:
    """Find and replace text across cells in a sheet."""
    file_path = await _resolve_workbook_path(workbook_id, session)
    try:
        wb = ExcelService.open_workbook(file_path)
        count = ExcelService.find_replace(
            wb,
            request.sheet,
            request.find_val,
            request.replace_val,
            match_case=request.match_case,
        )
        ExcelService.save_workbook(wb, file_path)
    except WorkbookError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc

    return {"success": True, "replacements": count}


@router.post("/workbooks/{workbook_id}/operations/format", response_model=dict[str, Any])
async def format_range(
    workbook_id: int,
    request: FormatRangeRequest,
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> dict[str, Any]:
    """Apply styling or number format to a range."""
    file_path = await _resolve_workbook_path(workbook_id, session)
    try:
        wb = ExcelService.open_workbook(file_path)
        ExcelService.set_cell_format(
            wb,
            request.sheet,
            request.start_row,
            request.start_col,
            request.end_row,
            request.end_col,
            request.format_dict,
        )
        ExcelService.save_workbook(wb, file_path)
    except WorkbookError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc

    return {"success": True}


@router.post("/workbooks/{workbook_id}/operations/header-style", response_model=dict[str, Any])
async def apply_header_style(
    workbook_id: int,
    request: HeaderStyleRequest,
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> dict[str, Any]:
    """Apply a preset header style to a sheet."""
    file_path = await _resolve_workbook_path(workbook_id, session)
    try:
        wb = ExcelService.open_workbook(file_path)
        ExcelService.apply_header_style(wb, request.sheet, HeaderStyle(request.style_name))
        ExcelService.save_workbook(wb, file_path)
    except (WorkbookError, ValueError) as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc

    return {"success": True, "style_name": request.style_name}


@router.post("/workbooks/{workbook_id}/operations/autofit", response_model=dict[str, Any])
async def autofit_columns(
    workbook_id: int,
    sheet: str,
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> dict[str, Any]:
    """Auto-fit column widths in a sheet."""
    file_path = await _resolve_workbook_path(workbook_id, session)
    try:
        wb = ExcelService.open_workbook(file_path)
        ExcelService.auto_fit_columns(wb, sheet)
        ExcelService.save_workbook(wb, file_path)
    except WorkbookError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc

    return {"success": True}



# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


async def _resolve_workbook_path(
    workbook_id: int,
    session: AsyncSession,
) -> Path:
    """
    Resolve the physical file path for a workbook from its DB record.

    Raises HTTPException 404 if workbook or file not found.
    """
    wb_repo = WorkbookRepository(session)
    workbook = await wb_repo.get_with_versions(workbook_id)
    if not workbook:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Workbook with ID {workbook_id} not found.",
        )

    file_repo = FileRepository(session)
    file_record = await file_repo.get_by_id(workbook.file_id)
    if not file_record:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"File record for workbook {workbook_id} not found.",
        )

    file_path = Path(file_record.path).resolve()
    if not file_path.exists():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Physical file '{file_record.original_name}' not found on disk.",
        )

    return file_path
