"""Use case for checking doctor availability."""

from __future__ import annotations

from typing import TYPE_CHECKING

from app.schemas.database import DoctorSlot, SlotStatus

if TYPE_CHECKING:
    from datetime import datetime

    from app.infrastructure.unit_of_work import UnitOfWork


class CheckAvailability:
    """Use case for checking doctor availability."""

    def __init__(self, uow: UnitOfWork):
        self.uow = uow

    async def execute(
        self,
        doctor_id: int,
        date_from: datetime,
        date_to: datetime,
    ) -> list[DoctorSlot]:
        """Get available slots for a doctor within a date range."""
        return await self.uow.slots.find_available_by_doctor_and_date_range(
            doctor_id=doctor_id,
            date_from=date_from,
            date_to=date_to,
        )

    async def get_slots_by_date(
        self,
        doctor_id: int,
        target_date: datetime,
    ) -> list[DoctorSlot]:
        """Get all slots for a doctor on a specific date."""
        slots = await self.uow.slots.find_by_doctor_and_date(
            doctor_id=doctor_id,
            target_date=target_date,
        )
        return [s for s in slots if s.status == SlotStatus.AVAILABLE]
