"""FastAPI application entry point."""

import logging
import uuid

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.api.appointment_controller import router as appointment_router
from app.api.chat_controller import router as chat_router
from app.api.doctor_controller import router as doctor_router
from app.api.health_controller import router as health_router
from app.api.patient_controller import router as patient_router
from app.config import settings
from app.exceptions import APIError

logger = logging.getLogger(__name__)


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""
    app = FastAPI(
        title="Doctor Assistant Chatbot API",
        version="0.1.0",
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
    )

    @app.get("/", include_in_schema=False)
    async def root() -> dict:
        """Root endpoint."""
        return {
            "name": "Doctor Assistant Chatbot API",
            "version": "0.1.0",
            "docs": "/docs",
        }

    @app.get("/health/live", include_in_schema=False)
    async def live() -> dict:
        """Liveness probe - always healthy."""
        return {"status": "healthy"}

    @app.get("/health/ready", include_in_schema=False)
    async def ready() -> dict:
        """Readiness probe - checks dependencies."""
        from app.infrastructure.database import check_db_connection

        db_healthy = await check_db_connection()

        return {"status": "ready" if db_healthy else "degraded"}

    @app.exception_handler(APIError)
    async def api_exception_handler(request: Request, exc: APIError) -> JSONResponse:
        """Handle API exceptions with standardized error envelope."""
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "error": {
                    "code": exc.code,
                    "message": exc.message,
                    "details": exc.details,
                    "retryable": exc.retryable,
                },
                "meta": {"request_id": str(uuid.uuid4())},
            },
        )

    @app.middleware("http")
    async def uow_middleware(request: Request, call_next):
        """Middleware to inject Unit of Work into request state."""

        return await call_next(request)

    # Include API routers with prefix
    app.include_router(health_router, prefix="/api/v1")
    app.include_router(chat_router, prefix="/api/v1")
    app.include_router(doctor_router, prefix="/api/v1")
    app.include_router(appointment_router, prefix="/api/v1")
    app.include_router(patient_router, prefix="/api/v1")

    logger.info(f"Application initialized with {settings.app_env} environment")
    return app


app = create_app()
