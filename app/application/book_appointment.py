"""Use case for booking appointments."""

from __future__ import annotations

import hashlib
import uuid
from datetime import UTC, datetime
from typing import TYPE_CHECKING

from app.schemas.database import Appointment, AppointmentStatus, SlotStatus

if TYPE_CHECKING:
    from app.infrastructure.unit_of_work import UnitOfWork


class BookAppointment:
    """Use case for booking appointments."""

    def __init__(self, uow: UnitOfWork):
        self.uow = uow

    async def execute(
        self,
        doctor_id: int,
        slot_id: int,
        patient_id: int,
        *,
        confirmation: bool,
    ) -> Appointment:
        """Book an appointment with a doctor for a slot."""
        msg = "Confirmation is required to book an appointment"
        if not confirmation:
            raise ValueError(msg)

        slot = await self.uow.slots.find_by_id(slot_id)

        if slot is None:
            err_msg = "Slot not found"
            from app.exceptions import AppointmentNotFoundError

            raise AppointmentNotFoundError(err_msg)

        if slot.status != SlotStatus.AVAILABLE:
            err_msg = "Selected slot is no longer available"
            from app.exceptions import SlotUnavailableError

            raise SlotUnavailableError(err_msg)

        appointment_ref = f"APT-{datetime.now(tz=UTC).year}-{uuid.uuid4().hex[:6].upper()}"

        hash_input = f"{patient_id}:{slot_id}:{appointment_ref}"
        request_hash = hashlib.sha256(hash_input.encode()).hexdigest()

        appointment = Appointment(
            doctor_id=doctor_id,
            slot_id=slot_id,
            patient_id=patient_id,
            reference=appointment_ref,
            status=AppointmentStatus.CONFIRMED,
            idempotency_key=uuid.uuid4(),
            request_hash=request_hash,
        )

        slot.status = SlotStatus.BOOKED

        self.uow.appointments.session.add(appointment)
        self.uow.appointments.session.add(slot)

        await self.uow.appointments.session.flush()

        await self._add_outbox_event(
            event_type="appointment_booked",
            appointment=appointment,
        )

        return appointment

    async def _add_outbox_event(
        self,
        event_type: str,
        appointment: Appointment,
    ) -> None:
        """Add an outbox event for notification."""
        from app.schemas.database import OutboxEvent

        event = OutboxEvent(
            event_type=event_type,
            aggregate_type="appointment",
            aggregate_id=appointment.appointment_id,
            payload={
                "appointment_id": appointment.appointment_id,
                "patient_id": appointment.patient_id,
                "doctor_id": appointment.doctor_id,
                "reference": appointment.reference,
            },
            published_at=None,
        )
        self.uow.outbox.session.add(event)
