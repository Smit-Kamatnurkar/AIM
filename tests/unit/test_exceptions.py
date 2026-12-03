from __future__ import annotations

from core.aim.exceptions import (
    AIMError,
    AuthenticationError,
    AuthorizationError,
    ConfigurationError,
    ConflictError,
    NotFoundError,
    RateLimitError,
    ValidationError,
    VersionConflictError,
)


class TestExceptions:
    def test_aim_error_base(self):
        exc = AIMError("test message", "TEST_CODE", {"detail": "value"})
        assert exc.message == "test message"
        assert exc.code == "TEST_CODE"
        assert exc.details == {"detail": "value"}
        assert str(exc) == "test message"

    def test_not_found_error(self):
        exc = NotFoundError("Project", "abc-123")
        assert exc.code == "NOT_FOUND"
        assert exc.details == {"resource": "Project", "identifier": "abc-123"}
        assert "Project not found: abc-123" in str(exc)

    def test_conflict_error(self):
        exc = ConflictError("Resource exists", {"resource": "test"})
        assert exc.code == "CONFLICT"
        assert exc.details == {"resource": "test"}

    def test_validation_error(self):
        exc = ValidationError("Invalid input", {"field": "name"})
        assert exc.code == "VALIDATION_ERROR"
        assert exc.details == {"field": "name"}

    def test_authorization_error(self):
        exc = AuthorizationError("Access denied")
        assert exc.code == "FORBIDDEN"
        assert exc.message == "Access denied"

    def test_authentication_error(self):
        exc = AuthenticationError("Invalid token")
        assert exc.code == "UNAUTHORIZED"
        assert exc.message == "Invalid token"

    def test_version_conflict_error(self):
        exc = VersionConflictError(5, 7)
        assert exc.code == "VERSION_CONFLICT"
        assert exc.details == {"expected_version": 5, "actual_version": 7}
        assert "Version conflict: expected 5, actual 7" in str(exc)

    def test_rate_limit_error(self):
        exc = RateLimitError(60)
        assert exc.code == "RATE_LIMITED"
        assert exc.details == {"retry_after_seconds": 60}

    def test_configuration_error(self):
        exc = ConfigurationError("Bad config", {"setting": "db_path"})
        assert exc.code == "CONFIGURATION_ERROR"
        assert exc.details == {"setting": "db_path"}
