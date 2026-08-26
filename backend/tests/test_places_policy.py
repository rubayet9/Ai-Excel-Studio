"""
AI Excel Studio — Tests for Google Places Policy & Terms of Service Compliance.
"""

from __future__ import annotations

from app.application.services.places_policy_service import (
    DEFAULT_FIELD_MASK,
    GOOGLE_ATTRIBUTION_TEXT,
    PlacesPolicyService,
)


def test_sanitize_single_place_item() -> None:
    raw_place = {
        "id": "ChIJN1t_tDeuEmsRUsoyG83frY4",
        "displayName": {"text": "Google Sydney", "languageCode": "en"},
        "formattedAddress": "48 Pirrama Rd, Pyrmont NSW 2009, Australia",
        "nationalPhoneNumber": "(02) 9374 4000",
        "websiteUri": "https://about.google/",
        "rating": 4.6,
        "userRatingCount": 1250,
        "businessStatus": "OPERATIONAL",
        "primaryTypeDisplayName": {"text": "Corporate Office"},
        "location": {"latitude": -33.866489, "longitude": 151.1958561},
        "unpermittedSecretMetadata": "secret_internal_scrape_prohibited",
    }

    sanitized = PlacesPolicyService.sanitize_place_item(raw_place)

    assert sanitized["place_id"] == "ChIJN1t_tDeuEmsRUsoyG83frY4"
    assert sanitized["name"] == "Google Sydney"
    assert sanitized["address"] == "48 Pirrama Rd, Pyrmont NSW 2009, Australia"
    assert sanitized["phone"] == "(02) 9374 4000"
    assert sanitized["website"] == "https://about.google/"
    assert sanitized["rating"] == 4.6
    assert sanitized["review_count"] == 1250
    assert sanitized["category"] == "Corporate Office"
    assert sanitized["latitude"] == -33.866489
    assert sanitized["longitude"] == 151.1958561

    # Ensure prohibited metadata is stripped
    assert "unpermittedSecretMetadata" not in sanitized


def test_sanitize_places_list() -> None:
    raw_places = [
        {
            "id": "place_1",
            "displayName": {"text": "Alpha Cafe"},
            "formattedAddress": "123 Main St",
        },
        {
            "id": "place_2",
            "displayName": {"text": "Beta Coffee"},
            "formattedAddress": "456 Oak Ave",
        },
    ]

    sanitized = PlacesPolicyService.sanitize_places_list(raw_places)
    assert len(sanitized) == 2
    assert sanitized[0]["name"] == "Alpha Cafe"
    assert sanitized[1]["name"] == "Beta Coffee"


def test_field_mask_validation() -> None:
    # Valid fields
    custom_mask = PlacesPolicyService.validate_field_mask(["displayName", "formattedAddress", "rating"])
    assert "places.displayName" in custom_mask
    assert "places.formattedAddress" in custom_mask
    assert "places.rating" in custom_mask

    # Fallback default mask
    default_mask = PlacesPolicyService.validate_field_mask(None)
    assert default_mask == DEFAULT_FIELD_MASK

    # Unpermitted fields rejected
    filtered_mask = PlacesPolicyService.validate_field_mask(["invalidField", "hackedMetadata"])
    assert filtered_mask == DEFAULT_FIELD_MASK


def test_google_attribution_metadata() -> None:
    attr = PlacesPolicyService.get_attribution()
    assert attr["powered_by"] == "Google"
    assert GOOGLE_ATTRIBUTION_TEXT in attr["required_attribution"]
