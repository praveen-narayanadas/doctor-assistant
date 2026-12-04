"""Repository for Appointment domain."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import TYPE_CHECKING

from sqlalchemy import and_, select

from app.repositories.base import BaseRepository
from app.schemas.database import Appointment, AppointmentStatus

if TYPE_CHECKING:
    import uuid


class AppointmentRepository(BaseRepository):
    """Repository for Appointment operations."""

    model = Appointment

    async def find_by_patient(
        self,
        patient_id: int,
        limit: int = 50,
        offset: int = 0,
    ) -> list[Appointment]:
        """Find appointments for a patient."""
        stmt = (
            select(Appointment)
            .where(Appointment.patient_id == patient_id)
            .order_by(Appointment.created_at.desc())
            .limit(limit)
            .offset(offset)
        )

        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def find_active_by_patient(self, patient_id: int) -> list[Appointment]:
        """Find active (non-cancelled, non-completed) appointments for a patient."""
        stmt = (
            select(Appointment)
            .where(
                and_(
                    Appointment.patient_id == patient_id,
                    Appointment.status.in_(
                        [AppointmentStatus.CONFIRMED, AppointmentStatus.COMPLETED]
                    ),
                )
            )
            .order_by(Appointment.created_at.desc())
        )

        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def find_by_doctor_and_status(
        self, doctor_id: int, status: AppointmentStatus
    ) -> list[Appointment]:
        """Find appointments by doctor and status."""
        stmt = (
            select(Appointment)
            .where(
                and_(
                    Appointment.doctor_id == doctor_id,
                    Appointment.status == status,
                )
            )
            .order_by(Appointment.created_at.desc())
        )

        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def find_by_reference(self, reference: str) -> Appointment | None:
        """Find appointment by reference number."""
        stmt = select(Appointment).where(Appointment.reference == reference)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def find_by_idempotency_key(
        self, patient_id: int, idempotency_key: uuid.UUID
    ) -> Appointment | None:
        """Find appointment by patient and idempotency key."""
        stmt = select(Appointment).where(
            and_(
                Appointment.patient_id == patient_id,
                Appointment.idempotency_key == idempotency_key,
            )
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def find_by_slot_and_active(self, slot_id: int) -> Appointment | None:
        """Find confirmed appointment for a slot."""
        stmt = select(Appointment).where(
            and_(
                Appointment.slot_id == slot_id,
                Appointment.status == AppointmentStatus.CONFIRMED,
            )
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def create_with_reference(
        self,
        appointment: Appointment,
        reference: str,
    ) -> Appointment:
        """Create appointment with generated reference."""
        appointment.reference = reference
        self.session.add(appointment)
        await self.session.flush()
        return appointment

    async def cancel_by_patient(
        self,
        appointment_id: int,
        patient_id: int,
        reason_code: str | None = None,
    ) -> Appointment | None:
        """Cancel appointment (patient action only)."""
        stmt = (
            select(Appointment)
            .where(
                and_(
                    Appointment.appointment_id == appointment_id,
                    Appointment.patient_id == patient_id,
                    Appointment.status == AppointmentStatus.CONFIRMED,
                )
            )
            .with_for_update()
        )

        result = await self.session.execute(stmt)
        appointment = result.scalar_one_or_none()

        if appointment:
            appointment.status = AppointmentStatus.CANCELLED
            appointment.cancelled_at = datetime.now(tz=UTC)
            appointment.reason_code = reason_code
            await self.session.flush()

        return appointment

    async def reschedule(
        self,
        appointment_id: int,
        new_slot_id: int,
        patient_id: int | None = None,
    ) -> Appointment | None:
        """Reschedule appointment to new slot."""
        from app.schemas.database import DoctorSlot, SlotStatus

        # Get appointment with lock
        stmt = (
            select(Appointment)
            .where(
                and_(
                    Appointment.appointment_id == appointment_id,
                    Appointment.status == AppointmentStatus.CONFIRMED,
                )
            )
            .with_for_update()
        )

        result = await self.session.execute(stmt)
        appointment = result.scalar_one_or_none()

        if not appointment:
            return None

        # Verify patient ownership if provided
        if patient_id is not None and appointment.patient_id != patient_id:
            return None

        # Check new slot availability
        slot_stmt = (
            select(DoctorSlot)
            .where(
                and_(
                    DoctorSlot.slot_id == new_slot_id,
                    DoctorSlot.status == SlotStatus.AVAILABLE,
                )
            )
            .with_for_update()
        )

        slot_result = await self.session.execute(slot_stmt)
        new_slot = slot_result.scalar_one_or_none()

        if not new_slot:
            return None

        # Release old slot
        old_slot_id = appointment.slot_id

        # Reserve new slot
        new_slot.status = SlotStatus.BOOKED
        appointment.slot_id = new_slot_id

        # Release old slot
        old_slot_stmt = (
            select(DoctorSlot).where(DoctorSlot.slot_id == old_slot_id).with_for_update()
        )
        old_slot_result = await self.session.execute(old_slot_stmt)
        old_slot = old_slot_result.scalar_one_or_none()
        if old_slot:
            old_slot.status = SlotStatus.AVAILABLE

        await self.session.flush()
        return appointment
