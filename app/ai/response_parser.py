"""Response parser for AI-generated content."""

from __future__ import annotations

import json
import logging
import re
from typing import Any

from app.exceptions import ValidationError

logger = logging.getLogger(__name__)


class ResponseParser:
    """Parses and validates AI responses."""

    APPOINTMENT_PATTERN = r"\bAPT-\d{4}-\d{6}\b"
    PHONE_PATTERN = r"\b\+?\d{1,3}[-.\s]?\(?\d{1,4}\)?[-.\s]?\d{1,4}[-.\s]?\d{1,4}\b"
    EMAIL_PATTERN = r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b"

    def __init__(self, *, strict_mode: bool = True) -> None:
        self.strict_mode = strict_mode

    def parse_text_response(self, response: str) -> dict[str, Any]:
        """Parse a plain text response."""
        if not response:
            return {"text": "", "has_appointment_ref": False}

        cleaned = self._clean_response(response)

        return {
            "text": cleaned,
            "has_appointment_ref": bool(re.search(self.APPOINTMENT_PATTERN, cleaned)),
            "phone_numbers": re.findall(self.PHONE_PATTERN, cleaned),
            "emails": re.findall(self.EMAIL_PATTERN, cleaned),
        }

    def parse_tool_calls(self, tool_calls: list[dict[str, Any]] | None) -> list[dict[str, Any]]:
        """Parse and validate tool calls from AI response."""
        if not tool_calls:
            return []

        parsed_calls = []
        for call in tool_calls:
            try:
                parsed = self._parse_single_tool_call(call)
                if parsed:
                    parsed_calls.append(parsed)
            except Exception as e:
                logger.warning(f"Failed to parse tool call: {e}")
                continue

        return parsed_calls

    def _parse_single_tool_call(self, call: dict[str, Any]) -> dict[str, Any] | None:
        """Parse a single tool call."""
        if not isinstance(call, dict):
            return None

        name = call.get("name")
        if not name:
            return None

        arguments = call.get("arguments", {})
        if isinstance(arguments, str):
            try:
                arguments = json.loads(arguments)
            except json.JSONDecodeError:
                if self.strict_mode:
                    msg = f"Invalid arguments for tool {name}"
                    raise ValidationError(msg) from None
                arguments = {}

        allowed_tools = [
            "search_doctors",
            "check_availability",
            "book_appointment",
            "cancel_appointment",
            "reschedule_appointment",
            "recommend_specialty",
        ]

        if name not in allowed_tools:
            logger.warning(f"Unknown tool called: {name}")
            return None

        return {
            "name": name,
            "arguments": arguments,
        }

    def _clean_response(self, text: str) -> str:
        """Clean response text."""
        cleaned = text.strip()

        cleaned = re.sub(r"\n{3,}", "\n\n", cleaned)

        return re.sub(r"\s+$", "", cleaned, flags=re.MULTILINE)

    def extract_intent(self, text: str) -> str | None:
        """Extract user intent from text."""
        text_lower = text.lower()

        if any(word in text_lower for word in ["book", "schedule", "appointment"]):
            return "book_appointment"
        if any(word in text_lower for word in ["cancel", "cancelled"]):
            return "cancel_appointment"
        if any(word in text_lower for word in ["reschedule", "change time"]):
            return "reschedule_appointment"
        if any(word in text_lower for word in ["search", "find", "doctor", "specialist"]):
            return "search_doctors"
        if any(word in text_lower for word in ["symptom", "pain", "ache", "feel"]):
            return "recommend_specialty"

        return None

    def extract_doctor_info(self, text: str) -> dict[str, Any]:
        """Extract doctor information from text."""
        return {
            "specialty": self._extract_specialty(text),
            "location": self._extract_location(text),
        }

    def _extract_specialty(self, text: str) -> str | None:
        """Extract medical specialty from text."""
        specialties = [
            "cardiologist",
            "dermatologist",
            "pediatrician",
            "orthopedic",
            "neurologist",
            "psychiatrist",
            "gynecologist",
            "urologist",
            "radiologist",
            "oncologist",
            "endocrinologist",
            "gastroenterologist",
        ]

        text_lower = text.lower()
        for specialty in specialties:
            if specialty in text_lower:
                return specialty

        return None

    def _extract_location(self, text: str) -> str | None:
        """Extract location from text."""
        locations = ["downtown", "uptown", "north", "south", "east", "west"]

        text_lower = text.lower()
        for location in locations:
            if location in text_lower:
                return location

        return None
