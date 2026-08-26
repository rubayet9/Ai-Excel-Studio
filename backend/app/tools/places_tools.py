"""
AI Excel Studio — Google Places Tools.

Deterministic tool definitions for Google Places (New) search, lead extraction,
and spreadsheet lead generation registered in ToolRegistry.
"""

from __future__ import annotations

import asyncio
from pathlib import Path
from typing import Any

from app.application.services.places_service import PlacesService
from app.core.constants import ToolPermission
from app.core.logging import get_logger
from app.tools.registry import ToolDefinition, ToolParameter, ToolRegistry

logger = get_logger(__name__)


def register_places_tools(registry: ToolRegistry | None = None) -> None:
    """Register Google Places tools in the global ToolRegistry."""
    reg = registry or ToolRegistry()

    # 1. search_places_text
    reg.register(ToolDefinition(
        name="search_places_text",
        description="Search Google Places by free-form text query (e.g. 'Coffee shops in Seattle').",
        permission=ToolPermission.READ_ONLY,
        parameters=[
            ToolParameter(name="query", type="string", description="Search query string.", required=True),
            ToolParameter(name="max_results", type="integer", description="Maximum places to return (1-20).", required=False, default=20),
            ToolParameter(name="included_type", type="string", description="Optional Google Places type filter (e.g. 'restaurant').", required=False, default=None),
        ],
        handler=_handle_search_places_text,
    ))

    # 2. search_places_nearby
    reg.register(ToolDefinition(
        name="search_places_nearby",
        description="Search Google Places nearby geographical coordinates.",
        permission=ToolPermission.READ_ONLY,
        parameters=[
            ToolParameter(name="latitude", type="number", description="Center latitude coordinate.", required=True),
            ToolParameter(name="longitude", type="number", description="Center longitude coordinate.", required=True),
            ToolParameter(name="radius_meters", type="number", description="Search radius in meters (100 - 50000).", required=False, default=5000.0),
            ToolParameter(name="included_types", type="array", description="List of place types to include.", required=False, default=None),
            ToolParameter(name="max_results", type="integer", description="Maximum places to return (1-20).", required=False, default=20),
        ],
        handler=_handle_search_places_nearby,
    ))

    # 3. export_places_to_workbook
    reg.register(ToolDefinition(
        name="export_places_to_workbook",
        description="Write a list of places into an Excel workbook sheet as formatted lead rows.",
        permission=ToolPermission.DATA_MODIFY,
        parameters=[
            ToolParameter(name="file_path", type="string", description="Target Excel workbook file path.", required=True),
            ToolParameter(name="places", type="array", description="List of sanitized place items.", required=True),
            ToolParameter(name="sheet_name", type="string", description="Target sheet name.", required=False, default="Leads"),
        ],
        handler=_handle_export_places_to_workbook,
    ))

    logger.info("Registered Places tools", count=3)


# ----------------------------------------------------------------------
# Tool Handlers
# ----------------------------------------------------------------------

def _handle_search_places_text(
    query: str,
    max_results: int = 20,
    included_type: str | None = None,
) -> dict[str, Any]:
    try:
        loop = asyncio.get_event_loop()
    except RuntimeError:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)

    if loop.is_running():
        # Running inside async event loop
        import nest_asyncio
        nest_asyncio.apply()

    places = loop.run_until_complete(
        PlacesService.search_text(
            query=query,
            max_results=max_results,
            included_type=included_type,
        )
    )

    return {
        "success": True,
        "query": query,
        "total_results": len(places),
        "places": places,
    }


def _handle_search_places_nearby(
    latitude: float,
    longitude: float,
    radius_meters: float = 5000.0,
    included_types: list[str] | None = None,
    max_results: int = 20,
) -> dict[str, Any]:
    try:
        loop = asyncio.get_event_loop()
    except RuntimeError:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)

    if loop.is_running():
        import nest_asyncio
        nest_asyncio.apply()

    places = loop.run_until_complete(
        PlacesService.search_nearby(
            latitude=latitude,
            longitude=longitude,
            radius_meters=radius_meters,
            included_types=included_types,
            max_results=max_results,
        )
    )

    return {
        "success": True,
        "latitude": latitude,
        "longitude": longitude,
        "radius_meters": radius_meters,
        "total_results": len(places),
        "places": places,
    }


def _handle_export_places_to_workbook(
    file_path: str,
    places: list[dict[str, Any]],
    sheet_name: str = "Leads",
) -> dict[str, Any]:
    saved_path = PlacesService.populate_leads_sheet(
        places=places,
        file_path=Path(file_path),
        sheet_name=sheet_name,
    )

    return {
        "success": True,
        "file_path": str(saved_path),
        "sheet_name": sheet_name,
        "exported_count": len(places),
    }
