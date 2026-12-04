"""Appointment API endpoints."""

import uuid
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Request

from app.application.book_appointment import BookAppointment
from app.application.cancel_appointment import CancelAppointment
from app.application.reschedule_appointment import RescheduleAppointment
from app.repositories.unit_of_work import UnitOfWork

router = APIRouter()


def get_uow(request: Request) -> UnitOfWork:
    """Get unit of work from request state."""
    return request.state.uow


@router.post("/appointments", tags=["Appointments"])
async def book_appointment(
    request: Request,
    appointment_data: dict[str, Any],
    uow: UnitOfWork = Depends(get_uow),  # noqa: B008
) -> dict:
    """Book a new appointment."""
    patient_id = appointment_data.get("patient_id")
    if not patient_id:
        raise HTTPException(status_code=401, detail="Patient authentication required")

    doctor_id = appointment_data.get("doctor_id")
    slot_id = appointment_data.get("slot_id")
    confirmation = appointment_data.get("confirmation", False)

    if not all([doctor_id, slot_id]):
        return {
            "error": {
                "code": "VALIDATION_ERROR",
                "message": "doctor_id, slot_id, and confirmation are required",
                "retryable": False,
            },
            "meta": {"request_id": str(uuid.uuid4())},
        }

    book_appointment = BookAppointment(uow)

    try:
        await uow.begin()

        appointment = await book_appointment.execute(
            patient_id=patient_id,
            doctor_id=doctor_id,
            slot_id=slot_id,
            confirmation=confirmation,
        )

        await uow.commit()

    except Exception as e:
        await uow.rollback()
        if "_SLOT_UNAVAILABLE" in str(e):
            return {
                "error": {
                    "code": "SLOT_UNAVAILABLE",
                    "message": "The selected slot is no longer available.",
                    "retryable": True,
                },
                "meta": {"request_id": str(uuid.uuid4())},
            }
        return {
            "error": {
                "code": "BOOKING_FAILED",
                "message": str(e),
                "retryable": False,
            },
            "meta": {"request_id": str(uuid.uuid4())},
        }

    return {
        "data": {
            "appointment_id": appointment.appointment_id,
            "reference": appointment.reference,
            "doctor_id": appointment.doctor_id,
            "slot_id": appointment.slot_id,
            "status": appointment.status.value,
            "scheduled_at": (
                appointment.scheduled_at.isoformat() if appointment.scheduled_at else None
            ),
        },
        "meta": {"request_id": str(uuid.uuid4())},
    }


@router.delete("/appointments/{appointment_id}", tags=["Appointments"])
async def cancel_appointment(
    request: Request,
    appointment_id: int,
    reason_code: str | None = None,
    uow: UnitOfWork = Depends(get_uow),  # noqa: B008
) -> dict:
    """Cancel an appointment."""
    patient_id = request.headers.get("X-Patient-ID")
    if not patient_id:
        raise HTTPException(status_code=401, detail="Patient authentication required")

    cancel_appointment = CancelAppointment(uow)

    try:
        await uow.begin()

        appointment = await cancel_appointment.execute(
            appointment_id=appointment_id,
            patient_id=int(patient_id),
            confirmation=True,
            reason_code=reason_code,
        )

        await uow.commit()

    except Exception as e:
        await uow.rollback()
        if "APPOINTMENT_NOT_FOUND" in str(e):
            return {
                "error": {
                    "code": "APPOINTMENT_NOT_FOUND",
                    "message": "Appointment not found or access denied",
                    "retryable": False,
                },
                "meta": {"request_id": str(uuid.uuid4())},
            }
        return {
            "error": {
                "code": "CANCELLATION_FAILED",
                "message": str(e),
                "retryable": False,
            },
            "meta": {"request_id": str(uuid.uuid4())},
        }

    return {
        "data": {
            "appointment_id": appointment.appointment_id,
            "status": appointment.status.value,
            "cancelled_at": (
                appointment.cancelled_at.isoformat() if appointment.cancelled_at else None
            ),
        },
        "meta": {"request_id": str(uuid.uuid4())},
    }


@router.patch("/appointments/{appointment_id}", tags=["Appointments"])
async def reschedule_appointment(
    request: Request,
    appointment_id: int,
    new_slot_id: int,
    uow: UnitOfWork = Depends(get_uow),  # noqa: B008
) -> dict:
    """Reschedule an appointment."""
    patient_id = request.headers.get("X-Patient-ID")
    if not patient_id:
        raise HTTPException(status_code=401, detail="Patient authentication required")

    reschedule_appointment = RescheduleAppointment(uow)

    try:
        await uow.begin()

        appointment = await reschedule_appointment.execute(
            appointment_id=appointment_id,
            new_slot_id=new_slot_id,
            patient_id=int(patient_id),
            confirmation=True,
        )

        await uow.commit()

    except Exception as e:
        await uow.rollback()
        if "APPOINTMENT_NOT_FOUND" in str(e):
            return {
                "error": {
                    "code": "APPOINTMENT_NOT_FOUND",
                    "message": "Appointment not found or access denied",
                    "retryable": False,
                },
                "meta": {"request_id": str(uuid.uuid4())},
            }
        return {
            "error": {
                "code": "RESCHEDULE_FAILED",
                "message": str(e),
                "retryable": False,
            },
            "meta": {"request_id": str(uuid.uuid4())},
        }

    return {
        "data": {
            "appointment_id": appointment.appointment_id,
            "status": appointment.status.value,
            "slot_id": appointment.slot_id,
        },
        "meta": {"request_id": str(uuid.uuid4())},
    }
