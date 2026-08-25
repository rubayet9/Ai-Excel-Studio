"""
AI Excel Studio — Projects and Files REST API Integration Tests.
"""

import io

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_projects_crud_api(client: AsyncClient) -> None:
    """Test creating, listing, viewing, updating, and deleting projects via REST API."""
    # 1. Create a new project
    create_resp = await client.post(
        "/api/v1/projects",
        json={"name": "Invoice Automation", "description": "Process weekly invoices"},
    )
    assert create_resp.status_code == 201
    created_data = create_resp.json()
    project_id = created_data["id"]
    assert created_data["name"] == "Invoice Automation"
    assert created_data["description"] == "Process weekly invoices"
    assert "uuid" in created_data

    # 2. List projects
    list_resp = await client.get("/api/v1/projects")
    assert list_resp.status_code == 200
    projects = list_resp.json()
    assert any(p["id"] == project_id for p in projects)

    # 3. Get single project
    get_resp = await client.get(f"/api/v1/projects/{project_id}")
    assert get_resp.status_code == 200
    assert get_resp.json()["name"] == "Invoice Automation"

    # 4. Patch project
    patch_resp = await client.patch(
        f"/api/v1/projects/{project_id}",
        json={"name": "Invoice Automation Updated", "description": "Updated description"},
    )
    assert patch_resp.status_code == 200
    assert patch_resp.json()["name"] == "Invoice Automation Updated"

    # 5. Delete project
    del_resp = await client.delete(f"/api/v1/projects/{project_id}")
    assert del_resp.status_code == 204

    # 6. Verify 404 after deletion
    get_again = await client.get(f"/api/v1/projects/{project_id}")
    assert get_again.status_code == 404


@pytest.mark.asyncio
async def test_files_upload_and_download_api(client: AsyncClient) -> None:
    """Test file multipart upload, metadata retrieval, and download stream."""
    # Create project first
    proj_resp = await client.post(
        "/api/v1/projects",
        json={"name": "File Upload Test Project"},
    )
    project_id = proj_resp.json()["id"]

    # Prepare sample file payload
    file_bytes = b"customer,phone,district\nJohn,01711223344,Dhaka\n"
    files_payload = {
        "file": ("customers.csv", io.BytesIO(file_bytes), "text/csv"),
    }
    data_payload = {
        "project_id": str(project_id),
    }

    # Upload file
    upload_resp = await client.post(
        "/api/v1/files/upload",
        data=data_payload,
        files=files_payload,
    )
    assert upload_resp.status_code == 201
    file_data = upload_resp.json()
    file_id = file_data["id"]
    assert file_data["original_name"] == "customers.csv"
    assert file_data["project_id"] == project_id
    assert "sha256" in file_data

    # Get file metadata
    meta_resp = await client.get(f"/api/v1/files/{file_id}")
    assert meta_resp.status_code == 200
    assert meta_resp.json()["id"] == file_id

    # List project files
    list_files_resp = await client.get(f"/api/v1/files/project/{project_id}")
    assert list_files_resp.status_code == 200
    assert len(list_files_resp.json()) == 1

    # Download file
    download_resp = await client.get(f"/api/v1/files/{file_id}/download")
    assert download_resp.status_code == 200
    assert download_resp.content == file_bytes

    # Delete file
    del_file_resp = await client.delete(f"/api/v1/files/{file_id}")
    assert del_file_resp.status_code == 204

    # Verify download fails with 404 after deletion
    del_check = await client.get(f"/api/v1/files/{file_id}")
    assert del_check.status_code == 404
