"""Unit of Work pattern for transaction management."""

from __future__ import annotations

from contextlib import asynccontextmanager
from typing import TYPE_CHECKING

from sqlalchemy.ext.asyncio import AsyncSession

from app.infrastructure.database import SessionLocal
from app.repositories.appointment_repository import AppointmentRepository
from app.repositories.audit_repository import AuditRepository
from app.repositories.conversation_repository import (
    ConversationRepository,
    MessageRepository,
)
from app.repositories.doctor_repository import DoctorRepository
from app.repositories.location_repository import LocationRepository
from app.repositories.outbox_repository import OutboxRepository
from app.repositories.patient_repository import PatientRepository
from app.repositories.slot_repository import SlotRepository

if TYPE_CHECKING:
    from collections.abc import AsyncGenerator

    from sqlalchemy.ext.asyncio import AsyncSession


class UnitOfWork:
    """Unit of Work for managing database transactions and repositories."""

    def __init__(self, session: AsyncSession | None = None):
        self.session = session or SessionLocal()
        self.committed = False

        # Repositories
        self.doctors: DoctorRepository = DoctorRepository(self.session)
        self.slots: SlotRepository = SlotRepository(self.session)
        self.appointments: AppointmentRepository = AppointmentRepository(self.session)
        self.patients: PatientRepository = PatientRepository(self.session)
        self.locations: LocationRepository = LocationRepository(self.session)
        self.conversations: ConversationRepository = ConversationRepository(self.session)
        self.messages: MessageRepository = MessageRepository(self.session)
        self.audit: AuditRepository = AuditRepository(self.session)
        self.outbox: OutboxRepository = OutboxRepository(self.session)

    async def __aenter__(self) -> UnitOfWork:
        await self.session.begin()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb) -> None:
        if exc_type is not None:
            await self.session.rollback()
        else:
            await self.commit()
        await self.session.close()

    async def begin(self) -> None:
        """Begin a new transaction."""
        await self.session.begin()

    async def flush(self) -> None:
        """Flush pending changes without committing."""
        await self.session.flush()

    async def commit(self) -> None:
        """Commit the current transaction."""
        await self.session.commit()
        self.committed = True

    async def rollback(self) -> None:
        """Rollback the current transaction."""
        await self.session.rollback()
        self.committed = False


@asynccontextmanager
async def get_unit_of_work() -> AsyncGenerator[UnitOfWork, None]:
    """Get a Unit of Work instance as a context manager."""
    uow = UnitOfWork()
    try:
        await uow.session.begin()
        yield uow
        await uow.commit()
    except Exception:
        await uow.rollback()
        raise
    finally:
        await uow.session.close()
