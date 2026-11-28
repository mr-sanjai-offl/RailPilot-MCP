"""Integration tests for database models, relationships, and constraints."""

from datetime import UTC, date, datetime

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from railpilot.database.models import (
    Booking,
    BookingState,
    BookingStatus,
    JobStatus,
    Memory,
    Passenger,
    Preference,
    ScheduledJob,
    User,
)


@pytest.mark.asyncio
async def test_user_cascade_relationships(db_session: AsyncSession) -> None:
    """Test that cascading delete cleanly removes associated child entities."""
    # 1. Create User
    user = User(external_user_id="user_cascade_test", display_name="Cascade User")
    db_session.add(user)
    await db_session.flush()

    # 2. Add Passenger
    passenger = Passenger(user_id=user.id, name="Child Passenger", age=10, gender="F")
    db_session.add(passenger)

    # 3. Add Booking & BookingState
    booking = Booking(
        user_id=user.id,
        journey_date=date(2026, 12, 25),
        source="MAS",
        destination="SBC",
        travel_class="CC",
        quota="GN",
        status=BookingStatus.DRAFT,
    )
    db_session.add(booking)
    await db_session.flush()

    state = BookingState(booking_id=booking.id, state="DRAFT_CREATED", context={"step": 1})
    db_session.add(state)

    # 4. Add Preference
    pref = Preference(user_id=user.id, key="meal_preference", value="VEG")
    db_session.add(pref)

    # 5. Add ScheduledJob
    job = ScheduledJob(
        user_id=user.id,
        booking_id=booking.id,
        job_type="TATKAL_PREPARATION",
        execute_at=datetime.now(UTC),
        status=JobStatus.PENDING,
    )
    db_session.add(job)

    # 6. Add Memory
    mem = Memory(
        user_id=user.id,
        memory_type="FACT",
        content="Travels often between MAS and SBC",
        importance=0.8,
        confidence=1.0,
    )
    db_session.add(mem)
    await db_session.flush()

    # Verify entities exist
    user_passengers = await db_session.execute(
        select(Passenger).where(Passenger.user_id == user.id)
    )
    assert len(user_passengers.scalars().all()) == 1

    # Delete User and verify cascade
    await db_session.delete(user)
    await db_session.flush()

    passengers_after = await db_session.execute(
        select(Passenger).where(Passenger.user_id == user.id)
    )
    assert len(passengers_after.scalars().all()) == 0

    bookings_after = await db_session.execute(select(Booking).where(Booking.user_id == user.id))
    assert len(bookings_after.scalars().all()) == 0
