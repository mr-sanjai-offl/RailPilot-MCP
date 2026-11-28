"""Normalized schemas for railway domain entities."""

from datetime import date

from pydantic import Field

from railpilot.schemas.common import RailPilotBaseSchema
from railpilot.schemas.enums import AvailabilityStatus, Quota, TravelClass


class Station(RailPilotBaseSchema):
    """Railway station entity."""

    code: str = Field(..., min_length=2, max_length=10, description="Station code (e.g. ED)")
    name: str = Field(..., min_length=2, max_length=100, description="Official station name")
    city: str = Field(..., max_length=100, description="City name")
    state: str = Field(..., max_length=100, description="State / territory name")


class Train(RailPilotBaseSchema):
    """Railway train schedule and route definition."""

    train_number: str = Field(
        ..., min_length=4, max_length=10, description="Train number (e.g. 12674)"
    )
    train_name: str = Field(..., min_length=2, max_length=100, description="Train name")
    source: str = Field(..., description="Source station code")
    destination: str = Field(..., description="Destination station code")
    departure: str = Field(..., pattern=r"^\d{2}:\d{2}$", description="Departure time HH:MM")
    arrival: str = Field(..., pattern=r"^\d{2}:\d{2}$", description="Arrival time HH:MM")
    duration_minutes: int = Field(..., ge=1, description="Journey duration in minutes")
    running_days: list[str] = Field(
        default_factory=list, description="Days running (MON, TUE, ...)"
    )


class TrainSearchRequest(RailPilotBaseSchema):
    """Train search request payload."""

    source: str = Field(..., min_length=2, description="Source station code or resolved name")
    destination: str = Field(
        ..., min_length=2, description="Destination station code or resolved name"
    )
    journey_date: date = Field(..., description="Date of journey")
    travel_class: TravelClass | None = Field(None, description="Optional travel class filter")
    quota: Quota | None = Field(None, description="Optional quota filter")


class TrainResult(RailPilotBaseSchema):
    """Compact normalized train search result."""

    train_number: str = Field(..., description="Train number")
    train_name: str = Field(..., description="Train name")
    source: str = Field(..., description="Origin station code")
    destination: str = Field(..., description="Destination station code")
    departure: str = Field(..., description="Departure time (HH:MM)")
    arrival: str = Field(..., description="Arrival time (HH:MM)")
    duration_minutes: int = Field(..., description="Total journey time in minutes")


class Availability(RailPilotBaseSchema):
    """Seat availability and fare details."""

    train_number: str = Field(..., description="Train number")
    journey_date: date = Field(..., description="Date of journey")
    travel_class: TravelClass = Field(..., description="Travel class (1A, 2A, 3A, SL, etc.)")
    quota: Quota = Field(default=Quota.GENERAL, description="Booking quota")
    status: AvailabilityStatus = Field(
        ..., description="Availability status (AVAILABLE, RAC, etc.)"
    )
    available_count: int = Field(
        default=0, ge=0, description="Count of seats available or WL/RAC number"
    )
    fare: float = Field(..., ge=0.0, description="Total ticket fare in INR")
