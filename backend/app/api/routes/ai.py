"""
AI Excel Studio — AI Planning & Chat API Routes.
"""

from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.orchestrator import AIOrchestrator
from app.api.dependencies import get_db_session
from app.application.services.conversation_service import ConversationService
from app.core.exceptions import AppError
from app.schemas.ai import AIConversationRead, AIMessageRead, ExecutionPlanSchema

router = APIRouter()


class PlanRequest(BaseModel):
    """Request schema for generating an AI execution plan."""

    project_id: int
    prompt: str = Field(min_length=1, max_length=5000)
    context: dict[str, Any] | None = None


class ChatRequest(BaseModel):
    """Request schema for conversational chat."""

    project_id: int
    conversation_id: int | None = None
    message: str = Field(min_length=1, max_length=5000)
    context: dict[str, Any] | None = None


@router.post("/ai/plan", response_model=ExecutionPlanSchema)
async def generate_plan(
    request: PlanRequest,
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> ExecutionPlanSchema:
    """Generate a structured execution plan from a user prompt."""
    orchestrator = AIOrchestrator()
    try:
        plan = await orchestrator.generate_and_validate_plan(
            user_prompt=request.prompt,
            context=request.context,
        )
        return plan
    except AppError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Plan generation error: {exc}",
        ) from exc


@router.post("/ai/chat", response_model=AIMessageRead)
async def chat_message(
    request: ChatRequest,
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> AIMessageRead:
    """Send a chat message to the AI copilot."""
    conv_service = ConversationService(session)
    if request.conversation_id:
        conv = await conv_service.get_conversation_with_messages(request.conversation_id)
        if not conv:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Conversation with ID {request.conversation_id} not found.",
            )
    else:
        conv = await conv_service.get_or_create_conversation(request.project_id)

    _, assistant_msg = await conv_service.send_message(
        conversation_id=conv.id,
        user_message=request.message,
        context=request.context,
    )

    return AIMessageRead.model_validate(assistant_msg)


@router.get("/ai/conversations/{project_id}", response_model=AIConversationRead)
async def get_project_conversation(
    project_id: int,
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> AIConversationRead:
    """Get active conversation thread for a project."""
    conv_service = ConversationService(session)
    conv = await conv_service.get_or_create_conversation(project_id)
    return AIConversationRead.model_validate(conv)
