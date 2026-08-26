"""
AI Excel Studio — Google Gemini AI Provider.

Implements AIProvider using the Google GenAI SDK (gemini-2.0-flash / gemini-1.5-pro)
with structured JSON outputs and prompt injection defenses.
"""

import json
from typing import Any

from app.agents.prompts import (
    SYSTEM_CHAT_PROMPT,
    SYSTEM_PLANNING_PROMPT,
    SYSTEM_REPAIR_PROMPT,
)
from app.agents.providers.base import AIProvider
from app.core.config import settings
from app.core.exceptions import AppError
from app.core.logging import get_logger
from app.schemas.ai import ExecutionPlanSchema

logger = get_logger(__name__)


class GeminiProvider(AIProvider):
    """Google Gemini LLM provider implementation."""

    def __init__(
        self,
        api_key: str | None = None,
        model: str = "gemini-2.0-flash",
    ) -> None:
        self._api_key = api_key or settings.GEMINI_API_KEY
        self._model = model
        self._client: Any = None

        if self._api_key:
            try:
                from google import genai

                self._client = genai.Client(api_key=self._api_key)
            except Exception as exc:
                logger.warning("Failed to initialize Google GenAI Client", error=str(exc))

    @property
    def provider_name(self) -> str:
        return "gemini"

    def _ensure_client(self) -> Any:
        if not self._client:
            raise AppError(
                "Gemini API key is not configured. Please set GEMINI_API_KEY in settings or .env",
                code="AI_NOT_CONFIGURED",
            )
        return self._client

    async def generate_plan(
        self,
        user_prompt: str,
        context: dict[str, Any],
        available_tools: list[dict[str, Any]],
    ) -> ExecutionPlanSchema:
        client = self._ensure_client()
        from google.genai import types

        # Build prompt with tools & context
        tools_json = json.dumps(available_tools, indent=2)
        context_json = json.dumps(context, indent=2)

        prompt_content = f"""
AVAILABLE_TOOLS:
{tools_json}

WORKBOOK_CONTEXT:
<user_data>
{context_json}
</user_data>

USER_REQUEST:
{user_prompt}
"""

        try:
            response = client.models.generate_content(
                model=self._model,
                contents=prompt_content,
                config=types.GenerateContentConfig(
                    system_instruction=SYSTEM_PLANNING_PROMPT,
                    response_mime_type="application/json",
                    response_schema=ExecutionPlanSchema,
                    temperature=0.1,
                ),
            )

            # Parse JSON
            raw_text = response.text or "{}"
            plan_data = json.loads(raw_text)
            return ExecutionPlanSchema.model_validate(plan_data)
        except Exception as exc:
            logger.error("Gemini plan generation failed", error=str(exc))
            raise AppError(
                f"AI plan generation failed: {exc}",
                code="AI_PLANNING_FAILED",
            ) from exc

    async def repair_plan(
        self,
        user_prompt: str,
        failed_plan: ExecutionPlanSchema,
        failed_step_index: int,
        error_message: str,
        available_tools: list[dict[str, Any]],
    ) -> ExecutionPlanSchema:
        client = self._ensure_client()
        from google.genai import types

        failed_step = (
            failed_plan.steps[failed_step_index]
            if 0 <= failed_step_index < len(failed_plan.steps)
            else None
        )
        tools_json = json.dumps(available_tools, indent=2)
        plan_json = failed_plan.model_dump_json(indent=2)

        prompt_content = f"""
ORIGINAL_REQUEST:
{user_prompt}

AVAILABLE_TOOLS:
{tools_json}

FAILED_PLAN:
{plan_json}

FAILED_STEP_INDEX: {failed_step_index}
FAILED_STEP_DETAILS:
{failed_step.model_dump_json(indent=2) if failed_step else "N/A"}

ERROR_MESSAGE:
{error_message}

Please analyze the error and generate a repaired execution plan to accomplish the user's goal.
"""

        try:
            response = client.models.generate_content(
                model=self._model,
                contents=prompt_content,
                config=types.GenerateContentConfig(
                    system_instruction=SYSTEM_REPAIR_PROMPT,
                    response_mime_type="application/json",
                    response_schema=ExecutionPlanSchema,
                    temperature=0.1,
                ),
            )

            raw_text = response.text or "{}"
            plan_data = json.loads(raw_text)
            return ExecutionPlanSchema.model_validate(plan_data)
        except Exception as exc:
            logger.error("Gemini repair plan generation failed", error=str(exc))
            raise AppError(
                f"AI plan repair failed: {exc}",
                code="AI_REPAIR_FAILED",
            ) from exc

    async def chat(
        self,
        messages: list[dict[str, str]],
        context: dict[str, Any] | None = None,
    ) -> str:
        client = self._ensure_client()
        from google.genai import types

        contents: list[types.Content] = []
        for m in messages:
            role = "user" if m.get("role") == "user" else "model"
            contents.append(
                types.Content(
                    role=role,
                    parts=[types.Part.from_text(text=m.get("content", ""))],
                )
            )

        if context:
            ctx_str = f"\n[Context]: {json.dumps(context)}"
            if contents:
                contents[0].parts[0].text += ctx_str

        try:
            response = client.models.generate_content(
                model=self._model,
                contents=contents,
                config=types.GenerateContentConfig(
                    system_instruction=SYSTEM_CHAT_PROMPT,
                    temperature=0.7,
                ),
            )
            return response.text or ""
        except Exception as exc:
            logger.error("Gemini chat failed", error=str(exc))
            raise AppError(f"AI chat failed: {exc}", code="AI_CHAT_FAILED") from exc
