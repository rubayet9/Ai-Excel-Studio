"""
AI Excel Studio — Integration Tests for Template API Endpoints.
"""

from __future__ import annotations

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
class TestTemplateAPI:
    """Integration tests for /api/v1/templates routes."""

    async def test_list_templates(self, client: AsyncClient) -> None:
        response = await client.get("/api/v1/templates")
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["total_templates"] == 6
        assert len(data["templates"]) == 6

    async def test_get_template_detail(self, client: AsyncClient) -> None:
        response = await client.get("/api/v1/templates/financial_pnl")
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["template"]["id"] == "financial_pnl"
        assert data["template"]["category"] == "Finance"

    async def test_get_invalid_template(self, client: AsyncClient) -> None:
        response = await client.get("/api/v1/templates/nonexistent_template")
        assert response.status_code == 404

    async def test_instantiate_template(self, client: AsyncClient) -> None:
        payload = {
            "project_id": 1,
            "workbook_name": "Q3_Income_Statement",
            "sheet_name": "PnL_2026",
        }
        response = await client.post("/api/v1/templates/financial_pnl/instantiate", json=payload)
        assert response.status_code == 201
        data = response.json()
        assert data["success"] is True
        assert data["workbook_name"] == "Q3_Income_Statement"
        assert data["sheet_name"] == "PnL_2026"
        assert data["version_number"] == 1
        assert "preview" in data
        assert len(data["preview"]["rows"]) > 0
