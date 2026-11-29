"""Application-wide custom exception hierarchy for RailPilot MCP."""

from typing import Any


class RailPilotError(Exception):
    """Base exception for all RailPilot errors."""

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


class ConfigurationError(RailPilotError):
    """Raised when environment or application configuration is invalid."""

    def __init__(self, message: str, details: dict[str, Any] | None = None) -> None:
        super().__init__(message, code="CONFIGURATION_ERROR", details=details)


class DatabaseError(RailPilotError):
    """Raised when a database connection or query failure occurs."""

    def __init__(self, message: str, details: dict[str, Any] | None = None) -> None:
        super().__init__(message, code="DATABASE_ERROR", details=details)


class ValidationError(RailPilotError):
    """Raised when domain or schema validation fails."""

    def __init__(self, message: str, details: dict[str, Any] | None = None) -> None:
        super().__init__(message, code="VALIDATION_ERROR", details=details)


class StationNotFoundError(RailPilotError):
    """Raised when a railway station code or name cannot be resolved."""

    def __init__(self, message: str, details: dict[str, Any] | None = None) -> None:
        super().__init__(message, code="STATION_NOT_FOUND", details=details)


class TrainNotFoundError(RailPilotError):
    """Raised when a requested train number does not exist or is not available on route."""

    def __init__(self, message: str, details: dict[str, Any] | None = None) -> None:
        super().__init__(message, code="TRAIN_NOT_FOUND", details=details)


class AvailabilityUnavailableError(RailPilotError):
    """Raised when seat availability cannot be retrieved for class/quota."""

    def __init__(self, message: str, details: dict[str, Any] | None = None) -> None:
        super().__init__(message, code="AVAILABILITY_UNAVAILABLE", details=details)


class PassengerNotFoundError(RailPilotError):
    """Raised when passenger ID is not found or does not belong to the user."""

    def __init__(self, message: str, details: dict[str, Any] | None = None) -> None:
        super().__init__(message, code="PASSENGER_NOT_FOUND", details=details)


class BookingNotFoundError(RailPilotError):
    """Raised when booking record cannot be located for user."""

    def __init__(self, message: str, details: dict[str, Any] | None = None) -> None:
        super().__init__(message, code="BOOKING_NOT_FOUND", details=details)


class InvalidStateTransitionError(RailPilotError):
    """Raised when an illegal booking workflow state transition is attempted."""

    def __init__(self, message: str, details: dict[str, Any] | None = None) -> None:
        super().__init__(message, code="INVALID_STATE_TRANSITION", details=details)


class UnauthorizedResourceError(RailPilotError):
    """Raised when a user attempts to access a resource belonging to another user."""

    def __init__(self, message: str, details: dict[str, Any] | None = None) -> None:
        super().__init__(message, code="UNAUTHORIZED_RESOURCE", details=details)


class RailwayProviderError(RailPilotError):
    """Raised when an external railway provider communication error occurs."""

    def __init__(self, message: str, details: dict[str, Any] | None = None) -> None:
        super().__init__(message, code="PROVIDER_ERROR", details=details)


class BookingError(RailPilotError):
    """Raised when a booking domain rule or operation fails."""

    def __init__(self, message: str, details: dict[str, Any] | None = None) -> None:
        super().__init__(message, code="BOOKING_ERROR", details=details)


class SchedulerError(RailPilotError):
    """Raised when a job scheduling error occurs."""

    def __init__(self, message: str, details: dict[str, Any] | None = None) -> None:
        super().__init__(message, code="SCHEDULER_ERROR", details=details)


class JobNotFoundError(RailPilotError):
    """Raised when a scheduled job cannot be located for user."""

    def __init__(self, message: str, details: dict[str, Any] | None = None) -> None:
        super().__init__(message, code="JOB_NOT_FOUND", details=details)


class InvalidJobStateTransitionError(RailPilotError):
    """Raised when an illegal scheduled job state transition is attempted."""

    def __init__(self, message: str, details: dict[str, Any] | None = None) -> None:
        super().__init__(message, code="INVALID_JOB_STATE_TRANSITION", details=details)


class BrowserSessionNotFoundError(RailPilotError):
    """Raised when a browser session cannot be located for user."""

    def __init__(self, message: str, details: dict[str, Any] | None = None) -> None:
        super().__init__(message, code="BROWSER_SESSION_NOT_FOUND", details=details)


class BrowserSessionExpiredError(RailPilotError):
    """Raised when a browser session has already expired."""

    def __init__(self, message: str, details: dict[str, Any] | None = None) -> None:
        super().__init__(message, code="BROWSER_SESSION_EXPIRED", details=details)


class BrowserSessionClosedError(RailPilotError):
    """Raised when attempting an operation on a closed browser session."""

    def __init__(self, message: str, details: dict[str, Any] | None = None) -> None:
        super().__init__(message, code="BROWSER_SESSION_CLOSED", details=details)


class InvalidBrowserSessionTransitionError(RailPilotError):
    """Raised when an illegal browser session lifecycle transition is attempted."""

    def __init__(self, message: str, details: dict[str, Any] | None = None) -> None:
        super().__init__(message, code="INVALID_BROWSER_SESSION_TRANSITION", details=details)


class BookingNotHandoffReadyError(RailPilotError):
    """Raised when a booking is not in an eligible state for browser handoff."""

    def __init__(self, message: str, details: dict[str, Any] | None = None) -> None:
        super().__init__(message, code="BOOKING_NOT_HANDOFF_READY", details=details)


class BrowserHandoffError(RailPilotError):
    """Raised when browser handoff session generation fails."""

    def __init__(self, message: str, details: dict[str, Any] | None = None) -> None:
        super().__init__(message, code="BROWSER_HANDOFF_ERROR", details=details)


class BrowserHandoffTokenInvalidError(RailPilotError):
    """Raised when a browser handoff token cannot be verified."""

    def __init__(self, message: str, details: dict[str, Any] | None = None) -> None:
        super().__init__(message, code="BROWSER_HANDOFF_TOKEN_INVALID", details=details)


class BrowserError(RailPilotError):
    """Raised when a browser automation or session handoff error occurs."""

    def __init__(self, message: str, details: dict[str, Any] | None = None) -> None:
        super().__init__(message, code="BROWSER_ERROR", details=details)


class ExternalServiceError(RailPilotError):
    """Raised when an external dependency (PostgreSQL, Redis, etc.) fails."""

    def __init__(self, message: str, details: dict[str, Any] | None = None) -> None:
        super().__init__(message, code="EXTERNAL_SERVICE_ERROR", details=details)


class AuthenticationError(RailPilotError):
    """Raised when authentication fails or credentials are missing."""

    def __init__(
        self, message: str = "Authentication required.", details: dict[str, Any] | None = None
    ) -> None:
        super().__init__(message, code="AUTHENTICATION_REQUIRED", details=details)


class AuthorizationError(RailPilotError):
    """Raised when authenticated user lacks permissions or resource ownership."""

    def __init__(
        self, message: str = "Access denied.", details: dict[str, Any] | None = None
    ) -> None:
        super().__init__(message, code="FORBIDDEN", details=details)


class RateLimitExceededError(RailPilotError):
    """Raised when request quota or rate limit window is exceeded."""

    def __init__(
        self,
        message: str = "Too many requests. Please try again later.",
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(message, code="RATE_LIMIT_EXCEEDED", details=details)
