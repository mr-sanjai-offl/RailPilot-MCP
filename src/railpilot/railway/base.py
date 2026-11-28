"""Railway provider abstract interface."""

from datetime import date
from typing import Protocol

from railpilot.railway.schemas import Availability, Train, TrainResult, TrainSearchRequest
from railpilot.railway.station_resolver import StationResolver
from railpilot.schemas.enums import Quota, TravelClass


class RailwayProvider(Protocol):
    """Protocol defining railway provider capabilities."""

    @property
    def station_resolver(self) -> StationResolver:
        """Return the station resolver associated with this provider."""
        ...

    async def search_trains(self, request: TrainSearchRequest) -> list[TrainResult]:
        """Search available trains matching origin, destination, and date."""
        ...

    async def get_availability(
        self,
        train_number: str,
        journey_date: date,
        travel_class: TravelClass,
        quota: Quota,
    ) -> Availability:
        """Check seat availability and calculate fare for train, class, and quota."""
        ...

    async def get_train(self, train_number: str) -> Train | None:
        """Fetch complete train details by train number."""
        ...
