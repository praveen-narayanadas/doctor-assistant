"""Token optimization for AI requests."""

from __future__ import annotations

import hashlib
from datetime import UTC, datetime
from typing import Any

from app.schemas.database import Message


class TokenOptimizer:
    """Optimizes token usage in AI requests."""

    MAX_MESSAGE_HISTORY = 50
    MAX_CONTEXT_LENGTH = 8000
    MAX_TOTAL_TOKENS = 120000
    MAX_SUMMARY_LENGTH = 500

    def __init__(self, max_messages: int = 50):
        self.max_messages = min(max_messages, self.MAX_MESSAGE_HISTORY)

    def optimize_messages(
        self,
        messages: list[Message],
        patient_context: dict[str, Any] | None = None,
    ) -> list[Message]:
        """Optimize message history for token efficiency."""
        if not messages:
            return []

        if len(messages) <= self.max_messages:
            return messages

        system_prompt = self._build_system_prompt(patient_context)
        summary_msg = Message(
            conversation_id=messages[0].conversation_id,
            role="assistant",
            content=(
                f"Summary of previous conversation: "
                f"{system_prompt.get('summary', 'Previous messages summarized.')}"
            ),
        )

        recent_messages = messages[-(self.max_messages - 1) :]

        return [summary_msg, *recent_messages]

    def _build_system_prompt(
        self,
        patient_context: dict[str, Any] | None = None,
    ) -> dict[str, str]:
        """Build a concise system prompt with optional context."""
        prompt = {
            "base": "You are a doctor appointment assistant.",
            "summary": "",
        }

        if patient_context:
            context_str = ", ".join(f"{k}={v}" for k, v in patient_context.items() if v is not None)
            if len(context_str) < self.MAX_SUMMARY_LENGTH:
                prompt["summary"] = context_str

        return prompt

    def estimate_tokens(self, text: str) -> int:
        """Estimate token count for text."""
        return len(text) // 4

    def hash_content(self, content: str) -> str:
        """Create a hash for caching purposes."""
        return hashlib.sha256(content.encode()).hexdigest()[:16]

    def can_use_cache(
        self,
        messages: list[Message],
        max_age_seconds: int = 300,
    ) -> bool:
        """Check if recent messages can use cached result."""
        if not messages:
            return False

        last_message = messages[-1]
        age = datetime.now(tz=UTC).timestamp() - last_message.created_at.timestamp()

        return age < max_age_seconds
