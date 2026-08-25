"""
AI Excel Studio — SQLAlchemy Engine Configuration.

Creates the async engine and provides engine management utilities.
"""

from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine

from app.core.config import settings


def _get_async_url(url: str) -> str:
    """Convert sync SQLite URL to async (aiosqlite) URL."""
    if url.startswith("sqlite:///"):
        return url.replace("sqlite:///", "sqlite+aiosqlite:///", 1)
    return url


def create_engine() -> AsyncEngine:
    """Create and return an async SQLAlchemy engine."""
    async_url = _get_async_url(settings.DATABASE_URL)
    return create_async_engine(
        async_url,
        echo=settings.is_development,
        future=True,
    )


# Global engine instance
engine = create_engine()
