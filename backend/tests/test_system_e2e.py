"""
AI Excel Studio — Comprehensive End-to-End System Integration Tests.

Validates the full application lifecycle across all subsystems:
Diagnostics, Projects, Workbooks, Templates, Cleaning, Places, Multi-Format Export & Streaming.
"""

from __future__ import annotations

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
class TestSystemEndToEnd:
    """Full lifecycle E2E test suite."""

    async def test_system_health_diagnostics(self, client: AsyncClient) -> None:
        """Verify system health, database connectivity, and registered tools."""
        resp = await client.get("/api/v1/diagnostics/system-health")
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "healthy"
        assert data["database"]["status"] == "healthy"
        assert data["tool_security"]["total_registered_tools"] >= 20
        assert data["tool_security"]["arbitrary_execution_allowed"] is False
        assert "storage" in data
        assert "runtime" in data

    async def test_full_enterprise_lifecycle_pipeline(self, client: AsyncClient) -> None:
        """
        Execute full real-world enterprise pipeline:
        1. Create Project
        2. Instantiate Template (P&L)
        3. Clean data in sheet
        4. Append Google Places leads
        5. Export to CSV, JSON, HTML, PDF
        6. Stream & verify all downloads
        """
        # 1. Create Project
        proj_resp = await client.post(
            "/api/v1/projects",
            json={"name": "Q3 Enterprise Strategy", "description": "End-to-End Strategy Analysis"},
        )
        assert proj_resp.status_code == 201
        proj_id = proj_resp.json()["id"]

        # 2. Instantiate Financial P&L Template
        tpl_resp = await client.post(
            "/api/v1/templates/financial_pnl/instantiate",
            json={
                "project_id": proj_id,
                "workbook_name": "Executive_PnL_2026",
                "sheet_name": "Financials",
            },
        )
        assert tpl_resp.status_code == 201
        tpl_data = tpl_resp.json()
        wb_id = tpl_data["workbook_id"]
        assert tpl_data["sheet_name"] == "Financials"
        assert len(tpl_data["preview"]["rows"]) > 0

        # 3. Apply Data Cleaning (clean whitespace)
        clean_resp = await client.post(
            "/api/v1/cleaning/apply",
            json={
                "workbook_id": wb_id,
                "sheet_name": "Financials",
                "operation": "clean_whitespace",
                "columns": ["Line Item / Account"],
            },
        )
        assert clean_resp.status_code == 200
        assert clean_resp.json()["success"] is True

        # 4. Append Google Places Leads as a new sheet
        places_resp = await client.post(
            "/api/v1/places/export-to-workbook",
            json={
                "project_id": proj_id,
                "workbook_id": wb_id,
                "sheet_name": "LocalVendors",
                "places": [
                    {
                        "name": "Acme Supplier HQ",
                        "category": "Logistics",
                        "rating": 4.8,
                        "review_count": 140,
                        "phone": "(512) 555-0199",
                        "address": "100 Industrial Blvd, Austin, TX",
                        "website": "https://acmesupplier.example.com",
                        "maps_url": "",
                        "business_status": "OPERATIONAL",
                    }
                ],
            },
        )
        assert places_resp.status_code == 201
        assert places_resp.json()["exported_count"] == 1

        # 5. Export multi-format reports
        export_formats = ["csv", "json", "html", "pdf"]
        for fmt in export_formats:
            exp_resp = await client.post(
                f"/api/v1/workbooks/{wb_id}/export",
                json={"format": fmt, "sheet_name": "Financials", "title": f"Executive Financials ({fmt.upper()})"},
            )
            assert exp_resp.status_code == 201
            exp_data = exp_resp.json()
            assert exp_data["success"] is True
            assert exp_data["format"] == fmt
            assert exp_data["size_bytes"] > 0
            assert len(exp_data["sha256"]) == 64

            # 6. Stream and verify download
            dl_resp = await client.get(exp_data["download_url"])
            assert dl_resp.status_code == 200
            assert len(dl_resp.content) > 0

        # 7. Direct XLSX workbook download
        wb_dl_resp = await client.get(f"/api/v1/workbooks/{wb_id}/download")
        assert wb_dl_resp.status_code == 200
        assert len(wb_dl_resp.content) > 0
        assert "spreadsheetml" in wb_dl_resp.headers["content-type"]
