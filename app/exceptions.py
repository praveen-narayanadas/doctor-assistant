"""Application exceptions."""

from typing import Any


class APIError(Exception):
    """Base API exception with standardized error envelope."""

    def __init__(
        self,
        message: str,
        code: str = "INTERNAL_ERROR",
        details: list[Any] | None = None,
        retryable: bool = False,  # noqa: FBT001, FBT002
        status_code: int = 500,
    ):
        self.message = message
        self.code = code
        self.details = details or []
        self.retryable = retryable
        self.status_code = status_code
        super().__init__(message)


class AppError(APIError):
    """Base application exception."""

    def __init__(
        self,
        message: str,
        details: list[Any] | None = None,
        code: str = "APP_ERROR",
        status_code: int = 500,
    ):
        super().__init__(message, code=code, details=details, status_code=status_code)


class NotFoundError(AppError):
    """Resource not found."""

    def __init__(
        self,
        message: str,
        details: list[Any] | None = None,
        code: str = "NOT_FOUND",
    ):
        super().__init__(message, details=details, code=code, status_code=404)


class DoctorNotFoundError(NotFoundError):
    """Doctor not found."""

    def __init__(self, message: str, details: list[Any] | None = None):
        super().__init__(message, details=details, code="DOCTOR_NOT_FOUND")


class AppointmentNotFoundError(NotFoundError):
    """Appointment not found."""

    def __init__(self, message: str, details: list[Any] | None = None):
        super().__init__(message, details=details, code="APPOINTMENT_NOT_FOUND")


class SlotNotFoundError(NotFoundError):
    """Slot not found."""

    def __init__(self, message: str, details: list[Any] | None = None):
        super().__init__(message, details=details, code="SLOT_NOT_FOUND")


class SlotUnavailableError(APIError):
    """Slot is no longer available."""

    def __init__(
        self,
        message: str = "The selected slot is no longer available.",
        details: list[Any] | None = None,
    ):
        super().__init__(
            message,
            code="SLOT_UNAVAILABLE",
            details=details,
            retryable=True,
            status_code=409,
        )


class ValidationError(APIError):
    """Validation error."""

    def __init__(
        self,
        message: str,
        details: list[Any] | None = None,
        code: str = "VALIDATION_ERROR",
    ):
        super().__init__(
            message,
            code=code,
            details=details,
            retryable=False,
            status_code=400,
        )


class PermissionDeniedError(APIError):
    """Permission denied."""

    def __init__(self, message: str, details: list[Any] | None = None):
        super().__init__(
            message,
            code="FORBIDDEN",
            details=details,
            retryable=False,
            status_code=403,
        )


class AuthenticationRequiredError(APIError):
    """Authentication required."""

    def __init__(self, message: str = "Authentication required"):
        super().__init__(
            message,
            code="UNAUTHENTICATED",
            retryable=False,
            status_code=401,
        )


class ConfirmationRequiredError(APIError):
    """Confirmation is required for this operation."""

    def __init__(self, message: str = "Confirmation is required"):
        super().__init__(
            message,
            code="CONFIRMATION_REQUIRED",
            retryable=False,
            status_code=422,
        )


class IdempotencyConflictError(APIError):
    """Idempotency conflict - duplicate request."""

    def __init__(self, message: str = "Request has already been processed"):
        super().__init__(
            message,
            code="IDEMPOTENCY_CONFLICT",
            retryable=False,
            status_code=409,
        )
