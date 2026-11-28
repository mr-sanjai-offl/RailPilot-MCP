"""Unit tests for journey date validation."""

from datetime import date, timedelta

import pytest

from railpilot.booking.validators import validate_journey_date
from railpilot.config import Settings
from railpilot.exceptions import ValidationError


def test_valid_future_date() -> None:
    """A date within the 120-day horizon should pass validation."""
    settings = Settings(TIMEZONE="Asia/Kolkata")
    future_date = date.today() + timedelta(days=15)
    validate_journey_date(future_date, settings)


def test_past_date_raises_validation_error() -> None:
    """A date in the past should raise ValidationError."""
    settings = Settings(TIMEZONE="Asia/Kolkata")
    past_date = date.today() - timedelta(days=1)
    with pytest.raises(ValidationError) as exc:
        validate_journey_date(past_date, settings)
    assert "cannot be in the past" in str(exc.value)


def test_date_exceeding_120_days_raises_error() -> None:
    """A date beyond 120 days should raise ValidationError."""
    settings = Settings(TIMEZONE="Asia/Kolkata")
    too_far_date = date.today() + timedelta(days=125)
    with pytest.raises(ValidationError) as exc:
        validate_journey_date(too_far_date, settings)
    assert "maximum advance reservation window" in str(exc.value)
