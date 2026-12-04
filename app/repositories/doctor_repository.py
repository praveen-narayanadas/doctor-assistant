"""Repository for Doctor domain."""

from __future__ import annotations

from sqlalchemy import and_, select

from app.repositories.base import BaseRepository
from app.schemas.database import Doctor


class DoctorRepository(BaseRepository):
    """Repository for Doctor operations."""

    model = Doctor

    async def find_by_specialty(self, specialty: str, active_only: bool = True) -> list[Doctor]:  # noqa: FBT002, FBT001
        """Find doctors by specialty."""
        stmt = select(Doctor).where(Doctor.specialty == specialty)
        if active_only:
            stmt = stmt.where(Doctor.active == True)  # noqa: E712
        stmt = stmt.order_by(Doctor.doctor_id)

        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def find_active(self) -> list[Doctor]:
        """Find all active doctors."""
        stmt = select(Doctor).where(Doctor.active == True).order_by(Doctor.doctor_id)  # noqa: E712
        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def find_by_specialty_and_location(
        self,
        specialty: str,
        location_id: int | None = None,
        limit: int = 10,
    ) -> list[Doctor]:
        """Find doctors by specialty and optional location."""
        from app.schemas.database import doctor_location_modes

        stmt = select(Doctor).where(Doctor.specialty == specialty, Doctor.active == True)  # noqa: E712

        if location_id is not None:
            subquery = select(doctor_location_modes.c.doctor_id).where(
                and_(
                    doctor_location_modes.c.location_id == location_id,
                    doctor_location_modes.c.mode != "video",  # Default mode filter
                )
            )
            stmt = stmt.where(Doctor.doctor_id.in_(subquery))

        stmt = stmt.order_by(Doctor.display_name).limit(limit)

        result = await self.session.execute(stmt)
        return result.scalars().all()
