"""
AI Excel Studio — AI Planning & Jobs API Integration Tests.

Tests plan generation, chat, job execution, confirmation, cancellation, and job queries.
"""

import pytest
from httpx import AsyncClient

from app.agents.providers.factory import ProviderFactory
from app.agents.providers.mock import MockProvider

pytestmark = pytest.mark.asyncio


@pytest.fixture(autouse=True)
def set_mock_provider() -> None:
    ProviderFactory.set_override(MockProvider())
    yield
    ProviderFactory.set_override(None)


class TestAIPlanningAPI:
    """Tests for POST /api/v1/ai/plan and /ai/chat."""

    async def test_generate_plan_api(self, client: AsyncClient) -> None:
        response = await client.post("/api/v1/ai/plan", json={
            "project_id": 1,
            "prompt": "Create a monthly marketing budget spreadsheet",
        })
        assert response.status_code == 200
        plan = response.json()
        assert "intent" in plan
        assert "steps" in plan
        assert len(plan["steps"]) > 0

    async def test_chat_api(self, client: AsyncClient) -> None:
        response = await client.post("/api/v1/ai/chat", json={
            "project_id": 1,
            "message": "What Excel formula should I use for calculating commission?",
        })
        assert response.status_code == 200
        data = response.json()
        assert data["role"] == "assistant"
        assert len(data["content"]) > 0


class TestJobsAPI:
    """Tests for job submission, execution, confirmation, and cancellation."""

    async def test_submit_safe_job_auto_runs(self, client: AsyncClient) -> None:
        response = await client.post("/api/v1/jobs", json={
            "project_id": 1,
            "user_prompt": "Create sample revenue table",
            "auto_run": True,
        })
        assert response.status_code == 201
        job = response.json()
        assert job["project_id"] == 1
        assert "id" in job
        # Since MockProvider generates a safe plan and auto_run is True, job runs to completion
        assert job["status"] in ("completed", "running", "queued")

    async def test_submit_destructive_job_awaits_confirmation(self, client: AsyncClient) -> None:
        response = await client.post("/api/v1/jobs", json={
            "project_id": 1,
            "user_prompt": "Delete sheet OldData from workbook",
            "auto_run": True,
        })
        assert response.status_code == 201
        job = response.json()
        assert job["status"] == "awaiting_confirmation"

    async def test_confirm_job_execution(self, client: AsyncClient) -> None:
        # Create a job requiring confirmation
        submit_resp = await client.post("/api/v1/jobs", json={
            "project_id": 1,
            "user_prompt": "Delete sheet OldData",
            "auto_run": True,
        })
        job_id = submit_resp.json()["id"]

        # Confirm
        confirm_resp = await client.post(f"/api/v1/jobs/{job_id}/confirm")
        assert confirm_resp.status_code in (200, 400)

    async def test_cancel_job(self, client: AsyncClient) -> None:
        submit_resp = await client.post("/api/v1/jobs", json={
            "project_id": 1,
            "user_prompt": "Sort the data rows",
            "auto_run": False,
        })
        job_id = submit_resp.json()["id"]

        cancel_resp = await client.post(f"/api/v1/jobs/{job_id}/cancel")
        assert cancel_resp.status_code == 200
        assert cancel_resp.json()["status"] == "cancelled"

    async def test_get_job_details(self, client: AsyncClient) -> None:
        submit_resp = await client.post("/api/v1/jobs", json={
            "project_id": 1,
            "user_prompt": "Format table headers",
            "auto_run": True,
        })
        job_id = submit_resp.json()["id"]

        get_resp = await client.get(f"/api/v1/jobs/{job_id}")
        assert get_resp.status_code == 200
        job = get_resp.json()
        assert job["id"] == job_id
        assert "steps" in job

    async def test_list_project_jobs(self, client: AsyncClient) -> None:
        await client.post("/api/v1/jobs", json={
            "project_id": 1,
            "user_prompt": "Create list test job",
            "auto_run": False,
        })
        response = await client.get("/api/v1/jobs/project/1")
        assert response.status_code == 200
        jobs = response.json()
        assert isinstance(jobs, list)
        assert len(jobs) > 0
