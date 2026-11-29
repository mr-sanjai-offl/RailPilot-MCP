"""Integration tests for BrowserHandoffService."""

import uuid
from datetime import UTC, date, datetime, timedelta

import pytest

from railpilot.booking.service import BookingService
from railpilot.browser.enums import BrowserHandoffResult, BrowserSessionStatus
from railpilot.browser.service import BrowserHandoffService
from railpilot.database.models import Booking
from railpilot.database.session import DatabaseManager
from railpilot.exceptions import (
    BookingNotHandoffReadyError,
    InvalidBrowserSessionTransitionError,
)
from railpilot.schemas.enums import BookingWorkflowState
from railpilot.services.passenger import PassengerService


@pytest.mark.asyncio
async def test_service_create_browser_handoff_success(
    test_db_manager: DatabaseManager,
) -> None:
    """Verify creating a browser handoff for a prepared booking."""
    passenger_service = PassengerService(test_db_manager)
    booking_service = BookingService(
        db_manager=test_db_manager, passenger_service=passenger_service
    )
    service = BrowserHandoffService(test_db_manager)

    user_id = await passenger_service.get_or_create_user(f"user_svc_{uuid.uuid4()}", "Service User")
    saved = await booking_service.save_booking(
        user_id=user_id,
        source="ED",
        destination="MAS",
        journey_date=date.today() + timedelta(days=10),
        travel_class="3A",
        quota="GN",
    )
    booking_id = uuid.UUID(saved["booking_id"])

    # Transition booking to REVIEW with complete parameters
    async with test_db_manager.session() as db:
        booking = await db.get(Booking, booking_id)
        assert booking is not None
        booking.train_number = "12674"
        booking.train_name = "Cheran Express"
        booking.passenger_ids = ["p-123"]
        booking.workflow_state = BookingWorkflowState.REVIEW.value
        await db.commit()

    # Create browser handoff
    res = await service.create_browser_handoff(booking_id=booking_id, user_id=user_id)
    assert res["status"] == "ok"
    data = res["data"]

    assert data["session_id"] is not None
    assert data["booking_id"] == str(booking_id)
    assert data["status"] in (
        BrowserSessionStatus.READY.value,
        BrowserSessionStatus.USER_ACTION_REQUIRED.value,
    )
    assert "token" in data["handoff"]
    assert data["handoff"]["token"] is not None


@pytest.mark.asyncio
async def test_service_create_browser_handoff_idempotent(
    test_db_manager: DatabaseManager,
) -> None:
    """Subsequent create calls for same active booking return existing session."""
    passenger_service = PassengerService(test_db_manager)
    service = BrowserHandoffService(test_db_manager)

    user_id = await passenger_service.get_or_create_user(f"user_idem_{uuid.uuid4()}", "Idem User")

    async with test_db_manager.session() as db:
        booking = Booking(
            user_id=user_id,
            source="ED",
            destination="MAS",
            journey_date=date.today() + timedelta(days=10),
            travel_class="3A",
            quota="GN",
            train_number="12674",
            train_name="Cheran Express",
            passenger_ids=["p-123"],
            workflow_state=BookingWorkflowState.REVIEW.value,
        )
        db.add(booking)
        await db.commit()
        await db.refresh(booking)
        booking_id = booking.id

    res1 = await service.create_browser_handoff(booking_id=booking_id, user_id=user_id)
    res2 = await service.create_browser_handoff(booking_id=booking_id, user_id=user_id)

    # Re-returns the existing session
    assert res1["status"] == "ok"
    assert res2["status"] == "ok"
    assert res1["data"]["session_id"] == res2["data"]["session_id"]


@pytest.mark.asyncio
async def test_service_create_handoff_unready_booking_rejected(
    test_db_manager: DatabaseManager,
) -> None:
    """Bookings not in review or handoff state cannot create browser sessions."""
    passenger_service = PassengerService(test_db_manager)
    service = BrowserHandoffService(test_db_manager)

    user_id = await passenger_service.get_or_create_user(
        f"user_unready_{uuid.uuid4()}", "Unready User"
    )

    async with test_db_manager.session() as db:
        booking = Booking(
            user_id=user_id,
            source="ED",
            destination="MAS",
            journey_date=date.today() + timedelta(days=10),
            travel_class="3A",
            quota="GN",
            workflow_state=BookingWorkflowState.SEARCHING.value,
        )
        db.add(booking)
        await db.commit()
        await db.refresh(booking)
        booking_id = booking.id

    with pytest.raises(BookingNotHandoffReadyError):
        await service.create_browser_handoff(booking_id=booking_id, user_id=user_id)


@pytest.mark.asyncio
async def test_service_close_and_complete_session(
    test_db_manager: DatabaseManager,
) -> None:
    """Verify closing and completing a browser session."""
    passenger_service = PassengerService(test_db_manager)
    service = BrowserHandoffService(test_db_manager)

    user_id = await passenger_service.get_or_create_user(f"user_flow_{uuid.uuid4()}", "Flow User")

    async with test_db_manager.session() as db:
        booking = Booking(
            user_id=user_id,
            source="ED",
            destination="MAS",
            journey_date=date.today() + timedelta(days=10),
            travel_class="3A",
            quota="GN",
            train_number="12674",
            train_name="Cheran Express",
            passenger_ids=["p-123"],
            workflow_state=BookingWorkflowState.REVIEW.value,
        )
        db.add(booking)
        await db.commit()
        await db.refresh(booking)
        booking_id = booking.id

    # Create session 1 and close it
    res1 = await service.create_browser_handoff(booking_id=booking_id, user_id=user_id)
    assert res1["status"] == "ok"
    sid1 = uuid.UUID(res1["data"]["session_id"])
    closed = await service.close_browser_session(
        session_id=sid1, user_id=user_id, reason="User cancelled"
    )
    assert closed["status"] == "ok"
    assert closed["data"]["status"] == BrowserSessionStatus.CLOSED.value

    # Closing again should raise error
    with pytest.raises(InvalidBrowserSessionTransitionError):
        await service.close_browser_session(session_id=sid1, user_id=user_id)

    # Create session 2 and complete it
    res2 = await service.create_browser_handoff(booking_id=booking_id, user_id=user_id)
    assert res2["status"] == "ok"
    sid2 = uuid.UUID(res2["data"]["session_id"])
    completed = await service.complete_browser_handoff(
        session_id=sid2,
        user_id=user_id,
        result=BrowserHandoffResult.BOOKING_SUBMITTED,
    )
    assert completed["status"] == "ok"
    assert completed["data"]["status"] == BrowserSessionStatus.COMPLETED.value
    assert completed["data"]["result"] == BrowserHandoffResult.BOOKING_SUBMITTED.value


@pytest.mark.asyncio
async def test_service_expire_stale_sessions(
    test_db_manager: DatabaseManager,
) -> None:
    """Verify background sweep transitions overdue sessions to EXPIRED."""
    passenger_service = PassengerService(test_db_manager)
    service = BrowserHandoffService(test_db_manager)

    user_id = await passenger_service.get_or_create_user(f"user_sweep_{uuid.uuid4()}", "Sweep User")

    async with test_db_manager.session() as db:
        booking = Booking(
            user_id=user_id,
            source="ED",
            destination="MAS",
            journey_date=date.today() + timedelta(days=10),
            travel_class="3A",
            quota="GN",
            workflow_state=BookingWorkflowState.REVIEW.value,
        )
        db.add(booking)
        await db.flush()

        from railpilot.browser.repository import BrowserSessionRepository
        from railpilot.browser.security import generate_handoff_token, hash_handoff_token

        repo = BrowserSessionRepository(db)
        stale = await repo.create_session(
            user_id=user_id,
            booking_id=booking.id,
            handoff_token_hash=hash_handoff_token(generate_handoff_token()),
            expires_at=datetime.now(UTC) - timedelta(minutes=10),
        )
        stale_id = stale.id
        await db.commit()

    count = await service.expire_stale_sessions()
    assert count >= 1

    # Verify stale session is now EXPIRED
    res = await service.get_browser_session(stale_id, user_id)
    assert res["status"] == "ok"
    assert res["data"]["status"] == BrowserSessionStatus.EXPIRED.value
