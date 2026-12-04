"""Repository for AppointmentAudit domain."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import TYPE_CHECKING

from sqlalchemy import select

from app.repositories.base import BaseRepository
from app.schemas.database import AppointmentAudit

if TYPE_CHECKING:
    import uuid


class AuditRepository(BaseRepository):
    """Repository for AppointmentAudit operations."""

    model = AppointmentAudit

    async def find_by_appointment(
        self,
        appointment_id: int,
        limit: int = 100,
    ) -> list[AppointmentAudit]:
        """Find audit entries for an appointment."""
        stmt = (
            select(AppointmentAudit)
            .where(AppointmentAudit.appointment_id == appointment_id)
            .order_by(AppointmentAudit.created_at.desc())
            .limit(limit)
        )

        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def find_by_actor(
        self,
        actor_subject: str,
        limit: int = 100,
    ) -> list[AppointmentAudit]:
        """Find audit entries by actor."""
        stmt = (
            select(AppointmentAudit)
            .where(AppointmentAudit.actor_subject == actor_subject)
            .order_by(AppointmentAudit.created_at.desc())
            .limit(limit)
        )

        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def find_by_action(
        self,
        action: str,
        limit: int = 50,
    ) -> list[AppointmentAudit]:
        """Find audit entries by action type."""
        stmt = (
            select(AppointmentAudit)
            .where(AppointmentAudit.action == action)
            .order_by(AppointmentAudit.created_at.desc())
            .limit(limit)
        )

        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def find_recent(
        self,
        hours: int = 24,
    ) -> list[AppointmentAudit]:
        """Find audit entries from the last N hours."""
        cutoff = datetime.now(tz=UTC) - timedelta(hours=hours)

        stmt = (
            select(AppointmentAudit)
            .where(AppointmentAudit.created_at >= cutoff)
            .order_by(AppointmentAudit.created_at.desc())
        )

        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def log_audit_event(  # noqa: PLR0913, PLR0917
        self,
        appointment_id: int,
        actor_subject: str,
        action: str,
        old_values: dict | None = None,
        new_values: dict | None = None,
        correlation_id: uuid.UUID | None = None,
    ) -> AppointmentAudit:
        """Create an audit log entry."""
        audit = AppointmentAudit(
            appointment_id=appointment_id,
            actor_subject=actor_subject,
            action=action,
            old_values=old_values,
            new_values=new_values,
            correlation_id=correlation_id,
        )
        self.session.add(audit)
        await self.session.flush()
        return audit
