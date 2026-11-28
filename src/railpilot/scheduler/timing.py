"""Deterministic Tatkal opening time calculation and clock abstractions."""

from dataclasses import dataclass
from datetime import UTC, date, datetime, time, timedelta, tzinfo
from typing import Protocol, runtime_checkable
from zoneinfo import ZoneInfo

from railpilot.exceptions import ValidationError
from railpilot.schemas.enums import TravelClass

# Standard Indian Railways timezone
IST_TIMEZONE = ZoneInfo("Asia/Kolkata")

# IRCTC Tatkal opening rules
# AC Classes: 1A, 2A, 3A, 3E, EC open at 10:00:00 IST (1 day prior)
# Non-AC Classes: SL, CC, 2S open at 11:00:00 IST (1 day prior)
AC_CLASSES: frozenset[str] = frozenset({"1A", "2A", "3A", "3E", "EC"})
NON_AC_CLASSES: frozenset[str] = frozenset({"SL", "CC", "2S"})

AC_OPENING_TIME = time(10, 0, 0)
NON_AC_OPENING_TIME = time(11, 0, 0)


@runtime_checkable
class Clock(Protocol):
    """Protocol for time querying, enabling deterministic offline testing without sleeps."""

    def now(self, tz: tzinfo | None = None) -> datetime:
        """Return the current datetime in the requested timezone."""
        ...


class SystemClock:
    """Production clock returning real-world time in the specified timezone."""

    def now(self, tz: tzinfo | None = None) -> datetime:
        """Return the actual system datetime in the target timezone."""
        target_tz = tz or IST_TIMEZONE
        return datetime.now(target_tz)


class FrozenClock:
    """Deterministic mock clock for unit tests."""

    def __init__(self, frozen_time: datetime) -> None:
        if frozen_time.tzinfo is None:
            self._frozen = frozen_time.replace(tzinfo=IST_TIMEZONE)
        else:
            self._frozen = frozen_time

    def now(self, tz: tzinfo | None = None) -> datetime:
        """Return the frozen datetime converted to the requested timezone."""
        target_tz = tz or IST_TIMEZONE
        return self._frozen.astimezone(target_tz)

    def advance(self, delta: timedelta) -> None:
        """Step the frozen clock forward deterministically."""
        self._frozen += delta

    def set_time(self, new_time: datetime) -> None:
        """Update the frozen clock to a specific instant."""
        if new_time.tzinfo is None:
            self._frozen = new_time.replace(tzinfo=IST_TIMEZONE)
        else:
            self._frozen = new_time


@dataclass(frozen=True)
class TatkalScheduleInfo:
    """Calculated Tatkal booking window parameters."""

    is_open: bool
    opening_datetime: datetime  # In Asia/Kolkata timezone
    opening_datetime_utc: datetime  # In UTC timezone for storage
    can_schedule: bool
    seconds_until_open: float
    reason: str | None = None


def is_ac_class(travel_class: str) -> bool:
    """Determine whether a given travel class is an AC / Executive type."""
    normalized = TravelClass.from_str(travel_class).value
    return normalized in AC_CLASSES


def get_tatkal_opening_time(travel_class: str) -> time:
    """Return the exact Tatkal opening time (10:00:00 for AC, 11:00:00 for Non-AC)."""
    return AC_OPENING_TIME if is_ac_class(travel_class) else NON_AC_OPENING_TIME


def get_tatkal_opening_datetime(journey_date: date, travel_class: str) -> datetime:
    """Calculate the deterministic Tatkal opening datetime in Asia/Kolkata timezone.

    Tatkal booking opens exactly 1 day prior to the journey date.
    - AC classes (1A, 2A, 3A, 3E, EC): 10:00:00 AM IST
    - Non-AC classes (SL, CC, 2S): 11:00:00 AM IST
    """
    opening_date = journey_date - timedelta(days=1)
    opening_time = get_tatkal_opening_time(travel_class)
    return datetime.combine(opening_date, opening_time, tzinfo=IST_TIMEZONE)


def is_tatkal_window_open(
    journey_date: date,
    travel_class: str,
    clock: Clock | None = None,
) -> bool:
    """Check if the Tatkal window has already opened for the given journey date and class."""
    current_time = (clock or SystemClock()).now(IST_TIMEZONE)
    opening_dt = get_tatkal_opening_datetime(journey_date, travel_class)
    return current_time >= opening_dt


def calculate_tatkal_schedule(
    journey_date: date,
    travel_class: str,
    clock: Clock | None = None,
) -> TatkalScheduleInfo:
    """Calculate Tatkal schedule info with comprehensive edge-case handling.

    Handles:
    - Journey dates in the past (raises ValidationError)
    - Tatkal windows that are already open (returns can_schedule=False, reason=TATKAL_WINDOW_ALREADY_OPEN)
    - Future Tatkal windows (returns can_schedule=True, exact opening instant and remaining seconds)
    """
    current_dt = (clock or SystemClock()).now(IST_TIMEZONE)
    current_date = current_dt.date()

    if journey_date < current_date:
        raise ValidationError(
            f"Journey date {journey_date} is in the past. Current date is {current_date}.",
            details={"journey_date": str(journey_date), "current_date": str(current_date)},
        )

    opening_dt = get_tatkal_opening_datetime(journey_date, travel_class)
    opening_utc = opening_dt.astimezone(UTC)

    if current_dt >= opening_dt:
        return TatkalScheduleInfo(
            is_open=True,
            opening_datetime=opening_dt,
            opening_datetime_utc=opening_utc,
            can_schedule=False,
            seconds_until_open=0.0,
            reason="TATKAL_WINDOW_ALREADY_OPEN",
        )

    remaining_seconds = round((opening_dt - current_dt).total_seconds(), 2)
    return TatkalScheduleInfo(
        is_open=False,
        opening_datetime=opening_dt,
        opening_datetime_utc=opening_utc,
        can_schedule=True,
        seconds_until_open=remaining_seconds,
        reason=None,
    )
