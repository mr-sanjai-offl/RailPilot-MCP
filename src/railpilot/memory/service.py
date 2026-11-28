"""Memory service orchestrating user preference lifecycles, embeddings, and context formatting."""

import logging
import uuid

from railpilot.config import Settings, get_settings
from railpilot.database.session import DatabaseManager, get_db_manager
from railpilot.exceptions import ValidationError
from railpilot.memory.embeddings import (
    EmbeddingProvider,
    build_canonical_memory_text,
    get_embedding_provider,
)
from railpilot.memory.enums import MemoryImportance, MemorySource, MemoryType
from railpilot.memory.ranking import build_compact_context
from railpilot.memory.repository import MemoryRepository
from railpilot.memory.retrieval import MemoryRetriever
from railpilot.memory.schemas import (
    MemoryContext,
    MemoryItemRead,
    MemorySearchResult,
)
from railpilot.redis import RedisManager, get_redis_manager

logger = logging.getLogger(__name__)


class MemoryService:
    """High-level service managing user memory lifecycle and token-efficient context."""

    def __init__(
        self,
        db_manager: DatabaseManager | None = None,
        redis_manager: RedisManager | None = None,
        embedding_provider: EmbeddingProvider | None = None,
        settings: Settings | None = None,
    ) -> None:
        self.db = db_manager or get_db_manager()
        self.redis = redis_manager or get_redis_manager()
        self.settings = settings or get_settings()
        self.embeddings = embedding_provider or get_embedding_provider(self.settings)

    async def remember_preference(
        self,
        user_id: uuid.UUID,
        key: str,
        value: str,
        memory_type: MemoryType | str = MemoryType.TRAVEL_PREFERENCE,
        importance: MemoryImportance | str = MemoryImportance.MEDIUM,
        source: MemorySource | str = MemorySource.USER_EXPLICIT,
        confidence: float = 1.0,
    ) -> MemoryItemRead:
        """Record or update a user preference with deterministic duplicate handling."""
        parsed_type = (
            memory_type
            if isinstance(memory_type, MemoryType)
            else MemoryType.from_str(str(memory_type))
        )
        parsed_importance = (
            importance
            if isinstance(importance, MemoryImportance)
            else MemoryImportance.from_str(str(importance))
        )
        parsed_source = (
            source if isinstance(source, MemorySource) else MemorySource.from_str(str(source))
        )

        clean_key = key.strip().lower()
        clean_val = value.strip()
        if not clean_key:
            raise ValidationError("Memory key cannot be empty.")
        if not clean_val:
            raise ValidationError("Memory value cannot be empty.")

        # Compute embedding if vector provider active
        canonical_content = build_canonical_memory_text(clean_key, clean_val, parsed_type.value)
        embedding_vector = None
        if self.embeddings.provider_name != "none":
            try:
                embedding_vector = await self.embeddings.embed(canonical_content)
            except Exception as exc:  # noqa: BLE001
                logger.warning(
                    "Embedding generation failed, saving structured memory only: %s", exc
                )

        async with self.db.session() as session:
            repo = MemoryRepository(session)
            mem = await repo.save_or_update_preference(
                user_id=user_id,
                key=clean_key,
                value=clean_val,
                memory_type=parsed_type,
                importance=parsed_importance,
                source=parsed_source,
                confidence=confidence,
                content=canonical_content,
                embedding=embedding_vector,
            )
            await session.commit()
            await session.refresh(mem)

            retriever = MemoryRetriever(
                repository=repo,
                embedding_provider=self.embeddings,
                redis_manager=self.redis,
                settings=self.settings,
            )
            await retriever.invalidate_user_cache(user_id)

            logger.info("Saved memory preference '%s' for user %s", clean_key, user_id)
            return MemoryItemRead(
                id=mem.id,
                user_id=mem.user_id,
                memory_type=mem.memory_type,
                key=mem.key or "",
                value=mem.value or "",
                normalized_value=mem.normalized_value,
                importance=mem.importance,
                importance_level=mem.importance_level,
                source=mem.source,
                confidence=mem.confidence,
                is_active=mem.is_active,
                last_used_at=mem.last_used_at,
                created_at=mem.created_at,
                updated_at=mem.updated_at,
            )

    async def get_memories(
        self,
        user_id: uuid.UUID,
        memory_type: str | None = None,
        limit: int | None = None,
    ) -> list[MemoryItemRead]:
        """List active memories for the authenticated user."""
        async with self.db.session() as session:
            repo = MemoryRepository(session)
            mems = await repo.list_active_by_user(user_id, memory_type=memory_type, limit=limit)
            return [
                MemoryItemRead(
                    id=m.id,
                    user_id=m.user_id,
                    memory_type=m.memory_type,
                    key=m.key or "",
                    value=m.value or "",
                    normalized_value=m.normalized_value,
                    importance=m.importance,
                    importance_level=m.importance_level,
                    source=m.source,
                    confidence=m.confidence,
                    is_active=m.is_active,
                    last_used_at=m.last_used_at,
                    created_at=m.created_at,
                    updated_at=m.updated_at,
                )
                for m in mems
            ]

    async def retrieve_memory(
        self,
        user_id: uuid.UUID,
        query: str,
        limit: int | None = None,
    ) -> list[MemorySearchResult]:
        """Retrieve relevant user memories using structured-first with semantic fallback."""
        max_limit = limit or self.settings.MEMORY_MAX_RESULTS
        async with self.db.session() as session:
            repo = MemoryRepository(session)
            retriever = MemoryRetriever(
                repository=repo,
                embedding_provider=self.embeddings,
                redis_manager=self.redis,
                settings=self.settings,
            )
            results = await retriever.retrieve(user_id=user_id, query=query, limit=max_limit)
            await session.commit()
            return results

    async def forget_memory(
        self,
        user_id: uuid.UUID,
        memory_id: uuid.UUID | None = None,
        key: str | None = None,
    ) -> bool:
        """Deactivate a user memory by ID or by logical key with user isolation."""
        if not memory_id and not key:
            raise ValidationError("Either memory_id or key must be provided to forget_memory.")

        async with self.db.session() as session:
            repo = MemoryRepository(session)
            retriever = MemoryRetriever(
                repository=repo,
                embedding_provider=self.embeddings,
                redis_manager=self.redis,
                settings=self.settings,
            )

            deactivated = False
            if memory_id:
                deactivated = await repo.deactivate(memory_id, user_id)
            elif key:
                count = await repo.deactivate_by_key(key, user_id)
                deactivated = count > 0

            await session.commit()
            await retriever.invalidate_user_cache(user_id)
            logger.info("Deactivated memory (id=%s, key=%s) for user %s", memory_id, key, user_id)
            return deactivated

    async def build_memory_context(
        self,
        user_id: uuid.UUID,
        query: str | None = None,
        max_chars: int | None = None,
        max_items: int | None = None,
    ) -> MemoryContext:
        """Generate a token-efficient, compact prompt context string for the LLM."""
        char_budget = max_chars or self.settings.MEMORY_MAX_CONTEXT_CHARS
        items_budget = max_items or self.settings.MEMORY_MAX_RESULTS

        if query:
            results = await self.retrieve_memory(user_id, query, limit=items_budget)
        else:
            # If no query specified, get top active preferences
            active_mems = await self.get_memories(user_id, limit=items_budget)
            results = [
                MemorySearchResult(
                    memory=m,
                    relevance_score=m.importance,
                    match_type="structured",
                )
                for m in active_mems
            ]

        context_text = build_compact_context(results, max_chars=char_budget, max_items=items_budget)
        return MemoryContext(
            context_text=context_text,
            memories_count=len(results),
            character_count=len(context_text),
        )
