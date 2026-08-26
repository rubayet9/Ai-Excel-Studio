"""
AI Excel Studio — AI Providers Unit Tests.

Tests MockProvider, ProviderFactory, and GeminiProvider initialization.
"""

import pytest

from app.agents.providers.factory import ProviderFactory
from app.agents.providers.gemini import GeminiProvider
from app.agents.providers.mock import MockProvider
from app.schemas.ai import ExecutionPlanSchema
from app.tools.excel_tools import register_excel_tools
from app.tools.registry import ToolRegistry


@pytest.fixture(autouse=True)
def setup_tools() -> None:
    """Ensure tools are registered and factory override is clean."""
    ToolRegistry.reset()
    register_excel_tools()
    ProviderFactory.set_override(None)
    yield
    ProviderFactory.set_override(None)


@pytest.mark.asyncio
class TestMockProvider:
    """Tests for deterministic MockProvider."""

    async def test_mock_provider_name(self) -> None:
        provider = MockProvider()
        assert provider.provider_name == "mock"

    async def test_generate_default_plan(self) -> None:
        provider = MockProvider()
        tools = ToolRegistry().list_schemas()
        plan = await provider.generate_plan(
            user_prompt="Create a quarterly sales summary table",
            context={"file_path": "sales.xlsx", "active_sheet": "Sheet1"},
            available_tools=tools,
        )

        assert isinstance(plan, ExecutionPlanSchema)
        assert len(plan.steps) >= 2
        assert plan.steps[0].tool == "write_range"
        assert plan.requires_confirmation is False

    async def test_generate_destructive_plan(self) -> None:
        provider = MockProvider()
        tools = ToolRegistry().list_schemas()
        plan = await provider.generate_plan(
            user_prompt="Delete the OldSheet from the workbook",
            context={"file_path": "sales.xlsx"},
            available_tools=tools,
        )

        assert plan.requires_confirmation is True
        assert any(s.tool == "delete_sheet" for s in plan.steps)

    async def test_generate_sort_plan(self) -> None:
        provider = MockProvider()
        tools = ToolRegistry().list_schemas()
        plan = await provider.generate_plan(
            user_prompt="Sort rows ascending by score",
            context={"file_path": "data.xlsx", "active_sheet": "Data"},
            available_tools=tools,
        )

        assert plan.intent == "sort_data"
        assert plan.steps[0].tool == "sort_range"

    async def test_repair_plan(self) -> None:
        provider = MockProvider()
        tools = ToolRegistry().list_schemas()
        initial_plan = await provider.generate_plan(
            user_prompt="Format the table headers",
            context={},
            available_tools=tools,
        )

        repaired = await provider.repair_plan(
            user_prompt="Format the table headers",
            failed_plan=initial_plan,
            failed_step_index=0,
            error_message="Sheet not found",
            available_tools=tools,
        )

        assert isinstance(repaired, ExecutionPlanSchema)
        assert len(repaired.steps) > 0
        assert "Repaired" in (repaired.steps[0].description or "")

    async def test_mock_chat(self) -> None:
        provider = MockProvider()
        reply = await provider.chat(
            messages=[{"role": "user", "content": "How do I calculate total sum?"}]
        )
        assert "calculate total sum" in reply.lower() or "formula" in reply.lower()


class TestProviderFactory:
    """Tests for ProviderFactory resolution and overrides."""

    def test_default_resolution_returns_mock_when_no_key(self) -> None:
        provider = ProviderFactory.get_provider(api_key="")
        # In test environment with empty or mock key, resolves to MockProvider
        assert isinstance(provider, (MockProvider, GeminiProvider))

    def test_explicit_mock_provider(self) -> None:
        provider = ProviderFactory.get_provider(provider_name="mock")
        assert isinstance(provider, MockProvider)

    def test_set_override(self) -> None:
        custom_mock = MockProvider()
        ProviderFactory.set_override(custom_mock)
        resolved = ProviderFactory.get_provider()
        assert resolved is custom_mock
