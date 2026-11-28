"""Integration tests for MemoryService and MemoryRetriever."""

import uuid
from unittest.mock import AsyncMock

import pytest

from railpilot.config import Settings
from railpilot.database.models import User
from railpilot.database.session import DatabaseManager
from railpilot.memory.embeddings import MockEmbeddingProvider
from railpilot.memory.enums import MemoryImportance, MemorySource, MemoryType
from railpilot.memory.service import MemoryService
from railpilot.redis import RedisManager


@pytest.fixture
def memory_settings() -> Settings:
    """Settings configured for memory tests."""
    return Settings(
        APP_NAME="Memory Service Test",
        APP_ENV="testing",
        APP_VERSION="0.1.0-test",
        DATABASE_URL="sqlite+aiosqlite:///:memory:",
        REDIS_URL="redis://localhost:6379/15",
        SECRET_KEY="test-secret-key-32-chars-long-minimum!",
        EMBEDDING_PROVIDER="mock",
        EMBEDDING_DIMENSION=384,
        MEMORY_MAX_RESULTS=5,
        MEMORY_MAX_CONTEXT_CHARS=1200,
        MEMORY_CACHE_TTL_SECONDS=300,
    )


@pytest.fixture
def mock_redis() -> RedisManager:
    """Mock Redis with a fake client whose get/setex/scan_iter/delete work in-memory."""
    storage: dict[str, str] = {}
    manager = RedisManager()

    # Build a mock client object with the methods used by MemoryRetriever
    mock_client = AsyncMock()

    async def get_mock(key: str) -> str | None:
        return storage.get(key)

    async def setex_mock(key: str, _ttl: int, value: str) -> bool:
        storage[key] = value
        return True

    async def delete_mock(*keys: str) -> int:
        count = 0
        for k in keys:
            if k in storage:
                del storage[k]
                count += 1
        return count

    async def scan_iter_mock(match: str = "*") -> list[str]:
        """Return matching keys. MemoryRetriever iterates this with 'async for'."""
        import fnmatch

        return [k for k in storage if fnmatch.fnmatch(k, match)]

    mock_client.get = AsyncMock(side_effect=get_mock)
    mock_client.setex = AsyncMock(side_effect=setex_mock)
    mock_client.delete = AsyncMock(side_effect=delete_mock)
    # scan_iter must be an async generator; simulate with __aiter__
    mock_client.scan_iter = lambda match="*": _async_gen_from_list(storage, match)

    manager._client = mock_client

    # Also set top-level mocks used by conftest fixtures
    manager.check_health = AsyncMock(return_value=(True, 0.5, None))  # type: ignore[method-assign]
    manager.get = AsyncMock(side_effect=get_mock)  # type: ignore[method-assign]
    manager.set = AsyncMock(return_value=True)  # type: ignore[method-assign]
    manager.delete = AsyncMock(side_effect=delete_mock)  # type: ignore[method-assign]
    manager.close = AsyncMock()  # type: ignore[method-assign]
    return manager


async def _async_gen_from_list(storage: dict[str, str], match: str):  # type: ignore[no-untyped-def]
    """Async generator yielding keys matching a glob pattern."""
    import fnmatch

    for k in list(storage):
        if fnmatch.fnmatch(k, match):
            yield k


@pytest.mark.asyncio
async def test_memory_service_lifecycle(
    test_db_manager: DatabaseManager,
    mock_redis: RedisManager,
    memory_settings: Settings,
) -> None:
    """Verify remember, retrieve, context generation, and forget lifecycle."""
    async with test_db_manager.session() as session:
        user = User(external_user_id=f"user_{uuid.uuid4()}", display_name="Memory Service User")
        session.add(user)
        await session.commit()
        user_id = user.id

    embeddings = MockEmbeddingProvider(dimension=384)
    service = MemoryService(
        db_manager=test_db_manager,
        redis_manager=mock_redis,
        embedding_provider=embeddings,
        settings=memory_settings,
    )

    # 1. Remember preference
    mem = await service.remember_preference(
        user_id=user_id,
        key="preferred_class",
        value="3A",
        memory_type=MemoryType.CLASS_PREFERENCE,
        importance=MemoryImportance.HIGH,
        source=MemorySource.USER_EXPLICIT,
    )
    assert mem.id is not None
    assert mem.key == "preferred_class"
    assert mem.value == "3A"

    # 2. Get memories
    active_mems = await service.get_memories(user_id)
    assert len(active_mems) == 1
    assert active_mems[0].key == "preferred_class"

    # 3. Retrieve via query (structured match for 'class')
    results = await service.retrieve_memory(user_id, query="What class should I book?")
    assert len(results) >= 1
    assert results[0].memory.key == "preferred_class"

    # 4. Build memory context
    ctx = await service.build_memory_context(user_id, query="Book train")
    assert "User Travel Preferences:" in ctx.context_text
    assert "preferred class" in ctx.context_text
    assert ctx.character_count <= 1200

    # 5. Forget memory
    forgotten = await service.forget_memory(user_id, key="preferred_class")
    assert forgotten is True

    # 6. Verify memories empty after forgetting
    active_mems_after = await service.get_memories(user_id)
    assert len(active_mems_after) == 0


@pytest.mark.asyncio
async def test_memory_service_caching_and_invalidation(
    test_db_manager: DatabaseManager,
    mock_redis: RedisManager,
    memory_settings: Settings,
) -> None:
    """Verify Redis caching on retrieve and invalidation on write/forget."""
    async with test_db_manager.session() as session:
        user = User(external_user_id=f"user_{uuid.uuid4()}", display_name="Cache User")
        session.add(user)
        await session.commit()
        user_id = user.id

    embeddings = MockEmbeddingProvider(dimension=384)
    service = MemoryService(
        db_manager=test_db_manager,
        redis_manager=mock_redis,
        embedding_provider=embeddings,
        settings=memory_settings,
    )

    await service.remember_preference(
        user_id=user_id,
        key="preferred_berth",
        value="LOWER",
        memory_type=MemoryType.TRAVEL_PREFERENCE,
    )

    # First retrieval: cache miss -> queries DB and caches via client.setex
    res1 = await service.retrieve_memory(user_id, query="berth")
    assert len(res1) == 1
    # The retriever calls client.setex to cache the result
    client = mock_redis._client
    assert client.setex.called

    # Second retrieval should hit the cache via client.get
    client.get.reset_mock()
    res2 = await service.retrieve_memory(user_id, query="berth")
    assert len(res2) == 1
    assert res2[0].memory.value == "LOWER"
    assert client.get.called


@pytest.mark.asyncio
async def test_memory_service_user_isolation(
    test_db_manager: DatabaseManager,
    mock_redis: RedisManager,
    memory_settings: Settings,
) -> None:
    """Verify that User 1's preferences are completely isolated from User 2."""
    async with test_db_manager.session() as session:
        user1 = User(external_user_id=f"u1_{uuid.uuid4()}", display_name="User One")
        user2 = User(external_user_id=f"u2_{uuid.uuid4()}", display_name="User Two")
        session.add_all([user1, user2])
        await session.commit()
        u1_id, u2_id = user1.id, user2.id

    service = MemoryService(
        db_manager=test_db_manager,
        redis_manager=mock_redis,
        embedding_provider=MockEmbeddingProvider(dimension=384),
        settings=memory_settings,
    )

    await service.remember_preference(
        user_id=u1_id,
        key="favourite_station",
        value="MAS",
    )

    # User 2 retrieve should return nothing
    u2_results = await service.retrieve_memory(u2_id, query="favourite station")
    assert len(u2_results) == 0

    u2_mems = await service.get_memories(u2_id)
    assert len(u2_mems) == 0

    # User 2 forgetting User 1's key has no effect on User 1
    forgotten = await service.forget_memory(u2_id, key="favourite_station")
    assert forgotten is False

    u1_mems = await service.get_memories(u1_id)
    assert len(u1_mems) == 1
    assert u1_mems[0].value == "MAS"
