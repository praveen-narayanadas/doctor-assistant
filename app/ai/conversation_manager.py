"""Conversation state management for multi-turn chat."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from app.schemas.database import Conversation, Message, MessageRole

if TYPE_CHECKING:
    import uuid


class ConversationManager:
    """Manages conversation state and context."""

    def __init__(self, conversation: Conversation | None = None):
        self.conversation = conversation
        self._messages: list[Message] = []
        self._context: dict[str, Any] = {}
        self._state: dict[str, Any] = {}

    @property
    def conversation_id(self) -> uuid.UUID | None:
        """Get the conversation ID."""
        return self.conversation.conversation_id if self.conversation else None

    @property
    def patient_id(self) -> int | None:
        """Get the patient ID."""
        return self.conversation.patient_id if self.conversation else None

    def add_message(self, role: MessageRole, content: str) -> Message:
        """Create and add a message to the conversation."""
        message = Message(
            conversation_id=self.conversation_id,
            role=role,
            content=content,
        )
        self._messages.append(message)
        return message

    def add_user_message(self, content: str) -> Message:
        """Add a user message."""
        return self.add_message(MessageRole.USER, content)

    def add_assistant_message(self, content: str) -> Message:
        """Add an assistant message."""
        return self.add_message(MessageRole.ASSISTANT, content)

    def get_messages(self, limit: int = 100) -> list[Message]:
        """Get recent messages."""
        return self._messages[-limit:]

    def set_context(self, key: str, value: Any) -> None:
        """Set context value."""
        self._context[key] = value

    def get_context(self, key: str, default: Any = None) -> Any:
        """Get context value."""
        return self._context.get(key, default)

    def set_state(self, key: str, value: Any) -> None:
        """Set conversation state."""
        self._state[key] = value

    def get_state(self, key: str, default: Any = None) -> Any:
        """Get conversation state."""
        return self._state.get(key, default)

    def has_active_appointment(self) -> bool:
        """Check if there's an active appointment in progress."""
        return self.get_state("has_active_appointment", default=False)

    def set_active_appointment(self, appointment_id: int) -> None:
        """Mark that an appointment action is in progress."""
        self.set_state("active_appointment_id", appointment_id)
        self.set_state("has_active_appointment", value=True)

    def clear_active_appointment(self) -> None:
        """Clear the active appointment state."""
        self._state.pop("active_appointment_id", None)
        self._state.pop("has_active_appointment", False)

    def to_dict(self) -> dict[str, Any]:
        """Convert conversation to dictionary."""
        if not self.conversation:
            return {}

        return {
            "conversation_id": str(self.conversation.conversation_id),
            "patient_id": self.conversation.patient_id,
            "status": self.conversation.status,
            "message_count": len(self._messages),
            "context": self._context.copy(),
            "state": self._state.copy(),
        }
