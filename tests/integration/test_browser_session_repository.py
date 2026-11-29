"""Integration tests for BrowserSessionRepository."""

import uuid
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from railpilot.browser.enums import BrowserSessionStatus
from railpilot.browser.repository import BrowserSessionRepository
from railpilot.browser.security import generate_handoff_token, hash_handoff_token
from railpilot.database.models import Booking, User
from railpilot.exceptions import BrowserSessionNotFoundError, UnauthorizedResourceError


@pytest.mark.asyncio
async def test_repository_create_and_get_session(db_session: AsyncSession) -> None:
    """Verify creating and retrieving a browser handoff session."""
    user = User(external_user_id=f"user_{uuid.uuid4()}", display_name="Browser User")
    db_session.add(user)
    await db_session.flush()

    booking = Booking(
        user_id=user.id,
        source="ED",
        destination="MAS",
        journey_date=datetime.now(UTC).date() + timedelta(days=5),
        travel_class="3A",
        quota="GN",
        workflow_state="REVIEW",
    )
    db_session.add(booking)
    await db_session.flush()

    raw_token = generate_handoff_token()
    token_hash = hash_handoff_token(raw_token)
    expires_at = datetime.now(UTC) + timedelta(minutes=15)

    repo = BrowserSessionRepository(db_session)
    session = await repo.create_session(
        user_id=user.id,
        booking_id=booking.id,
        handoff_token_hash=token_hash,
        expires_at=expires_at,
        provider="mock",
        session_context={"source": "ED", "destination": "MAS", "train": "12674"},
    )

    assert session.id is not None
    assert session.user_id == user.id
    assert session.booking_id == booking.id
    assert session.handoff_token_hash == token_hash
    assert session.status in (BrowserSessionStatus.READY, BrowserSessionStatus.READY.value)
    assert session.provider == "mock"
    assert session.session_context == {"source": "ED", "destination": "MAS", "train": "12674"}

    # Fetch by id and user
    fetched = await repo.get_by_id_and_user(session.id, user.id)
    assert fetched.id == session.id
    assert fetched.user_id == user.id


@pytest.mark.asyncio
async def test_repository_user_isolation(db_session: AsyncSession) -> None:
    """Verify user A cannot access user B's browser session."""
    user_a = User(external_user_id=f"user_a_{uuid.uuid4()}", display_name="User A")
    user_b = User(external_user_id=f"user_b_{uuid.uuid4()}", display_name="User B")
    db_session.add_all([user_a, user_b])
    await db_session.flush()

    booking_a = Booking(
        user_id=user_a.id,
        source="ED",
        destination="MAS",
        journey_date=datetime.now(UTC).date() + timedelta(days=5),
        travel_class="3A",
        quota="GN",
        workflow_state="REVIEW",
    )
    db_session.add(booking_a)
    await db_session.flush()

    repo = BrowserSessionRepository(db_session)
    session_a = await repo.create_session(
        user_id=user_a.id,
        booking_id=booking_a.id,
        handoff_token_hash=hash_handoff_token(generate_handoff_token()),
        expires_at=datetime.now(UTC) + timedelta(minutes=15),
    )

    # User B attempting to access User A's session raises UnauthorizedResourceError
    with pytest.raises(UnauthorizedResourceError):
        await repo.get_by_id_and_user(session_a.id, user_b.id)

    # Non-existent session raises BrowserSessionNotFoundError
    with pytest.raises(BrowserSessionNotFoundError):
        await repo.get_by_id_and_user(uuid.uuid4(), user_a.id)


@pytest.mark.asyncio
async def test_repository_get_active_by_booking(db_session: AsyncSession) -> None:
    """Verify get_active_by_booking only returns unexpired active sessions."""
    user = User(external_user_id=f"user_{uuid.uuid4()}", display_name="User Active")
    db_session.add(user)
    await db_session.flush()

    booking = Booking(
        user_id=user.id,
        source="ED",
        destination="MAS",
        journey_date=datetime.now(UTC).date() + timedelta(days=5),
        travel_class="3A",
        quota="GN",
        workflow_state="REVIEW",
    )
    db_session.add(booking)
    await db_session.flush()

    repo = BrowserSessionRepository(db_session)

    # 1. Active unexpired session
    active_session = await repo.create_session(
        user_id=user.id,
        booking_id=booking.id,
        handoff_token_hash=hash_handoff_token(generate_handoff_token()),
        expires_at=datetime.now(UTC) + timedelta(minutes=10),
    )

    fetched = await repo.get_active_by_booking(booking.id)
    assert fetched is not None
    assert fetched.id == active_session.id

    # 2. Update to CLOSED
    await repo.update_status(active_session, BrowserSessionStatus.CLOSED)
    fetched_closed = await repo.get_active_by_booking(booking.id)
    assert fetched_closed is None


@pytest.mark.asyncio
async def test_repository_get_expired_sessions(db_session: AsyncSession) -> None:
    """Verify querying stale sessions that need expiration."""
    user = User(external_user_id=f"user_exp_{uuid.uuid4()}", display_name="User Expired")
    db_session.add(user)
    await db_session.flush()

    booking = Booking(
        user_id=user.id,
        source="ED",
        destination="MAS",
        journey_date=datetime.now(UTC).date() + timedelta(days=5),
        travel_class="3A",
        quota="GN",
        workflow_state="REVIEW",
    )
    db_session.add(booking)
    await db_session.flush()

    repo = BrowserSessionRepository(db_session)

    # Create session already in past
    stale_session = await repo.create_session(
        user_id=user.id,
        booking_id=booking.id,
        handoff_token_hash=hash_handoff_token(generate_handoff_token()),
        expires_at=datetime.now(UTC) - timedelta(minutes=5),
    )

    expired_list = await repo.get_expired_sessions()
    expired_ids = [s.id for s in expired_list]
    assert stale_session.id in expired_ids
