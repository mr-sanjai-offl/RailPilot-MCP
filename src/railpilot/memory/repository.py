"""Database repository for memory persistence, user isolation, and vector search."""

import uuid
from collections.abc import Sequence
from datetime import UTC, datetime

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from railpilot.database.models.memory import Memory
from railpilot.exceptions import UnauthorizedResourceError
from railpilot.memory.enums import MemoryImportance, MemorySource, MemoryType
from railpilot.memory.types import PGVECTOR_AVAILABLE


class MemoryRepository:
    """Encapsulates database operations for user memories with strict ownership enforcement."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def save_or_update_preference(
        self,
        user_id: uuid.UUID,
        key: str,
        value: str,
        memory_type: MemoryType = MemoryType.TRAVEL_PREFERENCE,
        importance: MemoryImportance = MemoryImportance.MEDIUM,
        source: MemorySource = MemorySource.USER_EXPLICIT,
        confidence: float = 1.0,
        content: str | None = None,
        embedding: list[float] | None = None,
    ) -> Memory:
        """Create or update a user preference with deterministic duplicate resolution.

        If an active memory exists with the same key:
        - If value is identical: updates importance, confidence, and timestamp.
        - If value has changed: deactivates old memory and creates new record.
        """
        clean_key = key.strip().lower()
        clean_val = value.strip()
        norm_val = clean_val.upper()
        canonical_content = content or f"{memory_type.value}: {clean_key} is {clean_val}"
        now = datetime.now(UTC)

        # 1. Check for existing active memory for this key
        stmt = select(Memory).where(
            Memory.user_id == user_id,
            Memory.key == clean_key,
            Memory.is_active.is_(True),
        )
        result = await self.session.execute(stmt)
        existing = result.scalars().first()

        if existing:
            if existing.value == clean_val:
                # Same value: refresh metadata and timestamps without churning
                existing.importance = importance.to_weight()
                existing.importance_level = importance.value
                existing.source = source.value
                existing.confidence = confidence
                existing.content = canonical_content
                existing.last_used_at = now
                if embedding is not None:
                    existing.embedding = embedding
                await self.session.flush()
                return existing

            # Value changed: deactivate obsolete memory deterministically
            existing.is_active = False
            existing.updated_at = now
            await self.session.flush()

        # 2. Create new active memory entry
        new_memory = Memory(
            user_id=user_id,
            memory_type=memory_type.value,
            key=clean_key,
            value=clean_val,
            normalized_value=norm_val,
            content=canonical_content,
            importance=importance.to_weight(),
            importance_level=importance.value,
            source=source.value,
            confidence=confidence,
            is_active=True,
            embedding=embedding,
            last_used_at=now,
        )
        self.session.add(new_memory)
        await self.session.flush()
        return new_memory

    async def get_by_id_and_user(
        self,
        memory_id: uuid.UUID,
        user_id: uuid.UUID,
    ) -> Memory | None:
        """Retrieve memory verifying explicit user ownership."""
        stmt = select(Memory).where(Memory.id == memory_id)
        result = await self.session.execute(stmt)
        mem = result.scalars().first()
        if mem and mem.user_id != user_id:
            raise UnauthorizedResourceError(f"Memory {memory_id} does not belong to user {user_id}")
        return mem

    async def get_by_key_and_user(
        self,
        key: str,
        user_id: uuid.UUID,
        active_only: bool = True,
    ) -> Memory | None:
        """Structured lookup of a specific preference by key."""
        clean_key = key.strip().lower()
        conditions = [Memory.user_id == user_id, Memory.key == clean_key]
        if active_only:
            conditions.append(Memory.is_active.is_(True))

        stmt = select(Memory).where(*conditions).order_by(Memory.created_at.desc())
        result = await self.session.execute(stmt)
        return result.scalars().first()

    async def list_active_by_user(
        self,
        user_id: uuid.UUID,
        memory_type: str | None = None,
        limit: int | None = None,
    ) -> Sequence[Memory]:
        """List active memories belonging to the user."""
        conditions = [Memory.user_id == user_id, Memory.is_active.is_(True)]
        if memory_type:
            conditions.append(Memory.memory_type == memory_type)

        stmt = (
            select(Memory)
            .where(*conditions)
            .order_by(
                Memory.importance.desc(),
                Memory.last_used_at.desc().nullslast(),
                Memory.created_at.desc(),
            )
        )
        if limit:
            stmt = stmt.limit(limit)

        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def deactivate(
        self,
        memory_id: uuid.UUID,
        user_id: uuid.UUID,
    ) -> bool:
        """Soft-deactivate a memory record with user ownership check."""
        mem = await self.get_by_id_and_user(memory_id, user_id)
        if not mem:
            return False
        mem.is_active = False
        mem.updated_at = datetime.now(UTC)
        await self.session.flush()
        return True

    async def deactivate_by_key(
        self,
        key: str,
        user_id: uuid.UUID,
    ) -> int:
        """Soft-deactivate all active preferences matching a key."""
        clean_key = key.strip().lower()
        stmt = (
            update(Memory)
            .where(
                Memory.user_id == user_id,
                Memory.key == clean_key,
                Memory.is_active.is_(True),
            )
            .values(is_active=False, updated_at=datetime.now(UTC))
        )
        result = await self.session.execute(stmt)
        await self.session.flush()
        return int(result.rowcount)  # type: ignore[attr-defined]

    async def delete(
        self,
        memory_id: uuid.UUID,
        user_id: uuid.UUID,
    ) -> bool:
        """Hard-delete memory with ownership check."""
        mem = await self.get_by_id_and_user(memory_id, user_id)
        if not mem:
            return False
        await self.session.delete(mem)
        await self.session.flush()
        return True

    async def touch_last_used(self, memory_ids: list[uuid.UUID]) -> None:
        """Update last_used_at timestamps for retrieved memories."""
        if not memory_ids:
            return
        stmt = (
            update(Memory).where(Memory.id.in_(memory_ids)).values(last_used_at=datetime.now(UTC))
        )
        await self.session.execute(stmt)
        await self.session.flush()

    async def semantic_search(
        self,
        user_id: uuid.UUID,
        query_vector: list[float],
        limit: int = 5,
    ) -> Sequence[tuple[Memory, float]]:
        """Perform vector cosine similarity search on user's active memories."""
        if not PGVECTOR_AVAILABLE or not query_vector:
            return []

        bind = self.session.bind
        if bind and bind.dialect.name != "postgresql":
            return []

        # Cosine distance operator (<=> or cosine_distance) in pgvector
        try:
            stmt = (
                select(
                    Memory,
                    Memory.embedding.cosine_distance(query_vector).label("distance"),
                )
                .where(
                    Memory.user_id == user_id,
                    Memory.is_active.is_(True),
                    Memory.embedding.isnot(None),
                )
                .order_by("distance")
                .limit(limit)
            )
            result = await self.session.execute(stmt)
            rows = result.all()
            # Convert cosine distance (0=identical, 2=opposite) to similarity (1.0 - distance)
            return [(row[0], max(0.0, 1.0 - float(row[1]))) for row in rows]
        except Exception:
            # Graceful degradation if vector search is unsupported or fails
            return []
