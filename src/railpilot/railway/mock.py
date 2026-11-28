"""Deterministic Mock Railway Provider for development and automated testing."""

import logging
from datetime import date

from railpilot.exceptions import (
    AvailabilityUnavailableError,
    TrainNotFoundError,
    ValidationError,
)
from railpilot.railway.base import RailwayProvider
from railpilot.railway.schemas import Availability, Train, TrainResult, TrainSearchRequest
from railpilot.railway.station_resolver import StationResolver, default_station_resolver
from railpilot.schemas.enums import AvailabilityStatus, Quota, TravelClass

logger = logging.getLogger(__name__)

# Base fare schedule per class
BASE_FARES: dict[TravelClass, float] = {
    TravelClass.CLASS_1A: 2450.0,
    TravelClass.CLASS_2A: 1450.0,
    TravelClass.CLASS_3A: 1025.0,
    TravelClass.CLASS_3E: 950.0,
    TravelClass.CLASS_SL: 385.0,
    TravelClass.CLASS_CC: 620.0,
    TravelClass.CLASS_EC: 1350.0,
    TravelClass.CLASS_2S: 190.0,
}

# Supported classes per train
TRAIN_CLASSES: dict[str, set[TravelClass]] = {
    "12674": {
        TravelClass.CLASS_1A,
        TravelClass.CLASS_2A,
        TravelClass.CLASS_3A,
        TravelClass.CLASS_SL,
    },
    "12673": {
        TravelClass.CLASS_1A,
        TravelClass.CLASS_2A,
        TravelClass.CLASS_3A,
        TravelClass.CLASS_SL,
    },
    "12672": {
        TravelClass.CLASS_1A,
        TravelClass.CLASS_2A,
        TravelClass.CLASS_3A,
        TravelClass.CLASS_SL,
    },
    "12671": {
        TravelClass.CLASS_1A,
        TravelClass.CLASS_2A,
        TravelClass.CLASS_3A,
        TravelClass.CLASS_SL,
    },
    "12676": {TravelClass.CLASS_CC, TravelClass.CLASS_2S},
    "12675": {TravelClass.CLASS_CC, TravelClass.CLASS_2S},
}

# Deterministic mock train schedules
MOCK_TRAINS: list[Train] = [
    # Erode -> Chennai Central
    Train(
        train_number="12674",
        train_name="Cheran SF Express",
        source="ED",
        destination="MAS",
        departure="22:50",
        arrival="07:00",
        duration_minutes=490,
        running_days=["MON", "TUE", "WED", "THU", "FRI", "SAT", "SUN"],
    ),
    Train(
        train_number="12672",
        train_name="Nilgiri SF Express",
        source="ED",
        destination="MAS",
        departure="21:20",
        arrival="06:20",
        duration_minutes=540,
        running_days=["MON", "TUE", "WED", "THU", "FRI", "SAT", "SUN"],
    ),
    Train(
        train_number="12676",
        train_name="Kovai SF Express",
        source="ED",
        destination="MAS",
        departure="16:05",
        arrival="22:50",
        duration_minutes=405,
        running_days=["MON", "TUE", "WED", "THU", "FRI", "SAT", "SUN"],
    ),
    # Chennai Central -> Erode
    Train(
        train_number="12673",
        train_name="Cheran SF Express",
        source="MAS",
        destination="ED",
        departure="22:00",
        arrival="06:00",
        duration_minutes=480,
        running_days=["MON", "TUE", "WED", "THU", "FRI", "SAT", "SUN"],
    ),
    Train(
        train_number="12671",
        train_name="Nilgiri SF Express",
        source="MAS",
        destination="ED",
        departure="21:05",
        arrival="05:10",
        duration_minutes=485,
        running_days=["MON", "TUE", "WED", "THU", "FRI", "SAT", "SUN"],
    ),
    Train(
        train_number="12675",
        train_name="Kovai SF Express",
        source="MAS",
        destination="ED",
        departure="06:10",
        arrival="12:50",
        duration_minutes=400,
        running_days=["MON", "TUE", "WED", "THU", "FRI", "SAT", "SUN"],
    ),
    # Erode -> Coimbatore
    Train(
        train_number="12675",
        train_name="Kovai SF Express",
        source="ED",
        destination="CBE",
        departure="12:52",
        arrival="14:05",
        duration_minutes=73,
        running_days=["MON", "TUE", "WED", "THU", "FRI", "SAT", "SUN"],
    ),
    Train(
        train_number="12673",
        train_name="Cheran SF Express",
        source="ED",
        destination="CBE",
        departure="06:02",
        arrival="07:45",
        duration_minutes=103,
        running_days=["MON", "TUE", "WED", "THU", "FRI", "SAT", "SUN"],
    ),
    # Coimbatore -> Erode
    Train(
        train_number="12676",
        train_name="Kovai SF Express",
        source="CBE",
        destination="ED",
        departure="15:15",
        arrival="16:03",
        duration_minutes=48,
        running_days=["MON", "TUE", "WED", "THU", "FRI", "SAT", "SUN"],
    ),
    Train(
        train_number="12674",
        train_name="Cheran SF Express",
        source="CBE",
        destination="ED",
        departure="22:50",
        arrival="00:30",
        duration_minutes=100,
        running_days=["MON", "TUE", "WED", "THU", "FRI", "SAT", "SUN"],
    ),
    # Coimbatore -> Chennai Central
    Train(
        train_number="12676",
        train_name="Kovai SF Express",
        source="CBE",
        destination="MAS",
        departure="15:15",
        arrival="22:50",
        duration_minutes=455,
        running_days=["MON", "TUE", "WED", "THU", "FRI", "SAT", "SUN"],
    ),
    Train(
        train_number="12674",
        train_name="Cheran SF Express",
        source="CBE",
        destination="MAS",
        departure="22:50",
        arrival="07:00",
        duration_minutes=490,
        running_days=["MON", "TUE", "WED", "THU", "FRI", "SAT", "SUN"],
    ),
    # Chennai Central -> Coimbatore
    Train(
        train_number="12675",
        train_name="Kovai SF Express",
        source="MAS",
        destination="CBE",
        departure="06:10",
        arrival="14:05",
        duration_minutes=475,
        running_days=["MON", "TUE", "WED", "THU", "FRI", "SAT", "SUN"],
    ),
    Train(
        train_number="12673",
        train_name="Cheran SF Express",
        source="MAS",
        destination="CBE",
        departure="22:00",
        arrival="07:45",
        duration_minutes=585,
        running_days=["MON", "TUE", "WED", "THU", "FRI", "SAT", "SUN"],
    ),
]


class MockRailwayProvider(RailwayProvider):
    """In-memory mock railway provider for development and testing."""

    def __init__(self, station_resolver: StationResolver | None = None) -> None:
        self._resolver = station_resolver or default_station_resolver
        self._trains = list(MOCK_TRAINS)

    @property
    def station_resolver(self) -> StationResolver:
        """Return station resolver instance."""
        return self._resolver

    async def search_trains(self, request: TrainSearchRequest) -> list[TrainResult]:
        """Search trains matching origin, destination, and optional filters."""
        source_station = self._resolver.resolve(request.source)
        dest_station = self._resolver.resolve(request.destination)

        if source_station.code == dest_station.code:
            raise ValidationError(
                f"Source and destination stations cannot be identical ('{source_station.name}')."
            )

        logger.info(
            "Searching trains: %s (%s) -> %s (%s) on %s",
            source_station.name,
            source_station.code,
            dest_station.name,
            dest_station.code,
            request.journey_date,
        )

        matched: list[TrainResult] = []
        for train in self._trains:
            if train.source == source_station.code and train.destination == dest_station.code:
                # Filter by travel_class if provided
                if request.travel_class:
                    supported = TRAIN_CLASSES.get(train.train_number, set())
                    if request.travel_class not in supported:
                        continue
                matched.append(
                    TrainResult(
                        train_number=train.train_number,
                        train_name=train.train_name,
                        source=train.source,
                        destination=train.destination,
                        departure=train.departure,
                        arrival=train.arrival,
                        duration_minutes=train.duration_minutes,
                    )
                )

        return matched

    async def get_availability(
        self,
        train_number: str,
        journey_date: date,
        travel_class: TravelClass,
        quota: Quota = Quota.GENERAL,
    ) -> Availability:
        """Return deterministic seat availability and fare for given parameters."""
        train = await self.get_train(train_number)
        if not train:
            raise TrainNotFoundError(f"Train '{train_number}' not found.")

        supported = TRAIN_CLASSES.get(train_number, set())
        if travel_class not in supported:
            available_classes = ", ".join(c.value for c in supported)
            raise AvailabilityUnavailableError(
                f"Class '{travel_class.value}' is not offered on train {train_number} ({train.train_name}). "
                f"Available classes: {available_classes}"
            )

        # Calculate deterministic availability based on train number and class
        base_fare = BASE_FARES.get(travel_class, 500.0)
        fare = base_fare
        if quota in (Quota.TATKAL, Quota.PREMIUM_TATKAL):
            fare = round(base_fare * 1.3, 2)

        # Deterministic status and count
        if travel_class == TravelClass.CLASS_2A:
            status = AvailabilityStatus.AVAILABLE
            count = 18 if quota == Quota.GENERAL else 6
        elif travel_class == TravelClass.CLASS_3A:
            status = AvailabilityStatus.AVAILABLE
            count = 42 if quota == Quota.GENERAL else 12
        elif travel_class == TravelClass.CLASS_1A:
            status = AvailabilityStatus.AVAILABLE
            count = 4 if quota == Quota.GENERAL else 0
            if count == 0:
                status = AvailabilityStatus.NOT_AVAILABLE
        elif travel_class == TravelClass.CLASS_SL:
            status = AvailabilityStatus.RAC
            count = 12 if quota == Quota.GENERAL else 4
        elif travel_class == TravelClass.CLASS_CC:
            status = AvailabilityStatus.AVAILABLE
            count = 85 if quota == Quota.GENERAL else 20
        elif travel_class == TravelClass.CLASS_2S:
            status = AvailabilityStatus.AVAILABLE
            count = 120 if quota == Quota.GENERAL else 30
        else:
            status = AvailabilityStatus.AVAILABLE
            count = 25

        logger.info(
            "Availability resolved for train %s %s [%s/%s]: %s (%s)",
            train_number,
            journey_date,
            travel_class.value,
            quota.value,
            status.value,
            count,
        )

        return Availability(
            train_number=train_number,
            journey_date=journey_date,
            travel_class=travel_class,
            quota=quota,
            status=status,
            available_count=count,
            fare=fare,
        )

    async def get_train(self, train_number: str) -> Train | None:
        """Lookup train by train number."""
        clean_num = train_number.strip()
        for train in self._trains:
            if train.train_number == clean_num:
                return train
        return None
