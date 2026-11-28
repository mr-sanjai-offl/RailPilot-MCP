"""Integration tests for database connectivity, session manager, and repositories."""

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from railpilot.database.repositories import (
    PreferenceRepository,
    UserRepository,
)
from railpilot.database.session import DatabaseManager


@pytest.mark.asyncio
async def test_database_manager_health(test_db_manager: DatabaseManager) -> None:
    """Test that check_health returns True on an active database engine."""
    healthy = await test_db_manager.check_health()
    assert healthy is True


@pytest.mark.asyncio
async def test_user_repository_crud(db_session: AsyncSession) -> None:
    """Test User repository create, retrieve, and get_or_create."""
    repo = UserRepository(db_session)

    # Create user
    user, created = await repo.get_or_create("ext_user_001", "Priya Nair")
    assert created is True
    assert user.external_user_id == "ext_user_001"
    assert user.display_name == "Priya Nair"

    # Retrieve existing
    existing, created_again = await repo.get_or_create("ext_user_001")
    assert created_again is False
    assert existing.id == user.id

    # Lookup by external id
    found = await repo.get_by_external_id("ext_user_001")
    assert found is not None
    assert found.id == user.id


@pytest.mark.asyncio
async def test_preference_repository(db_session: AsyncSession) -> None:
    """Test Preference repository set and lookup."""
    user_repo = UserRepository(db_session)
    pref_repo = PreferenceRepository(db_session)

    user, _ = await user_repo.get_or_create("pref_user_1", "Test")

    # Set preference
    pref = await pref_repo.set_preference(user.id, "preferred_class", "2A")
    assert pref.key == "preferred_class"
    assert pref.value == "2A"

    # Update preference
    updated = await pref_repo.set_preference(user.id, "preferred_class", "3A")
    assert updated.value == "3A"

    # List preferences
    prefs = await pref_repo.list_by_user_id(user.id)
    assert len(prefs) == 1
    assert prefs[0].key == "preferred_class"
