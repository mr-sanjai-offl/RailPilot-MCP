"""Unit tests for exception hierarchy."""

from railpilot.exceptions import (
    BookingError,
    ConfigurationError,
    DatabaseError,
    ExternalServiceError,
    RailPilotError,
    SchedulerError,
    ValidationError,
)


def test_exception_inheritance() -> None:
    assert issubclass(ConfigurationError, RailPilotError)
    assert issubclass(DatabaseError, RailPilotError)
    assert issubclass(ValidationError, RailPilotError)
    assert issubclass(BookingError, RailPilotError)
    assert issubclass(SchedulerError, RailPilotError)
    assert issubclass(ExternalServiceError, RailPilotError)


def test_exception_details() -> None:
    err = BookingError("Train not found", details={"train_no": "12951"})
    assert err.message == "Train not found"
    assert err.details == {"train_no": "12951"}
    assert str(err) == "Train not found"
