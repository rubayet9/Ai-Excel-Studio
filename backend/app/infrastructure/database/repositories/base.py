"""
AI Excel Studio — Generic Base Repository.

Provides standard CRUD operations for all SQLAlchemy models with async session support.
"""

from collections.abc import Sequence
from typing import Any, Generic, TypeVar

from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.infrastructure.database.base import Base

ModelType = TypeVar("ModelType", bound=Base)


class BaseRepository(Generic[ModelType]):
    """Generic repository providing asynchronous CRUD operations."""

    def __init__(self, model: type[ModelType], session: AsyncSession) -> None:
        self.model = model
        self.session = session

    async def get_by_id(self, id_: int) -> ModelType | None:
        """Fetch a single record by primary key."""
        result = await self.session.execute(
            select(self.model).where(self.model.id == id_)  # type: ignore[attr-defined]
        )
        return result.scalar_one_or_none()

    async def get_by_uuid(self, uuid_str: str) -> ModelType | None:
        """Fetch a single record by its UUID string."""
        result = await self.session.execute(
            select(self.model).where(self.model.uuid == uuid_str)  # type: ignore[attr-defined]
        )
        return result.scalar_one_or_none()

    async def list_all(
        self,
        skip: int = 0,
        limit: int = 100,
    ) -> Sequence[ModelType]:
        """Fetch a paginated list of records."""
        result = await self.session.execute(
            select(self.model).offset(skip).limit(limit)
        )
        return result.scalars().all()

    async def count(self) -> int:
        """Count total records for this model."""
        result = await self.session.execute(
            select(func.count()).select_from(self.model)
        )
        return result.scalar_one() or 0

    async def create(self, **kwargs: Any) -> ModelType:
        """Create and persist a new record."""
        instance = self.model(**kwargs)
        self.session.add(instance)
        await self.session.flush()
        await self.session.refresh(instance)
        return instance

    async def update(self, instance: ModelType, **kwargs: Any) -> ModelType:
        """Update fields of an existing model instance."""
        for key, value in kwargs.items():
            if hasattr(instance, key):
                setattr(instance, key, value)
        await self.session.flush()
        await self.session.refresh(instance)
        return instance

    async def delete_by_id(self, id_: int) -> bool:
        """Delete a record by primary key."""
        result = await self.session.execute(
            delete(self.model).where(self.model.id == id_)  # type: ignore[attr-defined]
        )
        await self.session.flush()
        return (result.rowcount or 0) > 0
