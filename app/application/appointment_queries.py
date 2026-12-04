"""Appointment query use cases."""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from app.infrastructure.unit_of_work import UnitOfWork
    from app.schemas.database import Appointment


class GetPatientAppointments:
    """Query use case for getting patient appointments."""

    def __init__(self, uow: UnitOfWork):
        self.uow = uow

    async def execute(
        self,
        patient_id: int,
        limit: int = 10,
    ) -> list[Appointment]:
        """Get appointments for a patient."""
        return await self.uow.appointments.find_active_by_patient(patient_id)


class GetPatientUpcomingAppointments:
    """Query use case for getting patient's upcoming appointments."""

    def __init__(self, uow: UnitOfWork):
        self.uow = uow

    async def execute(
        self,
        patient_id: int,
        limit: int = 10,
    ) -> list[Appointment]:
        """Get confirmed appointments for a patient."""
        stmt = (
            "SELECT * FROM appointments "
            "WHERE patient_id = :patient_id "
            "AND status = 'confirmed' "
            "AND scheduled_at > :now "
            "ORDER BY scheduled_at ASC "
            "LIMIT :limit"
        )

        result = await self.uow.appointments.session.execute(
            stmt,
            {"patient_id": patient_id, "now": datetime.now(datetime.UTC), "limit": limit},
        )
        return result.fetchall()
