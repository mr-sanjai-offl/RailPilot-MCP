"""Unit tests for Phase 04 Memory and Token Efficiency layer."""

import uuid
from datetime import UTC, datetime

import pytest

from railpilot.config import Settings
from railpilot.memory.embeddings import (
    MockEmbeddingProvider,
    NoneEmbeddingProvider,
    build_canonical_memory_text,
    get_embedding_provider,
)
from railpilot.memory.enums import (
    MemoryImportance,
    MemorySource,
    MemoryType,
)
from railpilot.memory.ranking import (
    build_compact_context,
    compute_relevance_score,
    rank_memories,
)
from railpilot.memory.schemas import MemoryItemRead, MemorySearchResult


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


def test_memory_enums_parsing():
    """Verify parsing and fallback of memory enums."""
    assert MemoryType.from_str("travel_preference") == MemoryType.TRAVEL_PREFERENCE
    assert MemoryType.from_str("CLASS") == MemoryType.CLASS_PREFERENCE
    assert MemoryType.from_str("station_preference") == MemoryType.STATION_PREFERENCE

    assert MemorySource.from_str("USER_EXPLICIT") == MemorySource.USER_EXPLICIT
    assert MemorySource.from_str("booking_pattern") == MemorySource.BOOKING_PATTERN
    assert MemorySource.from_str("invalid") == MemorySource.USER_EXPLICIT

    assert MemoryImportance.from_str("HIGH") == MemoryImportance.HIGH
    assert MemoryImportance.from_str("medium") == MemoryImportance.MEDIUM
    assert MemoryImportance.from_str("low") == MemoryImportance.LOW
    assert MemoryImportance.from_str("unknown") == MemoryImportance.MEDIUM


def test_memory_importance_weights():
    """Verify weights assigned to importance levels."""
    assert MemoryImportance.HIGH.to_weight() > MemoryImportance.MEDIUM.to_weight()
    assert MemoryImportance.MEDIUM.to_weight() > MemoryImportance.LOW.to_weight()
    assert MemoryImportance.HIGH.to_weight() == 1.0
    assert MemoryImportance.LOW.to_weight() == 0.3


def test_build_canonical_memory_text():
    """Verify canonical text construction for embedding."""
    text = build_canonical_memory_text(
        key="preferred_class",
        value="3A",
        memory_type="CLASS_PREFERENCE",
    )
    assert "Class Preference:" in text
    assert "preferred class is 3A" in text


@pytest.mark.asyncio
async def test_none_embedding_provider():
    """Verify NoneEmbeddingProvider produces None gracefully."""
    provider = NoneEmbeddingProvider(dimension=384)
    assert provider.dimension == 384
    assert provider.provider_name == "none"
    assert await provider.embed("test") is None


@pytest.mark.asyncio
async def test_mock_embedding_provider():
    """Verify MockEmbeddingProvider generates deterministic vectors."""
    provider = MockEmbeddingProvider(dimension=384)
    assert provider.dimension == 384
    assert provider.provider_name == "mock"

    v1 = await provider.embed("preferred_class: 3A")
    v2 = await provider.embed("preferred_class: 3A")
    v3 = await provider.embed("preferred_class: 1A")

    assert v1 is not None
    assert v2 is not None
    assert v3 is not None
    assert len(v1) == 384
    # Identical texts yield identical vectors
    assert v1 == v2
    # Different texts yield different vectors
    assert v1 != v3


def test_embedding_factory():
    """Verify get_embedding_provider returns appropriate provider."""
    s1 = Settings(EMBEDDING_PROVIDER="none", EMBEDDING_DIMENSION=384)
    assert isinstance(get_embedding_provider(s1), NoneEmbeddingProvider)

    s2 = Settings(EMBEDDING_PROVIDER="mock", EMBEDDING_DIMENSION=128)
    provider2 = get_embedding_provider(s2)
    assert isinstance(provider2, MockEmbeddingProvider)
    assert provider2.dimension == 128


def test_relevance_scoring():
    """Verify composite relevance scoring."""
    score_high = compute_relevance_score(
        match_score=0.9,
        importance_weight=1.0,
        is_structured=False,
    )
    score_low = compute_relevance_score(
        match_score=0.9,
        importance_weight=0.3,
        is_structured=False,
    )
    assert score_high > score_low

    score_structured = compute_relevance_score(
        match_score=0.0,
        importance_weight=1.0,
        is_structured=True,
    )
    # Structured exact matches get a base 1.0 boost
    assert score_structured >= score_high


def test_rank_memories():
    """Verify ranking memory results by relevance score descending."""
    m1 = _make_memory_item(key="k1", value="v1", importance=0.3, importance_level="LOW")
    m2 = _make_memory_item(key="k2", value="v2", importance=1.0, importance_level="HIGH")

    r1 = MemorySearchResult(memory=m1, relevance_score=0.45, match_type="structured")
    r2 = MemorySearchResult(memory=m2, relevance_score=0.95, match_type="structured")

    ranked = rank_memories([r1, r2])
    assert len(ranked) == 2
    assert ranked[0].memory.key == "k2"
    assert ranked[1].memory.key == "k1"


def test_build_compact_context_budget_enforcement():
    """Verify compact context respects token/character budget without leaking metadata."""
    results = [
        MemorySearchResult(
            memory=_make_memory_item(
                key=f"pref_{i}",
                value=f"value_long_string_for_testing_length_{i}" * 5,
            ),
            relevance_score=1.0 - (i * 0.02),
            match_type="structured",
        )
        for i in range(20)
    ]

    context = build_compact_context(results, max_chars=300, max_items=5)
    assert len(context) <= 300
    assert "User Travel Preferences:" in context
    # Internal IDs should never leak
    assert "uuid" not in context.lower()
    assert "id:" not in context.lower()
