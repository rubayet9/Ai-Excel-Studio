"""
AI Excel Studio — SQLAlchemy Engine Configuration.

Creates the async engine and provides engine management utilities.
"""

from pathlib import Path

from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine

from app.core.config import settings
from app.infrastructure.database.base import Base


def _ensure_db_dir(url: str) -> None:
    """Ensure parent directory of SQLite database file exists."""
    if "sqlite" in url:
        # Extract file path after sqlite:/// or sqlite+aiosqlite:///
        clean_path = url.split(":///")[-1]
        if clean_path and clean_path != ":memory:":
            db_path = Path(clean_path).resolve()
            db_path.parent.mkdir(parents=True, exist_ok=True)


def _get_async_url(url: str) -> str:
    """Convert sync SQLite URL to async (aiosqlite) URL."""
    _ensure_db_dir(url)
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


async def init_db(target_engine: AsyncEngine | None = None) -> None:
    """Create all database tables (used for test environments and initialization)."""
    eng = target_engine or engine
    async with eng.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
