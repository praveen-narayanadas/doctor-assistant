"""Repository for OutboxEvent domain."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import TYPE_CHECKING

from sqlalchemy import and_, select

from app.repositories.base import BaseRepository
from app.schemas.database import OutboxEvent

if TYPE_CHECKING:
    import uuid


MAX_RETRIES = 3


class OutboxRepository(BaseRepository):
    """Repository for OutboxEvent operations (Transactional Outbox pattern)."""

    model = OutboxEvent

    async def find_pending(
        self,
        limit: int = 100,
    ) -> list[OutboxEvent]:
        """Find pending outbox events ordered by creation time."""
        stmt = (
            select(OutboxEvent)
            .where(
                and_(
                    OutboxEvent.published_at.is_(None),
                    OutboxEvent.attempts < MAX_RETRIES,
                )
            )
            .order_by(OutboxEvent.created_at)
            .limit(limit)
        )

        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def mark_as_published(
        self,
        event_id: uuid.UUID,
    ) -> OutboxEvent | None:
        """Mark an event as published."""
        stmt = select(OutboxEvent).where(OutboxEvent.event_id == event_id)

        result = await self.session.execute(stmt)
        event = result.scalar_one_or_none()

        if event:
            event.published_at = datetime.now(tz=UTC)
            await self.session.flush()

        return event

    async def increment_attempt(
        self,
        event_id: uuid.UUID,
    ) -> OutboxEvent | None:
        """Increment the attempt counter for an event."""
        stmt = select(OutboxEvent).where(OutboxEvent.event_id == event_id)

        result = await self.session.execute(stmt)
        event = result.scalar_one_or_none()

        if event:
            event.attempts += 1
            event.next_attempt_at = datetime.now(tz=UTC)
            await self.session.flush()

        return event

    async def find_by_type(
        self,
        event_type: str,
        limit: int = 50,
    ) -> list[OutboxEvent]:
        """Find events by type."""
        stmt = (
            select(OutboxEvent)
            .where(OutboxEvent.event_type == event_type)
            .order_by(OutboxEvent.created_at.desc())
            .limit(limit)
        )

        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def delete_published(
        self,
        before: datetime,
    ) -> int:
        """Delete published events older than a date (cleanup)."""
        from sqlalchemy import delete

        stmt = delete(OutboxEvent).where(
            and_(
                OutboxEvent.published_at.is_not(None),
                OutboxEvent.published_at < before,
            )
        )

        result = await self.session.execute(stmt)
        await self.session.flush()
        return result.rowcount or 0
