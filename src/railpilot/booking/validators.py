"""Deterministic domain validators for railway booking operations."""

import uuid
import zoneinfo
from datetime import date, datetime

from railpilot.config import Settings, get_settings
from railpilot.exceptions import (
    UnauthorizedResourceError,
    ValidationError,
)
from railpilot.railway.schemas import Station

# Maximum advance booking horizon in days
MAX_ADVANCE_BOOKING_DAYS = 120


def validate_route(source: Station, destination: Station) -> None:
    """Ensure origin and destination stations are distinct."""
    if source.code == destination.code:
        raise ValidationError(
            f"Source and destination cannot be the same station ('{source.name}').",
            details={"source": source.code, "destination": destination.code},
        )


def validate_journey_date(journey_date: date, settings: Settings | None = None) -> None:
    """Verify journey date is not in the past and within the advance booking window."""
    app_settings = settings or get_settings()
    try:
        tz = zoneinfo.ZoneInfo(app_settings.TIMEZONE)
    except Exception:
        tz = zoneinfo.ZoneInfo("Asia/Kolkata")

    today = datetime.now(tz).date()

    if journey_date < today:
        raise ValidationError(
            f"Journey date {journey_date} cannot be in the past (today is {today} in {app_settings.TIMEZONE}).",
            details={"journey_date": str(journey_date), "today": str(today)},
        )

    days_ahead = (journey_date - today).days
    if days_ahead > MAX_ADVANCE_BOOKING_DAYS:
        raise ValidationError(
            f"Journey date {journey_date} exceeds maximum advance reservation window of {MAX_ADVANCE_BOOKING_DAYS} days.",
            details={"journey_date": str(journey_date), "max_days": MAX_ADVANCE_BOOKING_DAYS},
        )


def validate_passenger_ownership(
    requested_ids: list[uuid.UUID],
    owned_passenger_ids: set[uuid.UUID],
    user_id: uuid.UUID,
) -> None:
    """Ensure all requested passenger UUIDs belong to the authenticated user."""
    for pid in requested_ids:
        if pid not in owned_passenger_ids:
            raise UnauthorizedResourceError(
                f"Passenger '{pid}' does not belong to user '{user_id}' or does not exist.",
                details={"passenger_id": str(pid), "user_id": str(user_id)},
            )
