"""Unit tests for BookAppointment use case."""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock

import pytest

from app.application.book_appointment import BookAppointment
from app.exceptions import SlotUnavailableError


class TestBookAppointment:
    """Tests for BookAppointment use case."""

    @pytest.mark.asyncio
    async def test_execute_requires_confirmation(self, mock_uow) -> None:
        """Test that booking requires confirmation."""
        use_case = BookAppointment(mock_uow)

        with pytest.raises(ValueError):
            await use_case.execute(
                doctor_id=1,
                slot_id=1,
                patient_id=1,
                confirmation=False,
            )

    @pytest.mark.asyncio
    async def test_execute_fails_for_unavailable_slot(
        self,
        mock_uow,
        booked_slot,
    ) -> None:
        """Test booking fails when slot is already booked."""
        mock_uow.slots.find_by_id = AsyncMock(return_value=booked_slot)

        use_case = BookAppointment(mock_uow)

        with pytest.raises(SlotUnavailableError):
            await use_case.execute(
                doctor_id=1,
                slot_id=1,
                patient_id=1,
                confirmation=True,
            )

    @pytest.mark.asyncio
    async def test_execute_success(
        self,
        mock_uow,
        available_slot,
    ) -> None:
        """Test successful appointment booking."""
        mock_uow.slots.find_by_id = AsyncMock(return_value=available_slot)
        mock_uow.appointments.session.flush = AsyncMock()

        use_case = BookAppointment(mock_uow)
        result = await use_case.execute(
            doctor_id=1,
            slot_id=1,
            patient_id=1,
            confirmation=True,
        )

        assert result.doctor_id == 1
        assert result.slot_id == 1
        assert result.patient_id == 1


@pytest.fixture
def mock_uow():
    """Create a mock UnitOfWork for testing."""
    uow = MagicMock()
    uow.slots = MagicMock()
    uow.appointments = MagicMock()
    uow.outbox = MagicMock()

    uow.slots.find_by_id = AsyncMock()
    uow.slots.reserve_slot = AsyncMock()
    uow.slots.session = MagicMock()
    uow.appointments.session = MagicMock()
    uow.outbox.session = MagicMock()

    uow.commit = AsyncMock()
    return uow


@pytest.fixture
def available_slot():
    """Create an available slot mock."""
    mock = MagicMock()
    mock.slot_id = 1
    mock.status = "available"
    mock.start_at = MagicMock()
    mock.doctor_id = 1
    mock.consultation_mode = "in_person"
    mock.location_id = 1
    return mock


@pytest.fixture
def booked_slot():
    """Create a booked slot mock."""
    mock = MagicMock()
    mock.slot_id = 1
    mock.status = "booked"
    return mock
