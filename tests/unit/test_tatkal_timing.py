"""Unit tests for Tatkal timing, opening hours, timezone conversions, and FrozenClock."""

from datetime import UTC, date, datetime, time, timedelta

import pytest

from railpilot.exceptions import ValidationError
from railpilot.scheduler.timing import (
    AC_CLASSES,
    IST_TIMEZONE,
    NON_AC_CLASSES,
    FrozenClock,
    calculate_tatkal_schedule,
    get_tatkal_opening_datetime,
    get_tatkal_opening_time,
    is_ac_class,
    is_tatkal_window_open,
)


def test_is_ac_class():
    """Verify AC vs Non-AC class categorization."""
    for ac in AC_CLASSES:
        assert is_ac_class(ac) is True

    for non_ac in NON_AC_CLASSES:
        assert is_ac_class(non_ac) is False


def test_tatkal_opening_times():
    """Verify AC opens at 10:00:00 IST and Non-AC opens at 11:00:00 IST."""
    assert get_tatkal_opening_time("3A") == time(10, 0, 0)
    assert get_tatkal_opening_time("2A") == time(10, 0, 0)
    assert get_tatkal_opening_time("1A") == time(10, 0, 0)
    assert get_tatkal_opening_time("3E") == time(10, 0, 0)
    assert get_tatkal_opening_time("EC") == time(10, 0, 0)

    assert get_tatkal_opening_time("SL") == time(11, 0, 0)
    assert get_tatkal_opening_time("CC") == time(11, 0, 0)
    assert get_tatkal_opening_time("2S") == time(11, 0, 0)


def test_tatkal_opening_datetime_deterministic():
    """Verify Tatkal opening is 1 day prior at 10:00 AM (AC) or 11:00 AM (Non-AC) in IST."""
    journey = date(2026, 12, 15)

    # AC Opening: 2026-12-14 10:00:00 IST
    ac_opening = get_tatkal_opening_datetime(journey, "3A")
    assert ac_opening.tzinfo == IST_TIMEZONE
    assert ac_opening.year == 2026
    assert ac_opening.month == 12
    assert ac_opening.day == 14
    assert ac_opening.hour == 10
    assert ac_opening.minute == 0
    assert ac_opening.second == 0

    # Non-AC Opening: 2026-12-14 11:00:00 IST
    non_ac_opening = get_tatkal_opening_datetime(journey, "SL")
    assert non_ac_opening.tzinfo == IST_TIMEZONE
    assert non_ac_opening.year == 2026
    assert non_ac_opening.month == 12
    assert non_ac_opening.day == 14
    assert non_ac_opening.hour == 11
    assert non_ac_opening.minute == 0
    assert non_ac_opening.second == 0


def test_frozen_clock_advance_and_timezone():
    """Verify FrozenClock stepped behavior and timezone conversion."""
    frozen_ist = datetime(2026, 12, 14, 9, 30, 0, tzinfo=IST_TIMEZONE)
    clock = FrozenClock(frozen_ist)

    assert clock.now() == frozen_ist
    # UTC conversion check: 9:30 AM IST = 4:00 AM UTC (9:30 - 5:30)
    utc_now = clock.now(UTC)
    assert utc_now.hour == 4
    assert utc_now.minute == 0

    # Advance clock by 30 minutes to 10:00 AM IST
    clock.advance(timedelta(minutes=30))
    assert clock.now().hour == 10
    assert clock.now().minute == 0


def test_is_tatkal_window_open_with_frozen_clock():
    """Verify is_tatkal_window_open before, at, and after opening."""
    journey = date(2026, 12, 15)

    # 1. Before opening (9:59:59 IST)
    clock = FrozenClock(datetime(2026, 12, 14, 9, 59, 59, tzinfo=IST_TIMEZONE))
    assert is_tatkal_window_open(journey, "3A", clock=clock) is False

    # 2. At exact opening (10:00:00 IST)
    clock.advance(timedelta(seconds=1))
    assert is_tatkal_window_open(journey, "3A", clock=clock) is True

    # 3. After opening (10:05:00 IST)
    clock.advance(timedelta(minutes=5))
    assert is_tatkal_window_open(journey, "3A", clock=clock) is True


def test_calculate_tatkal_schedule_future_window():
    """Verify future schedule calculation."""
    journey = date(2026, 12, 15)
    # 2 hours before AC opening: 2026-12-14 08:00:00 IST
    clock = FrozenClock(datetime(2026, 12, 14, 8, 0, 0, tzinfo=IST_TIMEZONE))

    info = calculate_tatkal_schedule(journey, "3A", clock=clock)
    assert info.is_open is False
    assert info.can_schedule is True
    assert info.seconds_until_open == 7200.0  # 2 hours
    assert info.opening_datetime.hour == 10
    assert info.reason is None


def test_calculate_tatkal_schedule_already_open():
    """Verify behavior when Tatkal window is already open."""
    journey = date(2026, 12, 15)
    # After opening: 2026-12-14 10:30:00 IST
    clock = FrozenClock(datetime(2026, 12, 14, 10, 30, 0, tzinfo=IST_TIMEZONE))

    info = calculate_tatkal_schedule(journey, "3A", clock=clock)
    assert info.is_open is True
    assert info.can_schedule is False
    assert info.seconds_until_open == 0.0
    assert info.reason == "TATKAL_WINDOW_ALREADY_OPEN"


def test_calculate_tatkal_schedule_past_journey_date_raises_error():
    """Verify journey date in the past raises ValidationError."""
    journey = date(2026, 12, 10)
    # Current date is 2026-12-14
    clock = FrozenClock(datetime(2026, 12, 14, 8, 0, 0, tzinfo=IST_TIMEZONE))

    with pytest.raises(ValidationError) as exc_info:
        calculate_tatkal_schedule(journey, "3A", clock=clock)

    assert "in the past" in str(exc_info.value)


def test_class_change_recalculates_opening():
    """Verify changing class between AC and Non-AC changes the calculated opening time."""
    journey = date(2026, 12, 15)
    clock = FrozenClock(datetime(2026, 12, 14, 8, 0, 0, tzinfo=IST_TIMEZONE))

    ac_info = calculate_tatkal_schedule(journey, "3A", clock=clock)
    non_ac_info = calculate_tatkal_schedule(journey, "SL", clock=clock)

    assert ac_info.opening_datetime.hour == 10
    assert non_ac_info.opening_datetime.hour == 11
    # Non-AC opening is 1 hour (3600s) later than AC opening
    assert non_ac_info.seconds_until_open - ac_info.seconds_until_open == 3600.0
