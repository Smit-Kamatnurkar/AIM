from __future__ import annotations

from typing import Any


class AIMError(Exception):
    """Base exception for AIM errors."""

    def __init__(
        self,
        message: str,
        code: str = "INTERNAL_ERROR",
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.code = code
        self.details = details or {}


class NotFoundError(AIMError):
    """Resource not found."""

    def __init__(self, resource: str, identifier: str) -> None:
        super().__init__(
            f"{resource} not found: {identifier}",
            code="NOT_FOUND",
            details={"resource": resource, "identifier": identifier},
        )


class ConflictError(AIMError):
    """Resource conflict."""

    def __init__(self, message: str, details: dict[str, Any] | None = None) -> None:
        super().__init__(message, code="CONFLICT", details=details)


class ValidationError(AIMError):
    """Validation error."""

    def __init__(self, message: str, details: dict[str, Any] | None = None) -> None:
        super().__init__(message, code="VALIDATION_ERROR", details=details)


class AuthorizationError(AIMError):
    """Authorization error."""

    def __init__(self, message: str = "Insufficient permissions", details: dict[str, Any] | None = None) -> None:
        super().__init__(message, code="FORBIDDEN", details=details)


class AuthenticationError(AIMError):
    """Authentication error."""

    def __init__(self, message: str = "Authentication failed", details: dict[str, Any] | None = None) -> None:
        super().__init__(message, code="UNAUTHORIZED", details=details)


class VersionConflictError(AIMError):
    """Optimistic concurrency version conflict."""

    def __init__(self, expected: int, actual: int) -> None:
        super().__init__(
            f"Version conflict: expected {expected}, actual {actual}",
            code="VERSION_CONFLICT",
            details={"expected_version": expected, "actual_version": actual},
        )


class RateLimitError(AIMError):
    """Rate limit exceeded."""

    def __init__(self, retry_after: int) -> None:
        super().__init__(
            "Rate limit exceeded",
            code="RATE_LIMITED",
            details={"retry_after_seconds": retry_after},
        )


class ConfigurationError(AIMError):
    """Configuration error."""

    def __init__(self, message: str, details: dict[str, Any] | None = None) -> None:
        super().__init__(message, code="CONFIGURATION_ERROR", details=details)
