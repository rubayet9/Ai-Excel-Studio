"""
AI Excel Studio — Google Places Pydantic Schemas.
"""

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class PlaceSearchRequest(BaseModel):
    """Schema for requesting a Google Places search."""

    project_id: int
    query: str = Field(min_length=1, max_length=512)
    location: str | None = Field(default=None, max_length=255)
    radius_meters: int | None = Field(default=None, ge=100, le=50000)
    language_code: str = "en"
    requested_fields: list[str] = Field(
        default_factory=lambda: [
            "places.id",
            "places.displayName",
            "places.formattedAddress",
            "places.nationalPhoneNumber",
            "places.websiteUri",
            "places.rating",
        ]
    )


class PlaceSearchSessionRead(BaseModel):
    """Schema for reading a place search session."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    uuid: str
    project_id: int
    query: str
    location: str | None = None
    parameters_json: dict[str, Any] | None = None
    created_at: datetime
