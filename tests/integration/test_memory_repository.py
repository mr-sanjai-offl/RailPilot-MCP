"""Integration tests for MemoryRepository."""

import uuid

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from railpilot.database.models import User
from railpilot.exceptions import UnauthorizedResourceError
from railpilot.memory.enums import MemoryImportance, MemorySource, MemoryType
from railpilot.memory.repository import MemoryRepository


@pytest.mark.asyncio
async def test_memory_repository_save_and_retrieve(db_session: AsyncSession) -> None:
    """Verify saving a new preference and retrieving active preferences."""
    user = User(external_user_id=f"user_{uuid.uuid4()}", display_name="Memory Test User")
    db_session.add(user)
    await db_session.flush()

    repo = MemoryRepository(db_session)
    mem = await repo.save_or_update_preference(
        user_id=user.id,
        key="preferred_class",
        value="3A",
        memory_type=MemoryType.CLASS_PREFERENCE,
        importance=MemoryImportance.HIGH,
        source=MemorySource.USER_EXPLICIT,
    )

    assert mem.id is not None
    assert mem.user_id == user.id
    assert mem.key == "preferred_class"
    assert mem.value == "3A"
    assert mem.is_active is True

    # Retrieve active preferences
    active = await repo.list_active_by_user(user.id)
    assert len(active) == 1
    assert active[0].key == "preferred_class"
    assert active[0].value == "3A"


@pytest.mark.asyncio
async def test_memory_repository_duplicate_updates_in_place(db_session: AsyncSession) -> None:
    """Verify saving an existing preference updates value and normalized_value."""
    user = User(external_user_id=f"user_{uuid.uuid4()}", display_name="Duplicate Test User")
    db_session.add(user)
    await db_session.flush()

    repo = MemoryRepository(db_session)

    # First save: 3A
    saved1 = await repo.save_or_update_preference(
        user_id=user.id,
        key="preferred_class",
        value="3A",
        memory_type=MemoryType.CLASS_PREFERENCE,
        importance=MemoryImportance.MEDIUM,
    )
    original_id = saved1.id

    # Same key and value: refreshes metadata in place
    refreshed = await repo.save_or_update_preference(
        user_id=user.id,
        key="preferred_class",
        value="3A",
        importance=MemoryImportance.HIGH,
    )
    assert refreshed.id == original_id
    assert refreshed.importance_level == MemoryImportance.HIGH.value

    # Second save with changed value: deactivates old, creates new active entry
    saved2 = await repo.save_or_update_preference(
        user_id=user.id,
        key="preferred_class",
        value="2A",
        memory_type=MemoryType.CLASS_PREFERENCE,
        importance=MemoryImportance.HIGH,
    )

    # Ensure only 1 active record exists with value "2A"
    active = await repo.list_active_by_user(user.id)
    assert len(active) == 1
    assert active[0].id == saved2.id
    assert active[0].value == "2A"


@pytest.mark.asyncio
async def test_memory_repository_soft_deactivation(db_session: AsyncSession) -> None:
    """Verify deactivating a preference performs a soft delete (is_active=False)."""
    user = User(external_user_id=f"user_{uuid.uuid4()}", display_name="Deactivate Test User")
    db_session.add(user)
    await db_session.flush()

    repo = MemoryRepository(db_session)
    mem = await repo.save_or_update_preference(
        user_id=user.id,
        key="preferred_berth",
        value="LOWER",
        memory_type=MemoryType.TRAVEL_PREFERENCE,
    )

    # Deactivate by ID
    deactivated = await repo.deactivate(mem.id, user.id)
    assert deactivated is True

    # Active preferences should now be empty
    active = await repo.list_active_by_user(user.id)
    assert len(active) == 0

    # Deactivating non-existent preference returns False
    res = await repo.deactivate(uuid.uuid4(), user.id)
    assert res is False


@pytest.mark.asyncio
async def test_memory_repository_deactivate_by_key(db_session: AsyncSession) -> None:
    """Verify deactivating preferences by key."""
    user = User(external_user_id=f"user_{uuid.uuid4()}", display_name="Key Deactivate User")
    db_session.add(user)
    await db_session.flush()

    repo = MemoryRepository(db_session)
    await repo.save_or_update_preference(
        user_id=user.id,
        key="quota",
        value="TATKAL",
        memory_type=MemoryType.QUOTA_PREFERENCE,
    )

    count = await repo.deactivate_by_key("quota", user.id)
    assert count == 1

    active = await repo.list_active_by_user(user.id)
    assert len(active) == 0


@pytest.mark.asyncio
async def test_memory_repository_user_isolation(db_session: AsyncSession) -> None:
    """Verify strict user isolation for preferences."""
    user_a = User(external_user_id=f"user_a_{uuid.uuid4()}", display_name="User A")
    user_b = User(external_user_id=f"user_b_{uuid.uuid4()}", display_name="User B")
    db_session.add_all([user_a, user_b])
    await db_session.flush()

    repo = MemoryRepository(db_session)
    mem_a = await repo.save_or_update_preference(
        user_id=user_a.id,
        key="home_station",
        value="ED",
        memory_type=MemoryType.STATION_PREFERENCE,
    )

    # User B should not see User A's preference
    active_b = await repo.list_active_by_user(user_b.id)
    assert len(active_b) == 0

    # User B attempting to access User A's memory by ID raises UnauthorizedResourceError
    with pytest.raises(UnauthorizedResourceError):
        await repo.get_by_id_and_user(mem_a.id, user_b.id)

    # User A's preference is intact
    active_a = await repo.list_active_by_user(user_a.id)
    assert len(active_a) == 1
    assert active_a[0].value == "ED"
