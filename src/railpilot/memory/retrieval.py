"""Retrieval coordinator implementing structured-first lookup, semantic fallback, and Redis caching."""

import hashlib
import json
import logging
import uuid

from railpilot.config import Settings, get_settings
from railpilot.database.models.memory import Memory
from railpilot.memory.embeddings import EmbeddingProvider
from railpilot.memory.ranking import compute_relevance_score, rank_memories
from railpilot.memory.repository import MemoryRepository
from railpilot.memory.schemas import MemoryItemRead, MemorySearchResult
from railpilot.redis import RedisManager

logger = logging.getLogger(__name__)

# Heuristic query pattern mapping for instant deterministic structured lookup
KEYWORD_KEY_MAP: dict[str, list[str]] = {
    "source": ["preferred_source", "source", "from_station", "origin"],
    "origin": ["preferred_source", "source", "from_station", "origin"],
    "from": ["preferred_source", "source", "from_station", "origin"],
    "destination": ["preferred_destination", "destination", "to_station"],
    "reach": ["preferred_destination", "destination", "to_station"],
    "to": ["preferred_destination", "destination", "to_station"],
    "class": ["preferred_class", "travel_class", "class"],
    "tier": ["preferred_class", "travel_class", "class"],
    "quota": ["preferred_quota", "quota"],
    "tatkal": ["preferred_quota", "quota"],
    "passenger": ["preferred_passenger", "passengers"],
    "berth": ["preferred_berth", "berth_preference"],
    "seat": ["preferred_berth", "berth_preference"],
    "time": ["preferred_timing", "travel_time"],
    "timing": ["preferred_timing", "travel_time"],
    "train": ["preferred_train", "usual_train"],
}


class MemoryRetriever:
    """Coordinates deterministic structured lookups, vector searches, and Redis caching."""

    def __init__(
        self,
        repository: MemoryRepository,
        embedding_provider: EmbeddingProvider,
        redis_manager: RedisManager | None = None,
        settings: Settings | None = None,
    ) -> None:
        self.repository = repository
        self.embedding_provider = embedding_provider
        self.redis_manager = redis_manager
        self.settings = settings or get_settings()

    def _make_cache_key(self, user_id: uuid.UUID, query: str) -> str:
        q_hash = hashlib.sha256(query.lower().strip().encode()).hexdigest()[:16]
        return f"railpilot:memory:{user_id}:{q_hash}"

    async def _get_from_cache(
        self, user_id: uuid.UUID, query: str
    ) -> list[MemorySearchResult] | None:
        if not self.redis_manager:
            return None
        try:
            client = self.redis_manager.client
            key = self._make_cache_key(user_id, query)
            cached_raw = await client.get(key)
            if cached_raw:
                data = json.loads(cached_raw)
                logger.debug("Memory cache hit for user %s query '%s'", user_id, query)
                return [MemorySearchResult.model_validate(item) for item in data]
        except Exception as exc:  # noqa: BLE001
            logger.debug("Redis memory cache lookup failed: %s", exc)
        return None

    async def _save_to_cache(
        self, user_id: uuid.UUID, query: str, results: list[MemorySearchResult]
    ) -> None:
        if not self.redis_manager or not results:
            return
        try:
            client = self.redis_manager.client
            key = self._make_cache_key(user_id, query)
            ttl = self.settings.MEMORY_CACHE_TTL_SECONDS
            payload = json.dumps([r.model_dump(mode="json") for r in results])
            await client.setex(key, ttl, payload)
        except Exception as exc:  # noqa: BLE001
            logger.debug("Redis memory cache write failed: %s", exc)

    async def invalidate_user_cache(self, user_id: uuid.UUID) -> None:
        """Invalidate all cached memory queries for a user after a preference modification."""
        if not self.redis_manager:
            return
        try:
            client = self.redis_manager.client
            pattern = f"railpilot:memory:{user_id}:*"
            keys: list[str] = []
            async for k in client.scan_iter(match=pattern):
                keys.append(k)
            if keys:
                await client.delete(*keys)
                logger.debug("Invalidated %d memory cache entries for user %s", len(keys), user_id)
        except Exception as exc:  # noqa: BLE001
            logger.debug("Redis memory cache invalidation failed: %s", exc)

    def _to_item_read(self, memory: Memory) -> MemoryItemRead:
        return MemoryItemRead(
            id=memory.id,
            user_id=memory.user_id,
            memory_type=memory.memory_type,
            key=memory.key or "",
            value=memory.value or "",
            normalized_value=memory.normalized_value,
            importance=memory.importance,
            importance_level=memory.importance_level,
            source=memory.source,
            confidence=memory.confidence,
            is_active=memory.is_active,
            last_used_at=memory.last_used_at,
            created_at=memory.created_at,
            updated_at=memory.updated_at,
        )

    async def retrieve(
        self,
        user_id: uuid.UUID,
        query: str,
        limit: int = 5,
    ) -> list[MemorySearchResult]:
        """Retrieve relevant memories for a user query.

        Execution Order:
        1. Redis short-lived cache check.
        2. Deterministic structured keyword-to-key matching (zero embedding cost).
        3. Semantic vector search (pgvector) if query is semantic and provider active.
        4. Structured fallback to top active preferences.
        """
        clean_query = query.strip()
        if not clean_query:
            return []

        # 1. Check Redis Cache
        cached = await self._get_from_cache(user_id, clean_query)
        if cached is not None:
            return cached

        results: list[MemorySearchResult] = []
        found_memory_ids: set[uuid.UUID] = set()
        words = set(clean_query.lower().split())

        # 2. Structured Keyword Lookup (deterministic, zero token/embedding overhead)
        matched_keys: set[str] = set()
        for word in words:
            if word in KEYWORD_KEY_MAP:
                matched_keys.update(KEYWORD_KEY_MAP[word])

        for key in matched_keys:
            mem = await self.repository.get_by_key_and_user(key, user_id, active_only=True)
            if mem and mem.id not in found_memory_ids:
                found_memory_ids.add(mem.id)
                score = compute_relevance_score(
                    match_score=1.0,
                    importance_weight=mem.importance,
                    is_structured=True,
                )
                results.append(
                    MemorySearchResult(
                        memory=self._to_item_read(mem),
                        relevance_score=score,
                        match_type="structured",
                    )
                )

        # 3. Semantic Vector Search if provider is enabled and we still need items
        if len(results) < limit and self.embedding_provider.provider_name != "none":
            try:
                query_vector = await self.embedding_provider.embed(clean_query)
                if query_vector:
                    semantic_matches = await self.repository.semantic_search(
                        user_id=user_id,
                        query_vector=query_vector,
                        limit=limit - len(results),
                    )
                    for mem, similarity in semantic_matches:
                        if mem.id not in found_memory_ids:
                            found_memory_ids.add(mem.id)
                            score = compute_relevance_score(
                                match_score=similarity,
                                importance_weight=mem.importance,
                                is_structured=False,
                            )
                            results.append(
                                MemorySearchResult(
                                    memory=self._to_item_read(mem),
                                    relevance_score=score,
                                    match_type="semantic",
                                )
                            )
            except Exception as exc:  # noqa: BLE001
                logger.warning("Semantic vector search failed, continuing gracefully: %s", exc)

        # 4. Fallback: if no specific keyword matched, include user's top active preferences
        if not results:
            top_active = await self.repository.list_active_by_user(user_id, limit=limit)
            for mem in top_active:
                if mem.id not in found_memory_ids:
                    found_memory_ids.add(mem.id)
                    score = compute_relevance_score(
                        match_score=0.5,
                        importance_weight=mem.importance,
                        is_structured=True,
                    )
                    results.append(
                        MemorySearchResult(
                            memory=self._to_item_read(mem),
                            relevance_score=score,
                            match_type="structured",
                        )
                    )

        # Sort and limit
        ranked_results = rank_memories(results)[:limit]

        # Touch last_used_at timestamps asynchronously in background
        if ranked_results:
            try:
                await self.repository.touch_last_used([r.memory.id for r in ranked_results])
            except Exception as exc:  # noqa: BLE001
                logger.debug("Failed to touch last_used_at: %s", exc)

        # Save to Redis Cache
        await self._save_to_cache(user_id, clean_query, ranked_results)

        return ranked_results
