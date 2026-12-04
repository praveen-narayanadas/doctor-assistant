"""OpenAI Responses API client."""

from __future__ import annotations

import asyncio
import logging
from typing import Any

import httpx
from pydantic import BaseModel

from app.config import settings

logger = logging.getLogger(__name__)


class ToolCall(BaseModel):
    """Represents a tool call from OpenAI."""

    name: str
    arguments: dict[str, Any]


class OpenAIResponsesClient:
    """Client for OpenAI Responses API."""

    HTTP_SERVER_ERROR_THRESHOLD = 500

    def __init__(self, timeout: int = 30, max_retries: int = 2):
        self.timeout = timeout
        self.max_retries = max_retries
        self._client = httpx.AsyncClient(
            timeout=timeout,
            base_url="https://api.openai.com",
        )
        self._api_key = settings.openai_api_key

    async def generate_response(
        self,
        messages: list[dict[str, Any]],
        instruction_prompt: str = "",
        tools: list[dict[str, Any]] | None = None,
        max_tool_rounds: int = 5,
    ) -> tuple[str, list[dict[str, Any]] | None]:
        """Generate a response from OpenAI.

        Returns:
            Tuple of (response_text, tool_calls)
        """
        headers = {
            "Authorization": f"Bearer {self._api_key}",
            "Content-Type": "application/json",
        }

        payload = {
            "model": settings.openai_model,
            "instructions": instruction_prompt,
            "messages": messages,
        }

        if tools:
            payload["tools"] = tools

        for attempt in range(self.max_retries + 1):
            try:
                response = await self._client.post(
                    "/v1/responses",
                    headers=headers,
                    json=payload,
                )
                response.raise_for_status()
                result = response.json()

                response_text = result.get("output_text", "")
                tool_calls = result.get("tool_calls")

                return response_text, tool_calls

            except httpx.HTTPStatusError as e:
                is_server_error = e.response.status_code >= self.HTTP_SERVER_ERROR_THRESHOLD
                if is_server_error and attempt < self.max_retries:
                    logger.warning(
                        f"OpenAI API error (attempt {attempt + 1}): {e.response.status_code}"
                    )
                    await asyncio.sleep(2**attempt)
                    continue

                logger.error(f"OpenAI API error: {e.response.status_code}")
                raise

            except Exception as e:
                logger.error(f"Unexpected error calling OpenAI: {e}")
                msg = "AI_PROVIDER_ERROR"
                raise OSError(msg) from e

        return "Sorry, I'm experiencing issues with the AI service.", None

    async def close(self) -> None:
        """Close the HTTP client."""
        await self._client.aclose()

    async def __aenter__(self) -> OpenAIResponsesClient:
        return self

    async def __aexit__(self, *args) -> None:
        await self.close()
