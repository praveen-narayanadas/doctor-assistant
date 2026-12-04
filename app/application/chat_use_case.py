"""Chat use case for handling conversational interactions."""

from __future__ import annotations

import uuid
from typing import TYPE_CHECKING

from app.schemas.database import Conversation, Message, MessageRole

if TYPE_CHECKING:
    from app.infrastructure.unit_of_work import UnitOfWork


class ChatUseCase:
    """Use case for handling chat interactions."""

    def __init__(self, uow: UnitOfWork):
        self.uow = uow

    async def get_or_create_conversation(
        self,
        patient_id: int,
    ) -> Conversation:
        """Get or create an active conversation for a patient."""
        conv = await self.uow.conversations.find_active_by_patient(patient_id)

        if conv:
            return conv

        conv = Conversation(
            conversation_id=uuid.uuid4(),
            patient_id=patient_id,
            status="active",
        )
        self.uow.conversations.session.add(conv)
        await self.uow.conversations.session.flush()
        return conv

    async def get_context(
        self,
        conversation_id: uuid.UUID,
        limit: int = 10,
    ) -> list[Message]:
        """Get recent messages for context."""
        return await self.uow.messages.find_by_conversation(conversation_id, limit)

    async def add_user_message(
        self,
        conversation_id: uuid.UUID,
        content: str,
    ) -> Message:
        """Add a user message to conversation."""
        return await self.uow.messages.add_message(
            conversation_id=conversation_id,
            role=MessageRole.USER,
            content=content,
        )

    async def add_assistant_message(
        self,
        conversation_id: uuid.UUID,
        content: str,
        provider_response_id: str | None = None,
        token_count: int | None = None,
    ) -> Message:
        """Add an assistant message to conversation."""
        return await self.uow.messages.add_message(
            conversation_id=conversation_id,
            role=MessageRole.ASSISTANT,
            content=content,
            provider_response_id=provider_response_id,
            token_count=token_count,
        )

    async def close_conversation(
        self,
        conversation_id: uuid.UUID,
    ) -> Conversation | None:
        """Close an active conversation."""
        conv = await self.uow.conversations.close_conversation(conversation_id)
        if conv:
            await self.uow.commit()
        return conv

    async def commit(self) -> None:
        """Commit the current transaction."""
        await self.uow.commit()
