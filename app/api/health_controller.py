"""Health check endpoints."""

import uuid
from datetime import UTC, datetime

from fastapi import APIRouter

router = APIRouter()


@router.get("/health/live", tags=["Health"])
async def health_live() -> dict:
    """Liveness probe - returns alive status."""
    return {
        "data": {"status": "alive", "timestamp": datetime.now(UTC).isoformat()},
        "meta": {"request_id": str(uuid.uuid4())},
    }


@router.get("/health/ready", tags=["Health"])
async def health_ready() -> dict:
    """Readiness probe - returns ready status."""
    return {
        "data": {"status": "ready", "timestamp": datetime.now(UTC).isoformat()},
        "meta": {"request_id": str(uuid.uuid4())},
    }
