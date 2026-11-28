"""RailPilot Memory Engine & Token Efficiency Layer."""

from railpilot.memory.embeddings import (
    EmbeddingProvider,
    MockEmbeddingProvider,
    NoneEmbeddingProvider,
    build_canonical_memory_text,
    get_embedding_provider,
)
from railpilot.memory.enums import MemoryImportance, MemorySource, MemoryType
from railpilot.memory.models import Memory
from railpilot.memory.ranking import build_compact_context, compute_relevance_score, rank_memories
from railpilot.memory.repository import MemoryRepository
from railpilot.memory.retrieval import MemoryRetriever
from railpilot.memory.schemas import (
    MemoryContext,
    MemoryItemRead,
    MemoryPreferenceInput,
    MemorySearchResult,
)
from railpilot.memory.service import MemoryService

__all__ = [
    "EmbeddingProvider",
    "Memory",
    "MemoryContext",
    "MemoryImportance",
    "MemoryItemRead",
    "MemoryPreferenceInput",
    "MemoryRepository",
    "MemoryRetriever",
    "MemorySearchResult",
    "MemoryService",
    "MemorySource",
    "MemoryType",
    "MockEmbeddingProvider",
    "NoneEmbeddingProvider",
    "build_canonical_memory_text",
    "build_compact_context",
    "compute_relevance_score",
    "get_embedding_provider",
    "rank_memories",
]
