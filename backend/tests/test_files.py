"""
AI Excel Studio — Filesystem, Path Security, and FileService Unit Tests.
"""

import time
from pathlib import Path

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import (
    FileTooLargeError,
    FileValidationError,
    PathTraversalError,
)
from app.infrastructure.database.repositories.project_repo import (
    ProjectRepository,
    WorkspaceRepository,
)
from app.infrastructure.filesystem.cleanup_service import CleanupService
from app.infrastructure.filesystem.file_service import FileService
from app.infrastructure.filesystem.path_service import PathService


def test_path_service_safe_resolution(tmp_path: Path) -> None:
    """PathService should resolve paths within base_dir and reject escaping paths."""
    base = tmp_path / "workspace"
    base.mkdir()

    # Valid subpath
    resolved = PathService.resolve_safe_path(base, "project_1/file.xlsx")
    assert resolved == (base / "project_1" / "file.xlsx").resolve()

    # Directory traversal with ../
    with pytest.raises(PathTraversalError):
        PathService.resolve_safe_path(base, "../escaping_dir/file.xlsx")

    with pytest.raises(PathTraversalError):
        PathService.resolve_safe_path(base, "sub/../../escaping.xlsx")


def test_file_validation_and_sanitization() -> None:
    """FileService should sanitize names and enforce extension/size rules."""
    # Clean filename
    clean_name, mime = FileService.validate_file("my sheet (1).xlsx", 1024)
    assert clean_name == "my_sheet__1_.xlsx"
    assert "openxmlformats" in mime

    # Disallowed extension (e.g. .exe, .sh)
    with pytest.raises(FileValidationError):
        FileService.validate_file("malicious.exe", 1024)

    with pytest.raises(FileValidationError):
        FileService.validate_file("script.sh", 1024)

    # Oversized file
    huge_size = 600 * 1024 * 1024  # 600 MB (default max is 500 MB)
    with pytest.raises(FileTooLargeError):
        FileService.validate_file("huge.xlsx", huge_size)


@pytest.mark.asyncio
async def test_file_upload_and_working_copy(test_db_session: AsyncSession, tmp_path: Path) -> None:
    """Test saving upload, SHA-256 integrity check, and working copy preservation."""
    ws_repo = WorkspaceRepository(test_db_session)
    proj_repo = ProjectRepository(test_db_session)

    workspace = await ws_repo.create(name="WS", path=str(tmp_path))
    project = await proj_repo.create(workspace_id=workspace.id, name="Test Project")

    # Sample file bytes
    sample_content = b"header1,header2\nvalue1,value2\n"
    expected_hash = FileService.compute_sha256(sample_content)

    # Save uploaded file
    file_record = await FileService.save_upload(
        session=test_db_session,
        project=project,
        original_filename="sample_data.csv",
        file_bytes=sample_content,
        mime_type="text/csv",
    )

    assert file_record.id is not None
    assert file_record.sha256 == expected_hash
    assert file_record.source_type == "upload"
    assert Path(file_record.path).exists()
    assert Path(file_record.path).read_bytes() == sample_content

    # Create working copy
    working_copy = await FileService.create_working_copy(
        session=test_db_session,
        source_file=file_record,
        project=project,
        label="cleaned_version",
    )

    assert working_copy.id != file_record.id
    assert working_copy.source_type == "generated"
    assert working_copy.sha256 == expected_hash
    assert Path(working_copy.path).exists()
    assert Path(working_copy.path).resolve() != Path(file_record.path).resolve()

    # Original file is preserved untouched
    assert Path(file_record.path).exists()
    assert Path(file_record.path).read_bytes() == sample_content


def test_cleanup_service_ttl(tmp_path: Path) -> None:
    """CleanupService should prune files older than TTL while preserving fresh files."""
    temp_dir = tmp_path / "temp"
    temp_dir.mkdir()

    # Create an old file
    old_file = temp_dir / "old_ocr_temp.png"
    old_file.write_text("old content")

    # Create a fresh file
    fresh_file = temp_dir / "fresh_temp.xlsx"
    fresh_file.write_text("fresh content")

    # Manually set mtime of old_file to 2 days ago
    two_days_ago = time.time() - (2 * 86400)
    import os
    os.utime(old_file, (two_days_ago, two_days_ago))

    # Run cleanup with 24-hour TTL (86400 seconds)
    deleted_count = CleanupService.cleanup_directory(temp_dir, max_age_seconds=86400)

    assert deleted_count == 1
    assert not old_file.exists()
    assert fresh_file.exists()
