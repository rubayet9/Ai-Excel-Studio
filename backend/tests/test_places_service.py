"""
AI Excel Studio — Tests for Places Service & Workbook Leads Generation.
"""

from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from app.application.services.excel_service import ExcelService
from app.application.services.places_service import PlacesService
from app.core.config import settings


@pytest.fixture(autouse=True)
def mock_places_api_key(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(settings, "GOOGLE_PLACES_API_KEY", "test_mock_places_key_123")


SAMPLE_MOCK_PLACES = [
    {
        "id": "place_austin_dentist_1",
        "displayName": {"text": "Austin Gentle Dental"},
        "formattedAddress": "500 W 6th St, Austin, TX 78701",
        "nationalPhoneNumber": "(512) 555-0199",
        "websiteUri": "https://austingentledental.example.com",
        "rating": 4.9,
        "userRatingCount": 320,
        "businessStatus": "OPERATIONAL",
        "primaryTypeDisplayName": {"text": "Dentist"},
    },
    {
        "id": "place_austin_dentist_2",
        "displayName": {"text": "Downtown Smiles"},
        "formattedAddress": "800 Congress Ave, Austin, TX 78701",
        "nationalPhoneNumber": "(512) 555-0144",
        "websiteUri": "https://downtownsmiles.example.com",
        "rating": 4.7,
        "userRatingCount": 180,
        "businessStatus": "OPERATIONAL",
        "primaryTypeDisplayName": {"text": "Dental Clinic"},
    },
]


@pytest.mark.asyncio
async def test_search_text_mocked() -> None:
    with patch("httpx.AsyncClient.post") as mock_post:
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"places": SAMPLE_MOCK_PLACES}
        mock_post.return_value = mock_response

        results = await PlacesService.search_text("Dentists in Austin, TX", max_results=10)
        assert len(results) == 2
        assert results[0]["name"] == "Austin Gentle Dental"
        assert results[0]["phone"] == "(512) 555-0199"
        assert results[0]["category"] == "Dentist"
        assert results[1]["name"] == "Downtown Smiles"


@pytest.mark.asyncio
async def test_search_nearby_mocked() -> None:
    with patch("httpx.AsyncClient.post") as mock_post:
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"places": SAMPLE_MOCK_PLACES}
        mock_post.return_value = mock_response

        results = await PlacesService.search_nearby(
            latitude=30.2672,
            longitude=-97.7431,
            radius_meters=3000.0,
            max_results=5,
        )
        assert len(results) == 2
        assert results[0]["name"] == "Austin Gentle Dental"


def test_populate_leads_sheet(tmp_path: Path) -> None:
    wb_file = tmp_path / "Austin_Leads.xlsx"
    sanitized_places = [
        {
            "name": "Austin Gentle Dental",
            "category": "Dentist",
            "rating": 4.9,
            "review_count": 320,
            "phone": "(512) 555-0199",
            "address": "500 W 6th St, Austin, TX 78701",
            "website": "https://austingentledental.example.com",
            "maps_url": "https://maps.google.com/?cid=123",
            "business_status": "OPERATIONAL",
        },
        {
            "name": "Downtown Smiles",
            "category": "Dental Clinic",
            "rating": 4.7,
            "review_count": 180,
            "phone": "(512) 555-0144",
            "address": "800 Congress Ave, Austin, TX 78701",
            "website": "https://downtownsmiles.example.com",
            "maps_url": "https://maps.google.com/?cid=456",
            "business_status": "OPERATIONAL",
        },
    ]

    saved_path = PlacesService.populate_leads_sheet(sanitized_places, wb_file, sheet_name="Dentists")
    assert saved_path.exists()

    # Verify openpyxl contents & styles
    wb = ExcelService.open_workbook(saved_path)
    assert "Dentists" in wb.sheetnames
    ws = wb["Dentists"]

    # Header check
    assert ws.cell(row=1, column=1).value == "Business Name"
    assert ws.cell(row=1, column=5).value == "Phone Number"

    # Data row check
    assert ws.cell(row=2, column=1).value == "Austin Gentle Dental"
    assert ws.cell(row=3, column=1).value == "Downtown Smiles"

    # Attribution footnote check
    last_cell_val = str(ws.cell(row=ws.max_row, column=1).value)
    assert "Google" in last_cell_val
    wb.close()
