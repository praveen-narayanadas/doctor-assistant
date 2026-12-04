"""Use case for rescheduling appointments."""

from __future__ import annotations

from typing import TYPE_CHECKING

from app.schemas.database import Appointment, AppointmentStatus, DoctorSlot, SlotStatus

if TYPE_CHECKING:
    from app.infrastructure.unit_of_work import UnitOfWork


class RescheduleAppointment:
    """Use case for rescheduling appointments."""

    def __init__(self, uow: UnitOfWork):
        self.uow = uow

    async def execute(
        self,
        appointment_id: int,
        new_slot_id: int,
        patient_id: int,
        *,
        confirmation: bool,
    ) -> Appointment:
        """Reschedule an appointment to a new slot."""
        if not confirmation:
            msg = "Confirmation is required to reschedule an appointment"
            raise ValueError(msg)

        appointment = await self._get_and_validate_ownership(
            appointment_id=appointment_id,
            patient_id=patient_id,
        )

        if appointment.status == AppointmentStatus.CANCELLED:
            from app.exceptions import AppointmentNotFoundError

            msg = "Cannot reschedule a cancelled appointment"
            raise AppointmentNotFoundError(msg)

        old_slot = None
        if appointment.slot_id:
            old_slot = await self.uow.slots.find_by_id(appointment.slot_id)

        new_slot = await self._validate_new_slot(new_slot_id)

        if new_slot.status != SlotStatus.AVAILABLE:
            from app.exceptions import SlotUnavailableError

            msg = "Selected slot is no longer available"
            raise SlotUnavailableError(msg)

        if old_slot:
            old_slot.status = SlotStatus.AVAILABLE

        new_slot.status = SlotStatus.BOOKED

        appointment.slot_id = new_slot_id

        self.uow.appointments.session.add(appointment)
        if old_slot:
            self.uow.slots.session.add(old_slot)
        self.uow.slots.session.add(new_slot)

        await self.uow.appointments.session.flush()

        await self._add_outbox_event(
            event_type="appointment_rescheduled",
            old_slot_id=old_slot.slot_id if old_slot else None,
            new_slot_id=new_slot.slot_id,
            appointment=appointment,
        )

        return appointment

    async def _get_and_validate_ownership(
        self,
        appointment_id: int,
        patient_id: int,
    ) -> Appointment:
        """Get appointment and verify patient ownership."""
        from sqlalchemy import select

        stmt = (
            select(Appointment)
            .where(
                Appointment.appointment_id == appointment_id,
                Appointment.patient_id == patient_id,
            )
            .with_for_update()
        )

        result = await self.uow.appointments.session.execute(stmt)
        return result.scalar_one_or_none()

    async def _validate_new_slot(self, slot_id: int) -> DoctorSlot:
        """Validate and get the new slot."""
        from sqlalchemy import select

        stmt = select(DoctorSlot).where(DoctorSlot.slot_id == slot_id).with_for_update()

        result = await self.uow.slots.session.execute(stmt)
        slot = result.scalar_one_or_none()

        if not slot:
            from app.exceptions import AppointmentNotFoundError

            msg = "Invalid slot ID"
            raise AppointmentNotFoundError(msg)

        return slot

    async def _add_outbox_event(
        self,
        event_type: str,
        appointment: Appointment,
        old_slot_id: int | None,
        new_slot_id: int,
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
                "old_slot_id": old_slot_id,
                "new_slot_id": new_slot_id,
            },
            published_at=None,
        )
        self.uow.outbox.session.add(event)
