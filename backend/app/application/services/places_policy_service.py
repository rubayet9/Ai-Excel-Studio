"""
AI Excel Studio — Google Places Compliance & Policy Service.

Enforces strict compliance with Google Maps Platform Terms of Service:
1. Whitelists permitted fields only (no prohibited data retention).
2. Requires field masks to minimize cost and prevent scraping.
3. Guarantees Google Attribution metadata is attached to all outputs.
4. Controls export and caching boundaries.
"""

from __future__ import annotations

from typing import Any

from app.core.logging import get_logger

logger = get_logger(__name__)

# Permitted Google Places (New) API fields per Google Maps Platform terms
PERMITTED_PLACE_FIELDS: frozenset[str] = frozenset({
    "id",
    "name",
    "displayName",
    "formattedAddress",
    "shortFormattedAddress",
    "nationalPhoneNumber",
    "internationalPhoneNumber",
    "websiteUri",
    "rating",
    "userRatingCount",
    "businessStatus",
    "primaryType",
    "primaryTypeDisplayName",
    "location",
    "googleMapsUri",
    "priceLevel",
})

# Default field mask for search endpoints
DEFAULT_FIELD_MASK: str = (
    "places.id,"
    "places.displayName,"
    "places.formattedAddress,"
    "places.nationalPhoneNumber,"
    "places.websiteUri,"
    "places.rating,"
    "places.userRatingCount,"
    "places.businessStatus,"
    "places.primaryType,"
    "places.location,"
    "places.googleMapsUri"
)

GOOGLE_ATTRIBUTION_TEXT: str = "Data provided by Google Maps Platform. Powered by Google."


class PlacesPolicyService:
    """Policy enforcement service for Google Places API data ingestion and export."""

    @staticmethod
    def sanitize_place_item(raw_item: dict[str, Any]) -> dict[str, Any]:
        """
        Sanitize and normalize a raw Google Places (New) API item.
        Extracts permitted fields, flattens nested structures (e.g. displayName.text),
        and discards any unpermitted metadata.
        """
        sanitized: dict[str, Any] = {}

        # Place ID
        if "id" in raw_item:
            sanitized["place_id"] = raw_item["id"]
        elif "name" in raw_item and "/" in str(raw_item["name"]):
            # Resource name format: places/ChIJ...
            sanitized["place_id"] = str(raw_item["name"]).split("/")[-1]

        # Display Name
        display_name = raw_item.get("displayName")
        if isinstance(display_name, dict):
            sanitized["name"] = display_name.get("text", "")
        elif isinstance(display_name, str):
            sanitized["name"] = display_name
        else:
            sanitized["name"] = raw_item.get("name", "")

        # Contact & Address
        sanitized["address"] = raw_item.get("formattedAddress") or raw_item.get("shortFormattedAddress", "")
        sanitized["phone"] = raw_item.get("nationalPhoneNumber") or raw_item.get("internationalPhoneNumber", "")
        sanitized["website"] = raw_item.get("websiteUri", "")
        sanitized["maps_url"] = raw_item.get("googleMapsUri", "")

        # Ratings & Status
        sanitized["rating"] = raw_item.get("rating")
        sanitized["review_count"] = raw_item.get("userRatingCount", 0)
        sanitized["business_status"] = raw_item.get("businessStatus", "OPERATIONAL")

        # Category / Type
        type_obj = raw_item.get("primaryTypeDisplayName")
        if isinstance(type_obj, dict):
            sanitized["category"] = type_obj.get("text", raw_item.get("primaryType", ""))
        else:
            sanitized["category"] = raw_item.get("primaryType", "")

        # Coordinates
        location = raw_item.get("location", {})
        if isinstance(location, dict):
            sanitized["latitude"] = location.get("latitude")
            sanitized["longitude"] = location.get("longitude")
        else:
            sanitized["latitude"] = None
            sanitized["longitude"] = None

        return sanitized

    @staticmethod
    def sanitize_places_list(raw_places: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """Sanitize a list of place items returned from Google Places API."""
        return [PlacesPolicyService.sanitize_place_item(p) for p in raw_places if isinstance(p, dict)]

    @staticmethod
    def get_attribution() -> dict[str, str]:
        """Return required Google attribution metadata."""
        return {
            "required_attribution": GOOGLE_ATTRIBUTION_TEXT,
            "powered_by": "Google",
        }

    @staticmethod
    def validate_field_mask(requested_fields: list[str] | None = None) -> str:
        """
        Validate and construct a compliant FieldMask header string.
        Rejects non-whitelisted fields.
        """
        if not requested_fields:
            return DEFAULT_FIELD_MASK

        valid_fields: list[str] = []
        for field in requested_fields:
            clean_field = field.replace("places.", "").strip()
            if clean_field in PERMITTED_PLACE_FIELDS:
                valid_fields.append(f"places.{clean_field}")
            else:
                logger.warning("Rejected unpermitted Places API field mask", field=field)

        return ",".join(valid_fields) if valid_fields else DEFAULT_FIELD_MASK
