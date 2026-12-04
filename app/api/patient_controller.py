"""Patient API endpoints."""

import uuid

from fastapi import APIRouter, Depends, HTTPException, Request

from app.repositories.unit_of_work import UnitOfWork

router = APIRouter()


def get_uow(request: Request) -> UnitOfWork:
    """Get unit of work from request state."""
    return request.state.uow


@router.get("/patients/me", tags=["Patients"])
async def get_patient_profile(
    request: Request,
    uow: UnitOfWork = Depends(get_uow),  # noqa: B008
) -> dict:
    """Get the authenticated patient's profile."""
    patient_id = request.headers.get("X-Patient-ID")
    if not patient_id:
        raise HTTPException(status_code=401, detail="Patient authentication required")

    patient = await uow.patients.find_by_id(int(patient_id))

    if not patient:
        return {
            "error": {
                "code": "UNAUTHENTICATED",
                "message": "Patient not found",
                "retryable": False,
            },
            "meta": {"request_id": str(uuid.uuid4())},
        }

    return {
        "data": {
            "patient_id": patient.patient_id,
            "full_name": patient.full_name,
            "email": patient.email,
            "mobile": patient.mobile,
            "status": patient.status,
            "created_at": patient.created_at.isoformat() if patient.created_at else None,
        },
        "meta": {"request_id": str(uuid.uuid4())},
    }


@router.get("/patients/me/appointments", tags=["Patients"])
async def get_patient_appointments(
    request: Request,
    limit: int = 10,
    uow: UnitOfWork = Depends(get_uow),  # noqa: B008
) -> dict:
    """Get the authenticated patient's appointments."""
    patient_id = request.headers.get("X-Patient-ID")
    if not patient_id:
        raise HTTPException(status_code=401, detail="Patient authentication required")

    from app.application.appointment_queries import GetPatientAppointments

    get_appointments = GetPatientAppointments(uow)

    appointments = await get_appointments.execute(
        patient_id=int(patient_id),
        limit=limit,
    )

    appointment_list = [
        {
            "appointment_id": a.appointment_id,
            "reference": a.reference,
            "doctor_id": a.doctor_id,
            "slot_id": a.slot_id,
            "status": a.status.value,
            "scheduled_at": a.scheduled_at.isoformat() if a.scheduled_at else None,
            "cancelled_at": a.cancelled_at.isoformat() if a.cancelled_at else None,
        }
        for a in appointments
    ]

    return {
        "data": {"appointments": appointment_list},
        "meta": {"request_id": str(uuid.uuid4())},
    }
