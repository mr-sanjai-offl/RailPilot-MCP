"""Booking domain service coordinating search, selection, validation, and workflow state."""

import logging
import uuid
from datetime import date
from typing import Any

from railpilot.booking.validators import validate_journey_date, validate_route
from railpilot.config import Settings, get_settings
from railpilot.database.models.booking import Booking
from railpilot.database.repositories.booking import BookingRepository
from railpilot.database.session import DatabaseManager, get_db_manager
from railpilot.exceptions import (
    BookingNotFoundError,
    TrainNotFoundError,
    ValidationError,
)
from railpilot.railway.base import RailwayProvider
from railpilot.railway.mock import MockRailwayProvider
from railpilot.railway.schemas import (
    Availability,
    TrainResult,
    TrainSearchRequest,
)
from railpilot.schemas.enums import (
    AvailabilityStatus,
    BookingWorkflowState,
    Quota,
    TravelClass,
)
from railpilot.services.passenger import PassengerService

logger = logging.getLogger(__name__)


class BookingService:
    """Core booking service orchestrating workflow lifecycle and external railway provider."""

    def __init__(
        self,
        db_manager: DatabaseManager | None = None,
        railway_provider: RailwayProvider | None = None,
        passenger_service: PassengerService | None = None,
        settings: Settings | None = None,
    ) -> None:
        self.db_manager = db_manager or get_db_manager()
        self.provider = railway_provider or MockRailwayProvider()
        self.passenger_service = passenger_service or PassengerService(self.db_manager)
        self.settings = settings or get_settings()

    async def search_trains(
        self,
        source: str,
        destination: str,
        journey_date: date,
        travel_class: TravelClass | None = None,
        quota: Quota | None = None,
    ) -> tuple[str, str, list[TrainResult]]:
        """Resolve stations, validate parameters, and query railway provider for trains."""
        src_station = self.provider.station_resolver.resolve(source)
        dst_station = self.provider.station_resolver.resolve(destination)

        validate_route(src_station, dst_station)
        validate_journey_date(journey_date, self.settings)

        request = TrainSearchRequest(
            source=src_station.code,
            destination=dst_station.code,
            journey_date=journey_date,
            travel_class=travel_class,
            quota=quota,
        )

        trains = await self.provider.search_trains(request)
        return src_station.code, dst_station.code, trains

    async def get_availability(
        self,
        train_number: str,
        journey_date: date,
        travel_class: TravelClass,
        quota: Quota = Quota.GENERAL,
    ) -> Availability:
        """Check seat availability and pricing for a train."""
        validate_journey_date(journey_date, self.settings)
        return await self.provider.get_availability(
            train_number=train_number,
            journey_date=journey_date,
            travel_class=travel_class,
            quota=quota,
        )

    async def select_train(
        self,
        booking_id: uuid.UUID,
        train_number: str,
        user_id: uuid.UUID,
    ) -> dict[str, Any]:
        """Validate train existence and link it to the specified booking."""
        async with self.db_manager.session() as session:
            repo = BookingRepository(session)
            booking = await repo.get_by_id_and_user(booking_id, user_id)
            if not booking:
                raise BookingNotFoundError(
                    f"Booking '{booking_id}' not found for user '{user_id}'."
                )

            # Verify train exists and operates on the booking route
            train = await self.provider.get_train(train_number)
            if not train:
                raise TrainNotFoundError(f"Train number '{train_number}' does not exist.")

            if train.source != booking.source or train.destination != booking.destination:
                raise ValidationError(
                    f"Train {train_number} operates {train.source}->{train.destination}, "
                    f"which does not match booking route {booking.source}->{booking.destination}."
                )

            # Check availability to calculate fare
            try:
                tc = TravelClass.from_str(booking.travel_class)
                q = Quota.from_str(booking.quota)
                avail = await self.provider.get_availability(
                    train_number=train_number,
                    journey_date=booking.journey_date,
                    travel_class=tc,
                    quota=q,
                )
                fare = avail.fare
            except Exception as exc:  # noqa: BLE001
                logger.warning("Could not auto-calculate fare for train %s: %s", train_number, exc)
                fare = None

            updated = await repo.update_train_selection(
                booking_id=booking_id,
                user_id=user_id,
                train_number=train.train_number,
                train_name=train.train_name,
                fare=fare,
            )

            logger.info("Selected train %s for booking %s", train.train_number, booking_id)
            return self._format_context(updated)

    async def select_passengers(
        self,
        booking_id: uuid.UUID,
        passenger_ids: list[uuid.UUID],
        user_id: uuid.UUID,
    ) -> dict[str, Any]:
        """Validate passenger ownership and assign to booking."""
        if not passenger_ids:
            raise ValidationError("At least one passenger must be selected.")

        # Validate all passenger IDs belong to user
        await self.passenger_service.validate_passenger_ownership(user_id, passenger_ids)

        async with self.db_manager.session() as session:
            repo = BookingRepository(session)
            updated = await repo.update_passengers(
                booking_id=booking_id,
                user_id=user_id,
                passenger_ids=[str(pid) for pid in passenger_ids],
            )
            logger.info("Assigned %d passengers to booking %s", len(passenger_ids), booking_id)
            return self._format_context(updated)

    async def get_booking_context(
        self,
        booking_id: uuid.UUID | None,
        user_id: uuid.UUID,
    ) -> dict[str, Any]:
        """Fetch active booking context for the user."""
        async with self.db_manager.session() as session:
            repo = BookingRepository(session)
            if booking_id:
                booking = await repo.get_by_id_and_user(booking_id, user_id)
                if not booking:
                    raise BookingNotFoundError(
                        f"Booking '{booking_id}' not found for user '{user_id}'."
                    )
            else:
                booking = await repo.get_active_booking(user_id)
                if not booking:
                    return {
                        "status": "ok",
                        "booking_id": None,
                        "state": BookingWorkflowState.IDLE.value,
                        "message": "No active booking found. Start a new train search.",
                    }

            return self._format_context(booking)

    async def prepare_booking(
        self,
        booking_id: uuid.UUID,
        user_id: uuid.UUID,
    ) -> dict[str, Any]:
        """Audit booking completeness for human review handoff.

        If any detail is missing, returns missing field list without changing state.
        If all details are present, advances state machine to REVIEW.
        """
        async with self.db_manager.session() as session:
            repo = BookingRepository(session)
            booking = await repo.get_by_id_and_user(booking_id, user_id)
            if not booking:
                raise BookingNotFoundError(
                    f"Booking '{booking_id}' not found for user '{user_id}'."
                )

            missing: list[str] = []

            # 1. Route
            if not booking.source or not booking.destination:
                missing.append("route")

            # 2. Journey Date
            if not booking.journey_date:
                missing.append("journey_date")

            # 3. Class and Quota
            if not booking.travel_class:
                missing.append("travel_class")
            if not booking.quota:
                missing.append("quota")

            # 4. Train selection
            if not booking.train_number:
                missing.append("train")

            # 5. Passengers
            if not booking.passenger_ids:
                missing.append("passengers")

            # 6. Availability check if train and date are present
            if booking.train_number and booking.journey_date and booking.travel_class:
                try:
                    tc = TravelClass.from_str(booking.travel_class)
                    q = Quota.from_str(booking.quota)
                    avail = await self.provider.get_availability(
                        train_number=booking.train_number,
                        journey_date=booking.journey_date,
                        travel_class=tc,
                        quota=q,
                    )
                    if avail.status == AvailabilityStatus.NOT_AVAILABLE:
                        missing.append("seat_availability")
                except Exception as exc:  # noqa: BLE001
                    logger.warning("Availability validation check failed: %s", exc)
                    missing.append("seat_availability")

            if missing:
                logger.info("Booking %s incomplete. Missing fields: %s", booking_id, missing)
                return {
                    "status": "incomplete",
                    "booking_id": str(booking.id),
                    "state": booking.workflow_state.value,
                    "missing": missing,
                }

            # All required fields present -> Advance state to REVIEW
            updated = await repo.update_workflow_state(
                booking_id=booking_id,
                user_id=user_id,
                target_state=BookingWorkflowState.REVIEW,
                context_data={"action": "prepare_booking_reviewed"},
            )

            logger.info("Booking %s prepared and advanced to REVIEW state.", booking_id)
            return {
                "status": "ready_for_review",
                "booking_id": str(updated.id),
                "state": updated.workflow_state.value,
                "context": self._format_context(updated),
            }

    async def save_booking(
        self,
        user_id: uuid.UUID,
        source: str,
        destination: str,
        journey_date: date,
        travel_class: str,
        quota: str = "GENERAL",
        train_number: str | None = None,
        train_name: str | None = None,
        passenger_ids: list[str] | None = None,
        booking_id: uuid.UUID | None = None,
    ) -> dict[str, Any]:
        """Idempotently persist or update a booking context."""
        src_station = self.provider.station_resolver.resolve(source)
        dst_station = self.provider.station_resolver.resolve(destination)
        validate_route(src_station, dst_station)
        validate_journey_date(journey_date, self.settings)

        tc = TravelClass.from_str(travel_class)
        q = Quota.from_str(quota)

        async with self.db_manager.session() as session:
            repo = BookingRepository(session)
            if booking_id:
                booking = await repo.get_by_id_and_user(booking_id, user_id)
                if not booking:
                    raise BookingNotFoundError(
                        f"Booking '{booking_id}' not found for user '{user_id}'."
                    )
                booking.source = src_station.code
                booking.destination = dst_station.code
                booking.journey_date = journey_date
                booking.travel_class = tc.value
                booking.quota = q.value
                if train_number:
                    booking.train_number = train_number
                if train_name:
                    booking.train_name = train_name
                if passenger_ids is not None:
                    booking.passenger_ids = passenger_ids
                await session.flush()
                await session.refresh(booking)
            else:
                # Determine initial workflow state based on provided parameters
                initial_state = BookingWorkflowState.DETAILS_COMPLETE
                if train_number:
                    initial_state = (
                        BookingWorkflowState.PASSENGERS_READY
                        if passenger_ids
                        else BookingWorkflowState.TRAIN_SELECTED
                    )

                booking = await repo.create_booking(
                    user_id=user_id,
                    source=src_station.code,
                    destination=dst_station.code,
                    journey_date=journey_date,
                    travel_class=tc.value,
                    quota=q.value,
                    train_number=train_number,
                    train_name=train_name,
                    initial_state=initial_state,
                )
                if passenger_ids:
                    booking.passenger_ids = passenger_ids
                    await session.flush()
                    await session.refresh(booking)

            logger.info("Persisted booking %s for user %s", booking.id, user_id)
            return self._format_context(booking)

    @staticmethod
    def _format_context(booking: Booking) -> dict[str, Any]:
        """Serialize compact, low-token booking context."""
        return {
            "status": "ok",
            "booking_id": str(booking.id),
            "state": booking.workflow_state.value,
            "journey": {
                "source": booking.source,
                "destination": booking.destination,
                "journey_date": str(booking.journey_date),
            },
            "train": {
                "number": booking.train_number,
                "name": booking.train_name,
            }
            if booking.train_number
            else None,
            "travel_class": booking.travel_class,
            "quota": booking.quota,
            "fare": booking.fare,
            "passenger_count": len(booking.passenger_ids),
            "passenger_ids": booking.passenger_ids,
        }
