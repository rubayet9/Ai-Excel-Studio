"""
AI Excel Studio — API Dependencies.

FastAPI dependency injection for database sessions, services, and auth.
"""

from collections.abc import AsyncGenerator

from sqlalchemy.ext.asyncio import AsyncSession

from app.infrastructure.database.session import async_session_factory


async def get_db_session() -> AsyncGenerator[AsyncSession, None]:
    """Provide a transactional database session per request."""
    async with async_session_factory() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
