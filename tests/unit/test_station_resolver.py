"""Unit tests for deterministic station resolution."""

import pytest

from railpilot.exceptions import StationNotFoundError
from railpilot.railway.station_resolver import default_station_resolver


def test_resolve_erode_variations() -> None:
    """Test resolution of various query representations of Erode station."""
    for query in ["Erode", "ERD", "Erode Junction", "erode junction", "ED", "ed"]:
        station = default_station_resolver.resolve(query)
        assert station.code == "ED"
        assert station.city == "Erode"
        assert station.state == "Tamil Nadu"


def test_resolve_chennai_variations() -> None:
    """Test resolution of Chennai station queries."""
    for query in ["Chennai", "MAS", "Chennai Central", "mgr chennai central"]:
        station = default_station_resolver.resolve(query)
        assert station.code == "MAS"
        assert station.city == "Chennai"


def test_resolve_coimbatore_variations() -> None:
    """Test resolution of Coimbatore queries."""
    for query in ["Coimbatore", "CBE", "coimbatore junction", "kovai"]:
        station = default_station_resolver.resolve(query)
        assert station.code == "CBE"
        assert station.city == "Coimbatore"


def test_unknown_station_raises_error() -> None:
    """Test that unknown or invalid station strings raise StationNotFoundError."""
    with pytest.raises(StationNotFoundError):
        default_station_resolver.resolve("Atlantis Central")


def test_empty_station_query_raises_error() -> None:
    """Test that empty queries raise StationNotFoundError."""
    with pytest.raises(StationNotFoundError):
        default_station_resolver.resolve("   ")
