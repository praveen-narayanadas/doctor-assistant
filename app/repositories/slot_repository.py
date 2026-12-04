"""Repository for DoctorSlot domain."""

from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import and_, select

from app.repositories.base import BaseRepository
from app.schemas.database import DoctorSlot, SlotStatus

if TYPE_CHECKING:
    from datetime import datetime


class SlotRepository(BaseRepository):
    """Repository for DoctorSlot operations."""

    model = DoctorSlot

    async def find_available_by_doctor(
        self, doctor_id: int, date_from: datetime, date_to: datetime
    ) -> list[DoctorSlot]:
        """Find available slots for a doctor within a date range."""
        stmt = (
            select(DoctorSlot)
            .where(
                and_(
                    DoctorSlot.doctor_id == doctor_id,
                    DoctorSlot.start_at >= date_from,
                    DoctorSlot.start_at <= date_to,
                    DoctorSlot.status == SlotStatus.AVAILABLE,
                )
            )
            .order_by(DoctorSlot.start_at)
        )

        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def find_by_doctor_and_date(
        self, doctor_id: int, target_date: datetime
    ) -> list[DoctorSlot]:
        """Find all slots for a doctor on a specific date."""

        start_of_day = target_date.replace(hour=0, minute=0, second=0, microsecond=0)
        end_of_day = start_of_day.replace(hour=23, minute=59, second=59)

        stmt = (
            select(DoctorSlot)
            .where(
                and_(
                    DoctorSlot.doctor_id == doctor_id,
                    DoctorSlot.start_at >= start_of_day,
                    DoctorSlot.start_at <= end_of_day,
                )
            )
            .order_by(DoctorSlot.start_at)
        )

        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def find_available_by_doctor_and_date_range(
        self,
        doctor_id: int,
        date_from: datetime,
        date_to: datetime,
    ) -> list[DoctorSlot]:
        """Find available slots for a doctor within a date range."""
        stmt = (
            select(DoctorSlot)
            .where(
                and_(
                    DoctorSlot.doctor_id == doctor_id,
                    DoctorSlot.start_at >= date_from,
                    DoctorSlot.start_at <= date_to,
                    DoctorSlot.status == SlotStatus.AVAILABLE,
                )
            )
            .order_by(DoctorSlot.start_at)
        )

        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def find_by_id(self, slot_id: int) -> DoctorSlot | None:
        """Find a slot by ID."""
        stmt = select(DoctorSlot).where(DoctorSlot.slot_id == slot_id)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def reserve_slot(self, slot_id: int) -> DoctorSlot | None:
        """Reserve a slot (set status to booked)."""
        stmt = (
            select(DoctorSlot)
            .where(DoctorSlot.slot_id == slot_id, DoctorSlot.status == SlotStatus.AVAILABLE)
            .with_for_update()
        )
        result = await self.session.execute(stmt)
        slot = result.scalar_one_or_none()

        if slot:
            slot.status = SlotStatus.BOOKED
            await self.session.flush()

        return slot
