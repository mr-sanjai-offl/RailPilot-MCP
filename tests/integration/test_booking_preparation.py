"""Integration tests for booking preparation and workflow validation."""

import uuid
from datetime import date, timedelta

import pytest

from railpilot.booking.service import BookingService
from railpilot.database.session import DatabaseManager
from railpilot.schemas.enums import BookingWorkflowState
from railpilot.services.passenger import PassengerService


@pytest.mark.asyncio
async def test_prepare_booking_incomplete_reports_missing_fields(
    test_db_manager: DatabaseManager,
) -> None:
    """An incomplete booking (missing train & passengers) must report missing fields."""
    passenger_service = PassengerService(test_db_manager)
    booking_service = BookingService(
        db_manager=test_db_manager, passenger_service=passenger_service
    )

    user_id = await passenger_service.get_or_create_user("prep_user_incomplete", "Test User")
    journey_date = date.today() + timedelta(days=20)

    # 1. Save an initial booking without train or passengers
    saved = await booking_service.save_booking(
        user_id=user_id,
        source="Erode",
        destination="Chennai",
        journey_date=journey_date,
        travel_class="2A",
        quota="GENERAL",
    )
    booking_id = uuid.UUID(saved["booking_id"])

    # 2. Prepare booking
    prep_result = await booking_service.prepare_booking(booking_id, user_id)
    assert prep_result["status"] == "incomplete"
    assert "train" in prep_result["missing"]
    assert "passengers" in prep_result["missing"]


@pytest.mark.asyncio
async def test_prepare_booking_complete_transitions_to_review(
    test_db_manager: DatabaseManager,
) -> None:
    """A fully specified booking transitions successfully to REVIEW state."""
    passenger_service = PassengerService(test_db_manager)
    booking_service = BookingService(
        db_manager=test_db_manager, passenger_service=passenger_service
    )

    user_id = await passenger_service.get_or_create_user("prep_user_complete", "Test Complete")
    p1 = await passenger_service.add_passenger(user_id, "Passenger One", 28, "M")
    p2 = await passenger_service.add_passenger(user_id, "Passenger Two", 26, "F")

    journey_date = date.today() + timedelta(days=15)

    # 1. Save booking with route & date
    saved = await booking_service.save_booking(
        user_id=user_id,
        source="ED",
        destination="MAS",
        journey_date=journey_date,
        travel_class="2A",
        quota="GENERAL",
    )
    booking_id = uuid.UUID(saved["booking_id"])

    # 2. Select train
    train_ctx = await booking_service.select_train(booking_id, "12674", user_id)
    assert train_ctx["state"] == BookingWorkflowState.TRAIN_SELECTED.value

    # 3. Select passengers
    pass_ctx = await booking_service.select_passengers(booking_id, [p1.id, p2.id], user_id)
    assert pass_ctx["state"] == BookingWorkflowState.PASSENGERS_READY.value

    # 4. Prepare booking -> should transition to REVIEW
    prep_result = await booking_service.prepare_booking(booking_id, user_id)
    assert prep_result["status"] == "ready_for_review"
    assert prep_result["state"] == BookingWorkflowState.REVIEW.value

    # 5. Verify context reflects REVIEW state
    active_ctx = await booking_service.get_booking_context(booking_id, user_id)
    assert active_ctx["state"] == BookingWorkflowState.REVIEW.value
    assert active_ctx["train"]["number"] == "12674"
    assert active_ctx["passenger_count"] == 2
