"""
AI Excel Studio — Workbook API Integration Tests.

Tests REST endpoints for workbook creation, retrieval, preview,
sheet management, and project workbook listing.
"""

import pytest
from httpx import AsyncClient

pytestmark = pytest.mark.asyncio


class TestCreateWorkbook:
    """Tests for POST /api/v1/workbooks."""

    async def test_create_workbook_default_sheets(self, client: AsyncClient) -> None:
        response = await client.post("/api/v1/workbooks", json={
            "project_id": 1,
            "name": "Test Workbook",
        })
        assert response.status_code == 201
        data = response.json()
        assert data["name"] == "Test Workbook"
        assert data["format"] == "xlsx"
        assert data["sheet_count"] == 1
        assert "id" in data
        assert "uuid" in data
        assert len(data["versions"]) == 1

    async def test_create_workbook_custom_sheets(self, client: AsyncClient) -> None:
        response = await client.post("/api/v1/workbooks", json={
            "project_id": 1,
            "name": "Multi Sheet",
            "sheet_names": ["Sales", "Expenses", "Summary"],
        })
        assert response.status_code == 201
        data = response.json()
        assert data["sheet_count"] == 3

    async def test_create_workbook_invalid_project(self, client: AsyncClient) -> None:
        response = await client.post("/api/v1/workbooks", json={
            "project_id": 9999,
            "name": "Bad Project",
        })
        assert response.status_code == 404


class TestGetWorkbook:
    """Tests for GET /api/v1/workbooks/{id}."""

    async def test_get_workbook(self, client: AsyncClient) -> None:
        # Create first
        create_resp = await client.post("/api/v1/workbooks", json={
            "project_id": 1,
            "name": "Get Test",
        })
        wb_id = create_resp.json()["id"]

        # Get
        response = await client.get(f"/api/v1/workbooks/{wb_id}")
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == wb_id
        assert data["name"] == "Get Test"

    async def test_get_nonexistent_workbook(self, client: AsyncClient) -> None:
        response = await client.get("/api/v1/workbooks/9999")
        assert response.status_code == 404


class TestWorkbookPreview:
    """Tests for GET /api/v1/workbooks/{id}/preview."""

    async def test_preview_empty_workbook(self, client: AsyncClient) -> None:
        create_resp = await client.post("/api/v1/workbooks", json={
            "project_id": 1,
            "name": "Preview Test",
            "sheet_names": ["Data"],
        })
        wb_id = create_resp.json()["id"]

        response = await client.get(f"/api/v1/workbooks/{wb_id}/preview")
        assert response.status_code == 200
        data = response.json()
        assert data["sheet_name"] == "Data"
        assert data["rows"] == []


class TestSheetManagement:
    """Tests for sheet CRUD endpoints."""

    async def test_list_sheets(self, client: AsyncClient) -> None:
        create_resp = await client.post("/api/v1/workbooks", json={
            "project_id": 1,
            "name": "Sheet Test",
            "sheet_names": ["Sheet1", "Sheet2"],
        })
        wb_id = create_resp.json()["id"]

        response = await client.get(f"/api/v1/workbooks/{wb_id}/sheets")
        assert response.status_code == 200
        sheets = response.json()
        assert len(sheets) == 2
        assert sheets[0]["name"] == "Sheet1"
        assert sheets[1]["name"] == "Sheet2"

    async def test_add_sheet(self, client: AsyncClient) -> None:
        create_resp = await client.post("/api/v1/workbooks", json={
            "project_id": 1,
            "name": "Add Sheet Test",
        })
        wb_id = create_resp.json()["id"]

        response = await client.post(
            f"/api/v1/workbooks/{wb_id}/sheets",
            json={"name": "NewSheet"},
        )
        assert response.status_code == 201
        sheets = response.json()
        names = [s["name"] for s in sheets]
        assert "NewSheet" in names

    async def test_add_duplicate_sheet_fails(self, client: AsyncClient) -> None:
        create_resp = await client.post("/api/v1/workbooks", json={
            "project_id": 1,
            "name": "Dup Sheet Test",
            "sheet_names": ["Data"],
        })
        wb_id = create_resp.json()["id"]

        response = await client.post(
            f"/api/v1/workbooks/{wb_id}/sheets",
            json={"name": "Data"},
        )
        assert response.status_code == 400

    async def test_rename_sheet(self, client: AsyncClient) -> None:
        create_resp = await client.post("/api/v1/workbooks", json={
            "project_id": 1,
            "name": "Rename Test",
            "sheet_names": ["OldName"],
        })
        wb_id = create_resp.json()["id"]

        response = await client.patch(
            f"/api/v1/workbooks/{wb_id}/sheets/OldName",
            json={"new_name": "NewName"},
        )
        assert response.status_code == 200
        sheets = response.json()
        names = [s["name"] for s in sheets]
        assert "NewName" in names
        assert "OldName" not in names

    async def test_delete_sheet(self, client: AsyncClient) -> None:
        create_resp = await client.post("/api/v1/workbooks", json={
            "project_id": 1,
            "name": "Delete Sheet Test",
            "sheet_names": ["Keep", "Remove"],
        })
        wb_id = create_resp.json()["id"]

        response = await client.delete(f"/api/v1/workbooks/{wb_id}/sheets/Remove")
        assert response.status_code == 200
        sheets = response.json()
        names = [s["name"] for s in sheets]
        assert "Keep" in names
        assert "Remove" not in names

    async def test_delete_last_sheet_fails(self, client: AsyncClient) -> None:
        create_resp = await client.post("/api/v1/workbooks", json={
            "project_id": 1,
            "name": "Last Sheet Test",
            "sheet_names": ["OnlySheet"],
        })
        wb_id = create_resp.json()["id"]

        response = await client.delete(f"/api/v1/workbooks/{wb_id}/sheets/OnlySheet")
        assert response.status_code == 400


class TestProjectWorkbooks:
    """Tests for GET /api/v1/workbooks/project/{project_id}."""

    async def test_list_project_workbooks(self, client: AsyncClient) -> None:
        # Create 2 workbooks
        await client.post("/api/v1/workbooks", json={
            "project_id": 1, "name": "WB1",
        })
        await client.post("/api/v1/workbooks", json={
            "project_id": 1, "name": "WB2",
        })

        response = await client.get("/api/v1/workbooks/project/1")
        assert response.status_code == 200
        workbooks = response.json()
        assert len(workbooks) >= 2
        names = [wb["name"] for wb in workbooks]
        assert "WB1" in names
        assert "WB2" in names

    async def test_list_empty_project(self, client: AsyncClient) -> None:
        response = await client.get("/api/v1/workbooks/project/9999")
        assert response.status_code == 200
        assert response.json() == []


class TestDirectOperations:
    """Tests for direct cell and range operation endpoints."""

    async def test_write_cell_value_and_formula(self, client: AsyncClient) -> None:
        create_resp = await client.post("/api/v1/workbooks", json={
            "project_id": 1,
            "name": "Write Test",
            "sheet_names": ["Data"],
        })
        wb_id = create_resp.json()["id"]

        # Write value
        res1 = await client.post(f"/api/v1/workbooks/{wb_id}/cells/write", json={
            "sheet": "Data",
            "row": 1,
            "col": 1,
            "value": "Total Sales",
        })
        assert res1.status_code == 200
        assert res1.json()["success"] is True

        # Write formula
        res2 = await client.post(f"/api/v1/workbooks/{wb_id}/cells/write", json={
            "sheet": "Data",
            "row": 2,
            "col": 1,
            "value": "=SUM(A1:A10)",
        })
        assert res2.status_code == 200
        assert res2.json()["success"] is True

        # Preview to verify
        prev = await client.get(f"/api/v1/workbooks/{wb_id}/preview?sheet=Data")
        assert prev.status_code == 200
        data = prev.json()
        assert data["headers"][0] == "Total Sales"

    async def test_find_replace_api(self, client: AsyncClient) -> None:
        create_resp = await client.post("/api/v1/workbooks", json={
            "project_id": 1,
            "name": "Replace Test",
            "sheet_names": ["Data"],
        })
        wb_id = create_resp.json()["id"]

        await client.post(f"/api/v1/workbooks/{wb_id}/cells/write", json={
            "sheet": "Data", "row": 1, "col": 1, "value": "Hello World",
        })

        res = await client.post(f"/api/v1/workbooks/{wb_id}/operations/find-replace", json={
            "sheet": "Data",
            "find_val": "World",
            "replace_val": "Studio",
            "match_case": False,
        })
        assert res.status_code == 200
        assert res.json()["replacements"] == 1

    async def test_format_and_header_style_api(self, client: AsyncClient) -> None:
        create_resp = await client.post("/api/v1/workbooks", json={
            "project_id": 1,
            "name": "Format Test",
            "sheet_names": ["Data"],
        })
        wb_id = create_resp.json()["id"]

        # Apply header style
        res1 = await client.post(f"/api/v1/workbooks/{wb_id}/operations/header-style", json={
            "sheet": "Data",
            "style_name": "blue_fill",
        })
        assert res1.status_code == 200

        # Apply format range
        res2 = await client.post(f"/api/v1/workbooks/{wb_id}/operations/format", json={
            "sheet": "Data",
            "start_row": 1,
            "start_col": 1,
            "end_row": 1,
            "end_col": 3,
            "format_dict": {"font_bold": True, "alignment": "center"},
        })
        assert res2.status_code == 200

        # Autofit
        res3 = await client.post(f"/api/v1/workbooks/{wb_id}/operations/autofit?sheet=Data")
        assert res3.status_code == 200

