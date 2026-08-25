"""
AI Excel Studio — Health Endpoint Tests.
"""

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_health_returns_200(client: AsyncClient) -> None:
    """Health endpoint should return 200 with correct structure."""
    response = await client.get("/api/v1/health")
    assert response.status_code == 200

    data = response.json()
    assert data["status"] == "healthy"
    assert data["app_name"] == "AI Excel Studio"
    assert data["version"] == "0.1.0"
    assert "timestamp" in data
    assert "services" in data
    assert data["services"]["backend"] == "running"


@pytest.mark.asyncio
async def test_health_has_service_info(client: AsyncClient) -> None:
    """Health endpoint should report service status."""
    response = await client.get("/api/v1/health")
    data = response.json()

    services = data["services"]
    assert "backend" in services
    assert "database" in services
    assert "ai" in services
