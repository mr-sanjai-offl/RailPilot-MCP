"""Integration tests for train search functionality via provider."""

from datetime import date, timedelta

import pytest

from railpilot.booking.service import BookingService
from railpilot.exceptions import StationNotFoundError, ValidationError
from railpilot.railway.mock import MockRailwayProvider


@pytest.mark.asyncio
async def test_search_trains_valid_route() -> None:
    """Searching Erode to Chennai must return deterministic mock trains."""
    provider = MockRailwayProvider()
    service = BookingService(railway_provider=provider)

    journey_date = date.today() + timedelta(days=10)
    src_code, dst_code, trains = await service.search_trains(
        source="Erode",
        destination="Chennai",
        journey_date=journey_date,
    )

    assert src_code == "ED"
    assert dst_code == "MAS"
    assert len(trains) >= 3

    train_numbers = [t.train_number for t in trains]
    assert "12674" in train_numbers  # Cheran SF Express
    assert "12672" in train_numbers  # Nilgiri SF Express
    assert "12676" in train_numbers  # Kovai SF Express


@pytest.mark.asyncio
async def test_search_trains_same_source_and_destination() -> None:
    """Searching with identical source and destination must raise ValidationError."""
    service = BookingService()
    journey_date = date.today() + timedelta(days=5)

    with pytest.raises(ValidationError) as exc:
        await service.search_trains(
            source="Erode",
            destination="ERD",
            journey_date=journey_date,
        )
    assert "cannot be identical" in str(exc.value) or "same station" in str(exc.value)


@pytest.mark.asyncio
async def test_search_trains_unknown_station() -> None:
    """Searching with an unknown station query must raise StationNotFoundError."""
    service = BookingService()
    journey_date = date.today() + timedelta(days=5)

    with pytest.raises(StationNotFoundError):
        await service.search_trains(
            source="NonExistentStationXYZ",
            destination="Chennai",
            journey_date=journey_date,
        )
