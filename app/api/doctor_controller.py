"""Doctor API endpoints."""

import uuid
from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException, Request

from app.application.check_availability import CheckAvailability
from app.application.search_doctors import SearchDoctors
from app.repositories.unit_of_work import UnitOfWork

router = APIRouter()


def get_uow(request: Request) -> UnitOfWork:
    """Get unit of work from request state."""
    return request.state.uow


@router.get("/doctors", tags=["Doctors"])
async def get_doctors(
    request: Request,
    specialty: str | None = None,
    location_id: int | None = None,
    limit: int = 10,
    uow: UnitOfWork = Depends(get_uow),  # noqa: B008
) -> dict:
    """Search for doctors by specialty and optional location."""
    search_doctors = SearchDoctors(uow)

    if not specialty:
        raise HTTPException(status_code=400, detail="Specialty is required")

    doctors = await search_doctors.execute(
        specialty=specialty,
        location_id=location_id,
        limit=limit,
    )

    doctor_list = [
        {
            "doctor_id": d.doctor_id,
            "first_name": d.first_name,
            "last_name": d.last_name,
            "specialty": d.specialty,
            "location": d.location,
            "rating": float(d.rating) if d.rating else 0.0,
            "experience_years": d.experience_years,
        }
        for d in doctors
    ]

    return {
        "data": {"doctors": doctor_list},
        "meta": {"request_id": str(uuid.uuid4())},
    }


@router.get("/doctors/{doctor_id}", tags=["Doctors"])
async def get_doctor(
    request: Request,
    doctor_id: int,
    uow: UnitOfWork = Depends(get_uow),  # noqa: B008
) -> dict:
    """Get details for a specific doctor."""
    search_doctors = SearchDoctors(uow)

    doctor = await search_doctors.get_doctor_details(doctor_id)

    if not doctor:
        return {
            "error": {
                "code": "DOCTOR_NOT_FOUND",
                "message": "Doctor not found",
                "retryable": False,
            },
            "meta": {"request_id": str(uuid.uuid4())},
        }

    return {
        "data": {
            "doctor_id": doctor.doctor_id,
            "first_name": doctor.first_name,
            "last_name": doctor.last_name,
            "specialty": doctor.specialty,
            "location": doctor.location,
            "rating": float(doctor.rating) if doctor.rating else 0.0,
            "experience_years": doctor.experience_years,
            "bio": doctor.bio,
            "consultation_modes": doctor.consultation_modes or ["in_person"],
        },
        "meta": {"request_id": str(uuid.uuid4())},
    }


@router.get("/doctors/{doctor_id}/slots", tags=["Doctors"])
async def get_doctor_slots(  # noqa: PLR0913, PLR0917
    request: Request,
    doctor_id: int,
    date_from: datetime | None = None,
    date_to: datetime | None = None,
    timezone: str = "UTC",
    uow: UnitOfWork = Depends(get_uow),  # noqa: B008
) -> dict:
    """Get available slots for a doctor."""
    check_availability = CheckAvailability(uow)

    if not date_from:
        date_from = datetime.now(tz=UTC).replace(hour=0, minute=0, second=0, microsecond=0)
    if not date_to:
        date_to = date_from.replace(day=date_from.day + 7)

    slots = await check_availability.execute(
        doctor_id=doctor_id,
        date_from=date_from,
        date_to=date_to,
    )

    slot_list = [
        {
            "slot_id": s.slot_id,
            "doctor_id": s.doctor_id,
            "start_at": s.start_at.isoformat() if s.start_at else None,
            "end_at": s.end_at.isoformat() if s.end_at else None,
            "status": s.status.value,
            "consultation_mode": s.consultation_mode,
            "timezone": timezone,
        }
        for s in slots
    ]

    return {
        "data": {"slots": slot_list},
        "meta": {"request_id": str(uuid.uuid4())},
    }
