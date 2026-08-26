"""
AI Excel Studio — Custom Exception Classes.

All application exceptions inherit from AppError and produce
structured error responses with error codes and HTTP status codes.
"""

from typing import Any


class AppError(Exception):
    """Base exception for all application errors."""

    def __init__(
        self,
        message: str,
        error_code: str = "APP_ERROR",
        status_code: int = 500,
        details: dict[str, Any] | None = None,
        code: str | None = None,
    ) -> None:
        self.message = message
        self.error_code = code or error_code
        self.status_code = status_code
        self.details = details or {}
        super().__init__(message)


# Alias for backward compatibility
AppException = AppError


# --- File Errors ---

class AppFileNotFoundError(AppError):
    """Raised when a requested file is not found."""

    def __init__(self, filename: str) -> None:
        super().__init__(
            message=f"File not found: {filename}",
            error_code="FILE_NOT_FOUND",
            status_code=404,
            details={"filename": filename},
        )


class FileValidationError(AppError):
    """Raised when file validation fails (size, type, integrity)."""

    def __init__(self, message: str, details: dict[str, Any] | None = None) -> None:
        super().__init__(
            message=message,
            error_code="FILE_VALIDATION_ERROR",
            status_code=400,
            details=details or {},
        )


class FileTooLargeError(AppError):
    """Raised when uploaded file exceeds the maximum size."""

    def __init__(self, size_mb: float, max_mb: int) -> None:
        super().__init__(
            message=f"File too large: {size_mb:.1f} MB (max {max_mb} MB)",
            error_code="FILE_TOO_LARGE",
            status_code=413,
            details={"size_mb": size_mb, "max_mb": max_mb},
        )


# --- Workbook Errors ---

class WorkbookError(AppError):
    """Raised for spreadsheet/workbook operation errors."""

    def __init__(self, message: str, details: dict[str, Any] | None = None) -> None:
        super().__init__(
            message=message,
            error_code="WORKBOOK_ERROR",
            status_code=400,
            details=details or {},
        )


class WorkbookCorruptError(AppError):
    """Raised when a workbook file is corrupted or unreadable."""

    def __init__(self, filename: str) -> None:
        super().__init__(
            message=f"Workbook is corrupted or unreadable: {filename}",
            error_code="WORKBOOK_CORRUPT",
            status_code=422,
            details={"filename": filename},
        )


# --- AI Errors ---

class AIProviderError(AppError):
    """Raised when the AI provider encounters an error."""

    def __init__(self, provider: str, message: str) -> None:
        super().__init__(
            message=f"AI provider error ({provider}): {message}",
            error_code="AI_PROVIDER_ERROR",
            status_code=502,
            details={"provider": provider},
        )


class AIRateLimitError(AppError):
    """Raised when AI rate limit is exceeded."""

    def __init__(self, provider: str, retry_after: int | None = None) -> None:
        super().__init__(
            message=f"AI rate limit exceeded for {provider}. Please try again later.",
            error_code="AI_RATE_LIMIT",
            status_code=429,
            details={"provider": provider, "retry_after": retry_after},
        )


class AIPlanValidationError(AppError):
    """Raised when an AI-generated plan fails validation."""

    def __init__(self, message: str, details: dict[str, Any] | None = None) -> None:
        super().__init__(
            message=message,
            error_code="AI_PLAN_INVALID",
            status_code=422,
            details=details or {},
        )


# --- Job Errors ---

class JobError(AppError):
    """Raised for job execution errors."""

    def __init__(self, job_id: str, message: str) -> None:
        super().__init__(
            message=message,
            error_code="JOB_ERROR",
            status_code=500,
            details={"job_id": job_id},
        )


class JobNotFoundError(AppError):
    """Raised when a job is not found."""

    def __init__(self, job_id: str) -> None:
        super().__init__(
            message=f"Job not found: {job_id}",
            error_code="JOB_NOT_FOUND",
            status_code=404,
            details={"job_id": job_id},
        )


# --- Security Errors ---

class PathTraversalError(AppError):
    """Raised when a path traversal attempt is detected."""

    def __init__(self) -> None:
        super().__init__(
            message="Access denied: path traversal detected.",
            error_code="PATH_TRAVERSAL",
            status_code=403,
        )


class PermissionDeniedError(AppError):
    """Raised when an operation lacks required permissions."""

    def __init__(self, operation: str) -> None:
        super().__init__(
            message=f"Permission denied for operation: {operation}",
            error_code="PERMISSION_DENIED",
            status_code=403,
            details={"operation": operation},
        )


# --- External API Errors ---

class PlacesAPIError(AppError):
    """Raised for Google Places API errors."""

    def __init__(self, message: str, details: dict[str, Any] | None = None) -> None:
        super().__init__(
            message=message,
            error_code="PLACES_API_ERROR",
            status_code=502,
            details=details or {},
        )
