"""Prompt builder for conversational AI."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from app.schemas.database import Doctor, DoctorSlot, Message


class PromptBuilder:
    """Builds prompts for the AI assistant."""

    SYSTEM_PROMPT = """You are a helpful doctor appointment assistant. Your goal is to help patients
schedule, reschedule, and cancel doctor appointments through natural conversation.

You have access to tools that allow you to:
- Search for doctors by specialty and location
- Check doctor availability for specific date ranges
- Book appointments for specific time slots
- Cancel appointments
- Reschedule appointments to different slots
- Recommend medical specialties based on symptoms

When using tools:
- Always validate parameters before calling tools
- Provide clear feedback to the user about next steps
- Never book appointments without explicit patient confirmation
- Handle errors gracefully and explain issues to patients

Always be empathetic and professional in your responses."""

    APPOINTMENT_CONFIRMATION_TEXT = (
        "Please confirm that you would like to proceed with booking this appointment."
    )
    CANCELLATION_CONFIRMATION_TEXT = (
        "Please confirm that you would like to cancel this appointment."
    )
    RESCHEDULE_CONFIRMATION_TEXT = (
        "Please confirm that you would like to reschedule this appointment to the new slot."
    )

    def build_conversation_prompt(
        self,
        messages: list[Message],
        patient_context: dict[str, Any] | None = None,
    ) -> list[dict[str, Any]]:
        """Build a conversation prompt from message history."""
        prompt_messages = []

        prompt_messages.append(
            {
                "role": "system",
                "content": self.SYSTEM_PROMPT,
            }
        )

        for msg in messages[-20:]:
            prompt_messages.append(
                {
                    "role": msg.role.value,
                    "content": msg.content,
                }
            )

        if patient_context:
            intro = f"\n\nPatient context: {patient_context}"
            if prompt_messages:
                prompt_messages[0]["content"] += intro

        return prompt_messages

    def build_appointment_context(
        self,
        appointment: Any,
    ) -> str:
        """Build context string for an appointment."""
        scheduled = (
            appointment.scheduled_at.isoformat() if appointment.scheduled_at else "Not scheduled"
        )
        return f"""
Appointment details:
- Reference: {appointment.reference}
- Doctor ID: {appointment.doctor_id}
- Slot ID: {appointment.slot_id}
- Status: {appointment.status.value}
- Scheduled at: {scheduled}
"""

    def build_doctor_context(
        self,
        doctor: Doctor,
        locations: list | None = None,
    ) -> str:
        """Build context string for a doctor."""
        context = f"""
Doctor details:
- Name: {doctor.display_name or f"{doctor.first_name} {doctor.last_name}"}
- Specialty: {doctor.specialty}
- Department: {doctor.department}
- Experience: {doctor.experience_years} years
- Rating: {doctor.rating}
"""
        if locations:
            loc_names = [loc.name for loc in locations]
            context += f"- Locations: {', '.join(loc_names)}\n"

        return context

    def build_slot_context(
        self,
        slot: DoctorSlot,
    ) -> str:
        """Build context string for a time slot."""
        return f"""
Slot details:
- Slot ID: {slot.slot_id}
- Start: {slot.start_at.isoformat() if slot.start_at else "Unknown"}
- End: {slot.end_at.isoformat() if slot.end_at else "Unknown"}
- Mode: {slot.mode.value}
- Status: {slot.status.value}
"""
