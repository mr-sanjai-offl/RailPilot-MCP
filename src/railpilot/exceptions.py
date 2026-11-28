"""Application-wide custom exception hierarchy for RailPilot MCP."""

from typing import Any


class RailPilotError(Exception):
    """Base exception for all RailPilot errors."""

    def __init__(self, message: str, details: dict[str, Any] | None = None) -> None:
        super().__init__(message)
        self.message = message
        self.details = details or {}


class ConfigurationError(RailPilotError):
    """Raised when environment or application configuration is invalid."""


class DatabaseError(RailPilotError):
    """Raised when a database connection or query failure occurs."""


class ValidationError(RailPilotError):
    """Raised when domain or schema validation fails."""


class BookingError(RailPilotError):
    """Raised when a booking domain rule or operation fails."""


class SchedulerError(RailPilotError):
    """Raised when a job scheduling error occurs."""


class BrowserError(RailPilotError):
    """Raised when a browser automation or session handoff error occurs."""


class ExternalServiceError(RailPilotError):
    """Raised when an external dependency (PostgreSQL, Redis, etc.) fails."""
