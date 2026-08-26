"""
AI Excel Studio — Google Places Service.

Interacts with Google Places API (New) for compliant lead discovery, place search,
and generates formatted Excel worksheets with attribution footnotes.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import httpx
import openpyxl
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from app.application.services.excel_service import ExcelService
from app.application.services.places_policy_service import (
    DEFAULT_FIELD_MASK,
    GOOGLE_ATTRIBUTION_TEXT,
    PlacesPolicyService,
)
from app.core.config import settings
from app.core.exceptions import AppError
from app.core.logging import get_logger

logger = get_logger(__name__)

PLACES_SEARCH_TEXT_URL = "https://places.googleapis.com/v1/places:searchText"
PLACES_SEARCH_NEARBY_URL = "https://places.googleapis.com/v1/places:searchNearby"


class PlacesService:
    """Service for searching Google Places (New) and exporting tabular lead sheets."""

    @staticmethod
    def is_configured() -> bool:
        """Check if Google Places API key is configured."""
        api_key = (
            getattr(settings, "GOOGLE_PLACES_API_KEY", "")
            or getattr(settings, "GOOGLE_MAPS_API_KEY", "")
            or getattr(settings, "GEMINI_API_KEY", "")
        )
        return bool(api_key and str(api_key).strip())

    @staticmethod
    def _get_api_key() -> str:
        """Retrieve Google Places API key or fallback to configured Gemini key."""
        api_key = (
            getattr(settings, "GOOGLE_PLACES_API_KEY", "")
            or getattr(settings, "GOOGLE_MAPS_API_KEY", "")
            or getattr(settings, "GEMINI_API_KEY", "")
        )
        if not api_key:
            raise AppError(
                "Google Places API key is not configured. Please provide an API key in Settings.",
                error_code="PLACES_API_NOT_CONFIGURED",
                status_code=400,
            )
        return str(api_key)

    @classmethod
    async def search_text(
        cls,
        query: str,
        max_results: int = 20,
        included_type: str | None = None,
        location_bias: dict[str, Any] | None = None,
        field_mask: str | None = None,
    ) -> list[dict[str, Any]]:
        """
        Search places using Google Places API (New) Text Search.

        Args:
            query: Free-form text query (e.g. 'Dentists in Austin, TX').
            max_results: Number of places to return (1-20).
            included_type: Optional primary place type filter (e.g. 'dentist').
            location_bias: Optional circle/rectangle location bias.
            field_mask: Optional custom field mask.
        """
        api_key = cls._get_api_key()
        mask = field_mask or DEFAULT_FIELD_MASK

        headers = {
            "Content-Type": "application/json",
            "X-Goog-Api-Key": api_key,
            "X-Goog-FieldMask": mask,
        }

        payload: dict[str, Any] = {
            "textQuery": query,
            "pageSize": min(max(1, max_results), 20),
        }

        if included_type:
            payload["includedType"] = included_type
        if location_bias:
            payload["locationBias"] = location_bias

        logger.info("Calling Google Places Text Search", query=query, max_results=max_results)

        try:
            async with httpx.AsyncClient(timeout=15.0) as client:
                response = await client.post(PLACES_SEARCH_TEXT_URL, json=payload, headers=headers)
                if response.status_code != 200:
                    error_detail = response.text
                    logger.error("Google Places API error", status=response.status_code, detail=error_detail)
                    raise AppError(
                        f"Google Places API request failed with status {response.status_code}: {error_detail}",
                        error_code="PLACES_API_ERROR",
                        status_code=response.status_code if response.status_code < 500 else 502,
                    )

                data = response.json()
                raw_places = data.get("places", [])
                return PlacesPolicyService.sanitize_places_list(raw_places)
        except httpx.RequestError as exc:
            logger.error("HTTP network failure calling Google Places API", error=str(exc))
            raise AppError(
                f"Network error connecting to Google Places API: {exc}",
                error_code="PLACES_NETWORK_ERROR",
                status_code=502,
            ) from exc

    @classmethod
    async def search_nearby(
        cls,
        latitude: float,
        longitude: float,
        radius_meters: float = 5000.0,
        included_types: list[str] | None = None,
        max_results: int = 20,
        field_mask: str | None = None,
    ) -> list[dict[str, Any]]:
        """
        Search places nearby geographical coordinates using Google Places API (New).
        """
        api_key = cls._get_api_key()
        mask = field_mask or DEFAULT_FIELD_MASK

        headers = {
            "Content-Type": "application/json",
            "X-Goog-Api-Key": api_key,
            "X-Goog-FieldMask": mask,
        }

        payload: dict[str, Any] = {
            "locationRestriction": {
                "circle": {
                    "center": {
                        "latitude": latitude,
                        "longitude": longitude,
                    },
                    "radius": min(max(100.0, radius_meters), 50000.0),
                }
            },
            "maxResultCount": min(max(1, max_results), 20),
        }

        if included_types:
            payload["includedTypes"] = included_types

        logger.info("Calling Google Places Nearby Search", lat=latitude, lng=longitude, radius=radius_meters)

        try:
            async with httpx.AsyncClient(timeout=15.0) as client:
                response = await client.post(PLACES_SEARCH_NEARBY_URL, json=payload, headers=headers)
                if response.status_code != 200:
                    error_detail = response.text
                    logger.error("Google Places Nearby error", status=response.status_code, detail=error_detail)
                    raise AppError(
                        f"Google Places API request failed: {error_detail}",
                        error_code="PLACES_API_ERROR",
                        status_code=response.status_code if response.status_code < 500 else 502,
                    )

                data = response.json()
                raw_places = data.get("places", [])
                return PlacesPolicyService.sanitize_places_list(raw_places)
        except httpx.RequestError as exc:
            logger.error("HTTP network failure calling Google Places API", error=str(exc))
            raise AppError(
                f"Network error connecting to Google Places API: {exc}",
                error_code="PLACES_NETWORK_ERROR",
                status_code=502,
            ) from exc

    @staticmethod
    def populate_leads_sheet(
        places: list[dict[str, Any]],
        file_path: Path | str,
        sheet_name: str = "Leads",
    ) -> Path:
        """
        Write place lead results into an Excel worksheet with styled headers,
        formatted rows, auto-fit columns, and mandatory Google attribution footnote.
        """
        target_path = Path(file_path).resolve()
        target_path.parent.mkdir(parents=True, exist_ok=True)

        wb: openpyxl.Workbook
        if target_path.exists():
            wb = ExcelService.open_workbook(target_path)
        else:
            wb = openpyxl.Workbook()
            if "Sheet" in wb.sheetnames:
                wb.remove(wb["Sheet"])

        if sheet_name in wb.sheetnames:
            ws = wb[sheet_name]
            ws.delete_rows(1, ws.max_row + 1)
        else:
            ws = wb.create_sheet(title=sheet_name)

        headers = [
            "Business Name",
            "Category",
            "Rating",
            "Reviews",
            "Phone Number",
            "Address",
            "Website",
            "Google Maps Link",
            "Status",
        ]

        # Write Header Row
        ws.append(headers)

        # Style Header
        header_fill = PatternFill(start_color="1F4E79", end_color="1F4E79", fill_type="solid")
        header_font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
        header_alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)

        for col_idx in range(1, len(headers) + 1):
            cell = ws.cell(row=1, column=col_idx)
            cell.fill = header_fill
            cell.font = header_font
            cell.alignment = header_alignment

        ws.row_dimensions[1].height = 26

        # Write Place Rows
        for place in places:
            row_vals = [
                place.get("name", ""),
                place.get("category", ""),
                place.get("rating") if place.get("rating") is not None else "",
                place.get("review_count", 0),
                place.get("phone", ""),
                place.get("address", ""),
                place.get("website", ""),
                place.get("maps_url", ""),
                place.get("business_status", "OPERATIONAL"),
            ]
            ws.append(row_vals)

        # Auto-fit column widths
        for col_idx in range(1, len(headers) + 1):
            col_letter = get_column_letter(col_idx)
            max_len = max(
                len(str(ws.cell(row=r, column=col_idx).value or ""))
                for r in range(1, ws.max_row + 1)
            )
            ws.column_dimensions[col_letter].width = max(max_len + 4, 12)

        # Add Google Attribution Footnote
        foot_row = ws.max_row + 2
        foot_cell = ws.cell(row=foot_row, column=1, value=GOOGLE_ATTRIBUTION_TEXT)
        foot_cell.font = Font(name="Calibri", size=9, italic=True, color="7F7F7F")

        # Save workbook atomically
        ExcelService.save_workbook(wb, target_path)
        logger.info("Saved Places leads sheet", path=str(target_path), count=len(places), sheet=sheet_name)
        return target_path
