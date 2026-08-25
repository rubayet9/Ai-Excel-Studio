"""
AI Excel Studio — Settings & API Credentials Repositories.
"""

from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.infrastructure.database.models.setting import APICredential, AppSetting
from app.infrastructure.database.repositories.base import BaseRepository


class SettingsRepository:
    """Repository for key-value application settings."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get(self, key: str, default: str | None = None) -> str | None:
        """Fetch a setting value by key."""
        result = await self.session.execute(
            select(AppSetting).where(AppSetting.key == key)
        )
        setting = result.scalar_one_or_none()
        return setting.value_encrypted_or_plain if setting else default

    async def set(
        self,
        key: str,
        value: str | None,
        value_type: str = "string",
    ) -> AppSetting:
        """Set or update a setting value."""
        result = await self.session.execute(
            select(AppSetting).where(AppSetting.key == key)
        )
        setting = result.scalar_one_or_none()
        if setting:
            setting.value_encrypted_or_plain = value
            setting.value_type = value_type
        else:
            setting = AppSetting(
                key=key,
                value_encrypted_or_plain=value,
                value_type=value_type,
            )
            self.session.add(setting)
        await self.session.flush()
        await self.session.refresh(setting)
        return setting


class APICredentialRepository(BaseRepository[APICredential]):
    """Repository for managing external API keys securely."""

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(APICredential, session)

    async def get_by_provider(self, provider: str) -> APICredential | None:
        """Fetch the active credential for a specific provider."""
        result = await self.session.execute(
            select(APICredential)
            .where(APICredential.provider == provider)
            .order_by(APICredential.updated_at.desc())
            .limit(1)
        )
        return result.scalar_one_or_none()

    async def set_credential(
        self,
        provider: str,
        key_name: str,
        encrypted_value: str,
        metadata_json: dict[str, Any] | None = None,
    ) -> APICredential:
        """Create or update credential for a provider."""
        existing = await self.get_by_provider(provider)
        if existing:
            existing.key_name = key_name
            existing.encrypted_value = encrypted_value
            existing.metadata_json = metadata_json
            await self.session.flush()
            await self.session.refresh(existing)
            return existing

        return await self.create(
            provider=provider,
            key_name=key_name,
            encrypted_value=encrypted_value,
            metadata_json=metadata_json,
        )
