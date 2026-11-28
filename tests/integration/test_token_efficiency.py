"""Integration and token-efficiency constraint tests for Phase 04 Memory Layer."""

import uuid
from datetime import UTC, datetime

import pytest

from railpilot.config import Settings
from railpilot.database.models import User
from railpilot.database.session import DatabaseManager
from railpilot.memory.embeddings import MockEmbeddingProvider
from railpilot.memory.enums import MemoryImportance, MemorySource, MemoryType
from railpilot.memory.ranking import build_compact_context
from railpilot.memory.schemas import MemoryItemRead, MemorySearchResult
from railpilot.memory.service import MemoryService
from railpilot.redis import RedisManager


def _make_memory_item(
    key: str = "pref",
    value: str = "val",
    memory_type: str = "TRAVEL_PREFERENCE",
    importance: float = 0.6,
    importance_level: str = "MEDIUM",
    source: str = "USER_EXPLICIT",
) -> MemoryItemRead:
    """Helper to construct a fully-populated MemoryItemRead for tests."""
    now = datetime.now(UTC)
    return MemoryItemRead(
        id=uuid.uuid4(),
        user_id=uuid.uuid4(),
        memory_type=memory_type,
        key=key,
        value=value,
        normalized_value=value.upper(),
        importance=importance,
        importance_level=importance_level,
        source=source,
        confidence=1.0,
        is_active=True,
        last_used_at=now,
        created_at=now,
        updated_at=now,
    )


@pytest.fixture
def efficiency_settings() -> Settings:
    """Settings configured with strict token limits."""
    return Settings(
        APP_NAME="Token Efficiency Test",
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


@pytest.mark.asyncio
async def test_token_efficiency_context_length_and_formatting(
    test_db_manager: DatabaseManager,
    mock_redis_manager: RedisManager,
    efficiency_settings: Settings,
) -> None:
    """Verify that generated LLM context strictly abides by character and count budgets."""
    async with test_db_manager.session() as session:
        user = User(external_user_id=f"token_user_{uuid.uuid4()}", display_name="Token User")
        session.add(user)
        await session.commit()
        user_id = user.id

    service = MemoryService(
        db_manager=test_db_manager,
        redis_manager=mock_redis_manager,
        embedding_provider=MockEmbeddingProvider(dimension=384),
        settings=efficiency_settings,
    )

    # Add 12 preferences
    for i in range(12):
        await service.remember_preference(
            user_id=user_id,
            key=f"preference_key_{i}",
            value=f"preference_value_{i}_with_some_longer_description_to_take_up_tokens",
            memory_type=MemoryType.TRAVEL_PREFERENCE,
            importance=MemoryImportance.MEDIUM,
            source=MemorySource.USER_EXPLICIT,
        )

    # Build context with default max_chars=1200, max_items=5
    ctx = await service.build_memory_context(user_id=user_id, query="preferences")

    # 1. Total items in context should not exceed MEMORY_MAX_RESULTS (5)
    bullet_lines = [line for line in ctx.context_text.splitlines() if line.startswith("- ")]
    assert len(bullet_lines) <= 5

    # 2. Total character length should be well within 1200 characters
    assert len(ctx.context_text) <= 1200
    assert ctx.character_count == len(ctx.context_text)

    # 3. Context must NEVER leak internal database identifiers or embeddings
    assert "embedding" not in ctx.context_text.lower()
    assert str(user_id) not in ctx.context_text
    assert "created_at" not in ctx.context_text.lower()
    assert "confidence" not in ctx.context_text.lower()


def test_build_compact_context_strict_budget_truncation():
    """Verify that build_compact_context truncates gracefully when exceeding budget."""
    long_results = [
        MemorySearchResult(
            memory=_make_memory_item(
                key=f"pref_{i}",
                value="X" * 150,
                importance=1.0,
                importance_level="HIGH",
            ),
            relevance_score=1.0 - (i * 0.05),
            match_type="structured",
        )
        for i in range(10)
    ]

    # Force a very tight character budget of 250 characters
    compact_text = build_compact_context(long_results, max_chars=250, max_items=5)
    assert len(compact_text) <= 250
    assert compact_text.startswith("User Travel Preferences:")


def test_build_compact_context_deduplication():
    """Verify that multiple entries with identical keys are deduplicated in context."""
    results = [
        MemorySearchResult(
            memory=_make_memory_item(
                key="preferred_class",
                value="2A",
                importance=1.0,
                importance_level="HIGH",
            ),
            relevance_score=0.9,
            match_type="structured",
        ),
        MemorySearchResult(
            memory=_make_memory_item(
                key="preferred_class",
                value="3A",
                importance=0.3,
                importance_level="LOW",
            ),
            relevance_score=0.5,
            match_type="structured",
        ),
    ]

    context = build_compact_context(results, max_chars=500, max_items=5)
    lines = [line for line in context.splitlines() if line.startswith("- ")]
    # Only 1 entry for preferred class (the higher-scoring 2A)
    assert len(lines) == 1
    assert "2A" in lines[0]
    assert "3A" not in context
