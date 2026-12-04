"""Chat API endpoints."""

import uuid
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Request

from app.ai.openai_responses_client import OpenAIResponsesClient
from app.application.chat_use_case import ChatUseCase
from app.repositories.unit_of_work import UnitOfWork

router = APIRouter()


def get_uow(request: Request) -> UnitOfWork:
    """Get unit of work from request state."""
    return request.state.uow


@router.post("/chat", tags=["Chat"])
async def chat_message(
    request: Request,
    message: dict[str, Any],
    uow: UnitOfWork = Depends(get_uow),  # noqa: B008
) -> dict:
    """Process a chat message and return the assistant response."""
    patient_id = message.get("patient_id")
    if not patient_id:
        raise HTTPException(status_code=401, detail="Patient authentication required")

    content = message.get("content", "")
    if not content:
        raise HTTPException(status_code=400, detail="Message content is required")

    chat_use_case = ChatUseCase(uow)
    openai_client = OpenAIResponsesClient()

    try:
        await uow.begin()

        conversation = await chat_use_case.get_or_create_conversation(patient_id)

        await chat_use_case.add_user_message(
            conversation_id=conversation.conversation_id,
            content=content,
        )

        recent_messages = await chat_use_case.get_context(
            conversation_id=conversation.conversation_id,
            limit=10,
        )

        response_text, tool_calls = await openai_client.generate_response(
            messages=recent_messages,
            instruction_prompt="",
            tools=[],
            max_tool_rounds=5,
        )

        assistant_message = await chat_use_case.add_assistant_message(
            conversation_id=conversation.conversation_id,
            content=response_text,
        )

        await uow.commit()

    except Exception:
        await uow.rollback()
        return {
            "data": {
                "reply": (
                    "I'm sorry, I'm having trouble responding right now. Please try again later."
                )
            },
            "meta": {"request_id": str(uuid.uuid4())},
        }

    return {
        "data": {
            "conversation_id": str(conversation.conversation_id),
            "message_id": str(assistant_message.message_id),
            "reply": response_text,
            "tool_calls": tool_calls,
        },
        "meta": {"request_id": str(uuid.uuid4())},
    }
