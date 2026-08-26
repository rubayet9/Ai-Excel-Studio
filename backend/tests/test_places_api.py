"""
AI Excel Studio — Integration Tests for Places API Routes.
"""

from __future__ import annotations

from unittest.mock import AsyncMock, patch

import pytest
from httpx import AsyncClient

from app.core.config import settings

SAMPLE_MOCK_PLACES_API = [
    {
        "id": "place_lead_101",
        "displayName": {"text": "Brooklyn Roasting Company"},
        "formattedAddress": "25 Jay St, Brooklyn, NY 11201",
        "nationalPhoneNumber": "(718) 522-2525",
        "websiteUri": "https://brooklynroasting.com",
        "rating": 4.5,
        "userRatingCount": 890,
        "businessStatus": "OPERATIONAL",
        "primaryTypeDisplayName": {"text": "Coffee Shop"},
    }
]


@pytest.fixture(autouse=True)
def mock_places_api_key(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(settings, "GOOGLE_PLACES_API_KEY", "test_mock_places_key_123")


@pytest.mark.asyncio
class TestPlacesAPI:
    """Integration test suite for /api/v1/places endpoints."""

    async def test_get_places_config(self, client: AsyncClient) -> None:
        response = await client.get("/api/v1/places/config")
        assert response.status_code == 200
        data = response.json()
        assert data["is_configured"] is True
        assert "attribution" in data

    async def test_search_places_endpoint(self, client: AsyncClient) -> None:
        mock_places = [
            {
                "place_id": "place_lead_101",
                "name": "Brooklyn Roasting Company",
                "address": "25 Jay St, Brooklyn, NY 11201",
                "phone": "(718) 522-2525",
                "website": "https://brooklynroasting.com",
                "maps_url": "",
                "rating": 4.5,
                "review_count": 890,
                "category": "Coffee Shop",
                "business_status": "OPERATIONAL",
                "latitude": 40.7042,
                "longitude": -73.9867,
            }
        ]

        with patch("app.api.routes.places.PlacesService.search_text", new_callable=AsyncMock) as mock_search:
            mock_search.return_value = mock_places

            payload = {
                "query": "Coffee shops in Brooklyn",
                "max_results": 5,
            }
            response = await client.post("/api/v1/places/search", json=payload)
            assert response.status_code == 200
            data = response.json()
            assert data["success"] is True
            assert data["total_results"] == 1
            assert data["places"][0]["name"] == "Brooklyn Roasting Company"
            assert "attribution" in data

    async def test_export_places_to_new_workbook(self, client: AsyncClient) -> None:
        payload = {
            "project_id": 1,
            "workbook_name": "Brooklyn_Coffee_Leads",
            "sheet_name": "CoffeeShops",
            "places": [
                {
                    "name": "Brooklyn Roasting Company",
                    "category": "Coffee Shop",
                    "rating": 4.5,
                    "review_count": 890,
                    "phone": "(718) 522-2525",
                    "address": "25 Jay St, Brooklyn, NY 11201",
                    "website": "https://brooklynroasting.com",
                    "maps_url": "https://maps.google.com/?cid=999",
                    "business_status": "OPERATIONAL",
                }
            ],
        }

        response = await client.post("/api/v1/places/export-to-workbook", json=payload)
        assert response.status_code == 201
        data = response.json()
        assert data["success"] is True
        assert data["workbook_name"] == "Brooklyn_Coffee_Leads"
        assert data["exported_count"] == 1
        assert "preview" in data
        assert data["preview"]["headers"][0] == "Business Name"

    async def test_export_places_to_existing_workbook(self, client: AsyncClient) -> None:
        # Create base workbook
        wb_resp = await client.post(
            "/api/v1/workbooks",
            json={"project_id": 1, "name": "Company_Data"},
        )
        assert wb_resp.status_code == 201
        wb_id = wb_resp.json()["id"]

        # Append leads
        export_resp = await client.post(
            "/api/v1/places/export-to-workbook",
            json={
                "project_id": 1,
                "workbook_id": wb_id,
                "sheet_name": "LocalVendors",
                "places": [
                    {
                        "name": "Local Roaster",
                        "category": "Coffee",
                        "rating": 5.0,
                        "review_count": 10,
                        "phone": "(555) 123-4567",
                        "address": "1 Main St",
                        "website": "https://roaster.example",
                        "maps_url": "",
                        "business_status": "OPERATIONAL",
                    }
                ],
            },
        )
        assert export_resp.status_code == 201
        data = export_resp.json()
        assert data["success"] is True
        assert data["version_number"] >= 1
        assert data["exported_count"] == 1
