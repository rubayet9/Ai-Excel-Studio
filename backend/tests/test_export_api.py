"""
AI Excel Studio — Integration Tests for Export & Download API Routes.
"""

from __future__ import annotations

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
class TestExportAPI:
    """Integration test suite for /workbooks/{id}/export and /exports/{id}/download."""

    async def _create_test_workbook(self, client: AsyncClient) -> int:
        wb_resp = await client.post(
            "/api/v1/workbooks",
            json={"project_id": 1, "name": "Annual_Report", "sheet_names": ["Summary"]},
        )
        assert wb_resp.status_code == 201
        return wb_resp.json()["id"]

    async def test_export_to_csv(self, client: AsyncClient) -> None:
        wb_id = await self._create_test_workbook(client)
        resp = await client.post(
            f"/api/v1/workbooks/{wb_id}/export",
            json={"format": "csv", "sheet_name": "Summary"},
        )
        assert resp.status_code == 201
        data = resp.json()
        assert data["success"] is True
        assert data["format"] == "csv"
        assert "download_url" in data
        assert data["size_bytes"] >= 0

        # Test download
        dl_resp = await client.get(data["download_url"])
        assert dl_resp.status_code == 200
        assert "text/csv" in dl_resp.headers["content-type"]

    async def test_export_to_json(self, client: AsyncClient) -> None:
        wb_id = await self._create_test_workbook(client)
        resp = await client.post(
            f"/api/v1/workbooks/{wb_id}/export",
            json={"format": "json", "sheet_name": "Summary"},
        )
        assert resp.status_code == 201
        data = resp.json()
        assert data["format"] == "json"

        dl_resp = await client.get(data["download_url"])
        assert dl_resp.status_code == 200
        assert "application/json" in dl_resp.headers["content-type"]

    async def test_export_to_pdf(self, client: AsyncClient) -> None:
        wb_id = await self._create_test_workbook(client)
        resp = await client.post(
            f"/api/v1/workbooks/{wb_id}/export",
            json={"format": "pdf", "sheet_name": "Summary", "title": "Annual Executive Report"},
        )
        assert resp.status_code == 201
        data = resp.json()
        assert data["format"] == "pdf"

        dl_resp = await client.get(data["download_url"])
        assert dl_resp.status_code == 200
        assert "application/pdf" in dl_resp.headers["content-type"]

    async def test_export_to_html(self, client: AsyncClient) -> None:
        wb_id = await self._create_test_workbook(client)
        resp = await client.post(
            f"/api/v1/workbooks/{wb_id}/export",
            json={"format": "html", "sheet_name": "Summary", "title": "Interactive Sheet"},
        )
        assert resp.status_code == 201
        data = resp.json()
        assert data["format"] == "html"

        dl_resp = await client.get(data["download_url"])
        assert dl_resp.status_code == 200
        assert "text/html" in dl_resp.headers["content-type"]

    async def test_direct_workbook_download(self, client: AsyncClient) -> None:
        wb_id = await self._create_test_workbook(client)
        resp = await client.get(f"/api/v1/workbooks/{wb_id}/download")
        assert resp.status_code == 200
        assert "spreadsheetml" in resp.headers["content-type"]
