"""
AI Excel Studio — Tests for Data Cleaning API Endpoints.
"""

from __future__ import annotations

import io

import pandas as pd
import pytest
from httpx import AsyncClient

from app.application.services.pandas_service import PandasService


@pytest.fixture
def sample_xlsx_bytes() -> io.BytesIO:
    df = pd.DataFrame({
        "Name": ["  Alice ", "  Bob  ", "Charlie ", "David", "Eve", "Frank"],
        "Age": [25, 30, 35, 40, 28, 50],
        "City": ["NEW YORK", "LONDON", "PARIS", "BERLIN", "TOKYO", "AUSTIN"],
        "Revenue": [100, 120, 110, 105, 115, 15000],
    })
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as writer:
        df.to_excel(writer, sheet_name="Customers", index=False)
    buf.seek(0)
    return buf


@pytest.mark.asyncio
class TestCleaningAPI:
    """Tests for /api/v1/cleaning routes."""

    async def test_preview_cleaning_endpoint(self, client: AsyncClient) -> None:
        payload = {
            "headers": ["Name", "City"],
            "rows": [
                ["  Alice   Smith  ", "NEW YORK"],
                ["Bob   Jones ", "LONDON"],
            ],
            "operation": "clean_whitespace",
            "params": {"columns": ["Name"], "mode": "all"},
        }
        response = await client.post("/api/v1/cleaning/preview", json=payload)
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["rows"][0][0] == "Alice Smith"
        assert data["rows"][1][0] == "Bob Jones"

    async def test_apply_cleaning_endpoint(self, client: AsyncClient) -> None:
        wb_resp = await client.post(
            "/api/v1/workbooks",
            json={"project_id": 1, "name": "CustomersWB", "sheet_names": ["Customers"]},
        )
        assert wb_resp.status_code == 201
        wb_id = wb_resp.json()["id"]

        # Populate workbook file with messy data
        df = pd.DataFrame({
            "Name": ["  Alice ", "  Bob  ", "Charlie "],
            "Age": [25, 30, 35],
            "City": ["NEW YORK", "LONDON", "PARIS"],
            "Revenue": [100, 200, 15000],
        })
        file_id = wb_resp.json()["file_id"]
        file_resp = await client.get(f"/api/v1/files/{file_id}")
        file_path = file_resp.json()["path"]
        PandasService.write_sheet(df, file_path, sheet_name="Customers")

        # Apply whitespace cleaning
        clean_resp = await client.post(
            "/api/v1/cleaning/apply",
            json={
                "workbook_id": wb_id,
                "sheet_name": "Customers",
                "operation": "clean_whitespace",
                "params": {"columns": ["Name"], "mode": "all"},
            },
        )
        assert clean_resp.status_code == 200
        data = clean_resp.json()
        assert data["success"] is True
        assert data["version_number"] >= 1
        assert "preview" in data
        assert data["preview"]["rows"][0][0] == "Alice"

    async def test_outlier_detection_endpoint(self, client: AsyncClient) -> None:
        wb_resp = await client.post(
            "/api/v1/workbooks",
            json={"project_id": 1, "name": "RevenueWB", "sheet_names": ["Customers"]},
        )
        wb_id = wb_resp.json()["id"]

        # Populate with data having clear outlier
        df = pd.DataFrame({
            "Revenue": [100, 110, 120, 105, 115, 15000],
        })
        file_id = wb_resp.json()["file_id"]
        file_resp = await client.get(f"/api/v1/files/{file_id}")
        file_path = file_resp.json()["path"]
        PandasService.write_sheet(df, file_path, sheet_name="Customers")

        outlier_resp = await client.post(
            "/api/v1/cleaning/outliers",
            json={
                "workbook_id": wb_id,
                "sheet_name": "Customers",
                "columns": ["Revenue"],
                "method": "iqr",
                "threshold": 1.5,
            },
        )
        assert outlier_resp.status_code == 200
        data = outlier_resp.json()
        assert data["success"] is True
        assert "outliers" in data
        assert "Revenue" in data["outliers"]
