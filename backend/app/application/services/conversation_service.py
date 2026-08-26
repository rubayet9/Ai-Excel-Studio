"""
AI Excel Studio — AI Conversation Service.

Manages conversational message history per project.
"""

from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.agents.providers.base import AIProvider
from app.agents.providers.factory import ProviderFactory
from app.infrastructure.database.models.ai import AIConversation, AIMessage


class ConversationService:
    """Service for AI conversation threads and chat messages."""

    def __init__(
        self,
        session: AsyncSession,
        provider: AIProvider | None = None,
    ) -> None:
        self.session = session
        self.provider = provider or ProviderFactory.get_provider()

    async def get_or_create_conversation(
        self,
        project_id: int,
        title: str = "New Chat",
    ) -> AIConversation:
        """Get the latest conversation or create a new one."""
        result = await self.session.execute(
            select(AIConversation)
            .options(selectinload(AIConversation.messages))
            .where(AIConversation.project_id == project_id)
            .order_by(AIConversation.updated_at.desc())
            .limit(1)
        )
        conv = result.scalar_one_or_none()
        if conv:
            return conv

        conv = AIConversation(
            project_id=project_id,
            provider=self.provider.provider_name,
            model="gemini-2.0-flash",
            title=title,
        )
        self.session.add(conv)
        await self.session.commit()
        await self.session.refresh(conv)
        return conv

    async def send_message(
        self,
        conversation_id: int,
        user_message: str,
        context: dict[str, Any] | None = None,
    ) -> tuple[AIMessage, AIMessage]:
        """
        Add a user message, query the AI provider, and record the assistant's reply.

        Returns (user_msg, assistant_msg).
        """
        # Save user message
        user_msg = AIMessage(
            conversation_id=conversation_id,
            role="user",
            content=user_message,
        )
        self.session.add(user_msg)
        await self.session.commit()

        # Load message history
        result = await self.session.execute(
            select(AIMessage)
            .where(AIMessage.conversation_id == conversation_id)
            .order_by(AIMessage.id.asc())
        )
        history = result.scalars().all()
        formatted_messages = [
            {"role": m.role, "content": m.content} for m in history
        ]

        # Generate response
        assistant_content = await self.provider.chat(
            messages=formatted_messages,
            context=context,
        )

        assistant_msg = AIMessage(
            conversation_id=conversation_id,
            role="assistant",
            content=assistant_content,
        )
        self.session.add(assistant_msg)
        await self.session.commit()
        await self.session.refresh(assistant_msg)

        return user_msg, assistant_msg

    async def get_conversation_with_messages(
        self,
        conversation_id: int,
    ) -> AIConversation | None:
        """Fetch a conversation with all messages."""
        result = await self.session.execute(
            select(AIConversation)
            .options(selectinload(AIConversation.messages))
            .where(AIConversation.id == conversation_id)
        )
        return result.scalar_one_or_none()
