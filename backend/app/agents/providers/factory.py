"""
AI Excel Studio — AI Provider Factory.

Dynamically creates and resolves AI providers with test mocking support.
"""

from app.agents.providers.base import AIProvider
from app.agents.providers.gemini import GeminiProvider
from app.agents.providers.mock import MockProvider
from app.core.config import settings


class ProviderFactory:
    """Factory for resolving the active AI provider."""

    _override: AIProvider | None = None

    @classmethod
    def get_provider(
        cls,
        provider_name: str | None = None,
        api_key: str | None = None,
        model: str = "gemini-2.0-flash",
    ) -> AIProvider:
        """
        Get an AIProvider instance.

        If an override is set (e.g. for testing), returns the override.
        Otherwise selects provider based on configured credentials.
        """
        if cls._override is not None:
            return cls._override

        target = provider_name or ("gemini" if (api_key or settings.GEMINI_API_KEY) else "mock")

        if target == "gemini":
            return GeminiProvider(api_key=api_key, model=model)
        elif target == "mock":
            return MockProvider()

        # Fallback to mock
        return MockProvider()

    @classmethod
    def set_override(cls, provider: AIProvider | None) -> None:
        """Set a test override provider."""
        cls._override = provider
