"""Integration tests for seat availability and fare calculation."""

from datetime import date, timedelta

import pytest

from railpilot.booking.service import BookingService
from railpilot.exceptions import AvailabilityUnavailableError, TrainNotFoundError
from railpilot.schemas.enums import AvailabilityStatus, Quota, TravelClass


@pytest.mark.asyncio
async def test_availability_valid_train_and_class() -> None:
    """Test deterministic availability for train 12674 in 2A and GENERAL quota."""
    service = BookingService()
    journey_date = date.today() + timedelta(days=12)

    avail = await service.get_availability(
        train_number="12674",
        journey_date=journey_date,
        travel_class=TravelClass.CLASS_2A,
        quota=Quota.GENERAL,
    )

    assert avail.train_number == "12674"
    assert avail.travel_class == TravelClass.CLASS_2A
    assert avail.status == AvailabilityStatus.AVAILABLE
    assert avail.available_count == 18
    assert avail.fare == 1450.0


@pytest.mark.asyncio
async def test_availability_tatkal_surcharge() -> None:
    """Test Tatkal quota calculates a 30% surcharge deterministically."""
    service = BookingService()
    journey_date = date.today() + timedelta(days=1)

    avail = await service.get_availability(
        train_number="12674",
        journey_date=journey_date,
        travel_class=TravelClass.CLASS_2A,
        quota=Quota.TATKAL,
    )

    assert avail.quota == Quota.TATKAL
    assert avail.fare == round(1450.0 * 1.3, 2)
    assert avail.available_count == 6


@pytest.mark.asyncio
async def test_availability_unsupported_class_raises_error() -> None:
    """Requesting 1A on 12676 (day chair-car train) must raise AvailabilityUnavailableError."""
    service = BookingService()
    journey_date = date.today() + timedelta(days=5)

    with pytest.raises(AvailabilityUnavailableError) as exc:
        await service.get_availability(
            train_number="12676",
            journey_date=journey_date,
            travel_class=TravelClass.CLASS_1A,
            quota=Quota.GENERAL,
        )
    assert "not offered on train" in str(exc.value)


@pytest.mark.asyncio
async def test_availability_unknown_train_raises_error() -> None:
    """Requesting availability for an invalid train number raises TrainNotFoundError."""
    service = BookingService()
    journey_date = date.today() + timedelta(days=5)

    with pytest.raises(TrainNotFoundError):
        await service.get_availability(
            train_number="99999",
            journey_date=journey_date,
            travel_class=TravelClass.CLASS_SL,
            quota=Quota.GENERAL,
        )
