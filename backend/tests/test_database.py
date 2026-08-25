"""
AI Excel Studio — Database Models & Repositories Unit Tests.
"""

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.application.services.workspace_service import WorkspaceService
from app.infrastructure.database.models.user import User
from app.infrastructure.database.repositories.file_repo import (
    FileRepository,
    WorkbookRepository,
)
from app.infrastructure.database.repositories.job_repo import JobRepository
from app.infrastructure.database.repositories.project_repo import (
    ProjectRepository,
    WorkspaceRepository,
)
from app.infrastructure.database.repositories.settings_repo import (
    APICredentialRepository,
    SettingsRepository,
)


@pytest.mark.asyncio
async def test_user_creation_and_retrieval(test_db_session: AsyncSession) -> None:
    """Test creating and querying a User model."""
    user = User(display_name="Test User", email="test@example.com")
    test_db_session.add(user)
    await test_db_session.commit()

    assert user.id is not None
    assert len(user.uuid) == 36
    assert user.display_name == "Test User"
    assert user.created_at is not None


@pytest.mark.asyncio
async def test_workspace_and_project_repositories(test_db_session: AsyncSession) -> None:
    """Test Workspace and Project repository CRUD operations and relations."""
    ws_repo = WorkspaceRepository(test_db_session)
    proj_repo = ProjectRepository(test_db_session)

    # Create workspace
    workspace = await ws_repo.create(
        name="Automation Workspace",
        description="Testing workspaces",
        path="/test/path",
    )
    assert workspace.id is not None
    assert workspace.name == "Automation Workspace"

    # Create project in workspace
    project = await proj_repo.create(
        workspace_id=workspace.id,
        name="Sales Cleanup Project",
        description="Clean Q3 spreadsheet",
    )
    assert project.id is not None
    assert project.workspace_id == workspace.id

    # List projects in workspace
    projects = await proj_repo.list_by_workspace(workspace.id)
    assert len(projects) == 1
    assert projects[0].name == "Sales Cleanup Project"


@pytest.mark.asyncio
async def test_file_and_workbook_versioning(test_db_session: AsyncSession) -> None:
    """Test File creation, Workbook tracking, and immutable Version history."""
    ws_repo = WorkspaceRepository(test_db_session)
    proj_repo = ProjectRepository(test_db_session)
    file_repo = FileRepository(test_db_session)
    wb_repo = WorkbookRepository(test_db_session)

    workspace = await ws_repo.create(name="WS", path="/test")
    project = await proj_repo.create(workspace_id=workspace.id, name="PRJ")

    # Create file record
    file_record = await file_repo.create(
        project_id=project.id,
        original_name="customers.xlsx",
        stored_name="customers_hash.xlsx",
        mime_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        size_bytes=1024,
        sha256="a" * 64,
        source_type="upload",
        path="/test/customers_hash.xlsx",
    )
    assert file_record.id is not None

    # Create workbook pointing to file
    workbook = await wb_repo.create(
        project_id=project.id,
        file_id=file_record.id,
        name="Customers",
        format="xlsx",
        sheet_count=2,
    )
    assert workbook.id is not None

    # Create version snapshots (v1 original, v2 cleaned)
    v1 = await wb_repo.create_version(
        workbook_id=workbook.id,
        file_id=file_record.id,
        version_number=1,
        change_summary="Original uploaded file",
    )
    assert v1.version_number == 1

    v2 = await wb_repo.create_version(
        workbook_id=workbook.id,
        file_id=file_record.id,
        version_number=2,
        parent_version_id=v1.id,
        operation_id="job-123",
        change_summary="Removed 45 duplicate rows",
    )
    assert v2.version_number == 2
    assert v2.parent_version_id == v1.id

    # Verify latest version
    latest = await wb_repo.get_latest_version(workbook.id)
    assert latest is not None
    assert latest.version_number == 2
    assert latest.change_summary == "Removed 45 duplicate rows"


@pytest.mark.asyncio
async def test_job_and_step_lifecycle(test_db_session: AsyncSession) -> None:
    """Test AI Job lifecycle management, status transitions, and step progress."""
    ws_repo = WorkspaceRepository(test_db_session)
    proj_repo = ProjectRepository(test_db_session)
    job_repo = JobRepository(test_db_session)

    workspace = await ws_repo.create(name="WS", path="/test")
    project = await proj_repo.create(workspace_id=workspace.id, name="PRJ")

    # Create Job
    job = await job_repo.create(
        project_id=project.id,
        job_type="spreadsheet_automation",
        status="planning",
        user_prompt="Remove duplicate phone numbers and sort by name",
    )
    assert job.id is not None
    assert job.status == "planning"

    # Add steps
    step1 = await job_repo.add_step(
        job_id=job.id,
        sequence=1,
        tool_name="remove_duplicates",
        description="Remove duplicate phone numbers",
        input_json={"columns": ["phone"]},
    )
    assert step1.sequence == 1
    assert step1.tool_name == "remove_duplicates"

    step2 = await job_repo.add_step(
        job_id=job.id,
        sequence=2,
        tool_name="sort_rows",
        description="Sort by name ascending",
        input_json={"column": "name", "direction": "asc"},
    )
    assert step2.sequence == 2

    # Update job to running then completed
    updated_running = await job_repo.update_status(job.id, status="running", progress=50.0)
    assert updated_running is not None
    assert updated_running.status == "running"
    assert updated_running.started_at is not None

    updated_done = await job_repo.update_status(
        job.id,
        status="completed",
        progress=100.0,
        result_json={"rows_affected": 42},
    )
    assert updated_done is not None
    assert updated_done.status == "completed"
    assert updated_done.finished_at is not None


@pytest.mark.asyncio
async def test_settings_and_credentials_repositories(test_db_session: AsyncSession) -> None:
    """Test settings key-value persistence and encrypted API credentials."""
    settings_repo = SettingsRepository(test_db_session)
    cred_repo = APICredentialRepository(test_db_session)

    # Set and get setting
    await settings_repo.set("theme", "dark")
    val = await settings_repo.get("theme")
    assert val == "dark"

    # Overwrite setting
    await settings_repo.set("theme", "system")
    val2 = await settings_repo.get("theme")
    assert val2 == "system"

    # Set and get API credential
    cred = await cred_repo.set_credential(
        provider="gemini",
        key_name="Gemini API Key",
        encrypted_value="enc_token_xyz_123",
        metadata_json={"model": "gemini-2.0-flash"},
    )
    assert cred.id is not None
    assert cred.provider == "gemini"

    fetched = await cred_repo.get_by_provider("gemini")
    assert fetched is not None
    assert fetched.encrypted_value == "enc_token_xyz_123"


@pytest.mark.asyncio
async def test_workspace_bootstrap_service(test_db_session: AsyncSession) -> None:
    """Test initial workspace, user, and project bootstrapping service."""
    workspace, project = await WorkspaceService.get_or_create_default_workspace(test_db_session)

    assert workspace.id is not None
    assert workspace.name == "Default Workspace"
    assert project.id is not None
    assert project.workspace_id == workspace.id

    # Running a second time should be idempotent (not create duplicates)
    ws2, proj2 = await WorkspaceService.get_or_create_default_workspace(test_db_session)
    assert ws2.id == workspace.id
    assert proj2.id == project.id
