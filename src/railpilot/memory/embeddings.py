"""Embedding provider abstractions and canonical text generation."""

import hashlib
import logging
import math
from typing import Protocol, runtime_checkable

from railpilot.config import Settings, get_settings

logger = logging.getLogger(__name__)


def build_canonical_memory_text(key: str, value: str, memory_type: str) -> str:
    """Generate compact canonical text representation for embedding generation.

    Never embeds conversational history or sensitive PII.
    """
    clean_key = key.replace("_", " ").strip()
    clean_val = value.strip()
    clean_type = memory_type.replace("_", " ").title()
    return f"{clean_type}: {clean_key} is {clean_val}"


@runtime_checkable
class EmbeddingProvider(Protocol):
    """Protocol for vector embedding providers."""

    @property
    def dimension(self) -> int:
        """Embedding vector dimension size."""
        ...

    @property
    def provider_name(self) -> str:
        """Name identifier of this provider."""
        ...

    async def embed(self, text: str) -> list[float] | None:
        """Compute an embedding vector for the provided text, or None if disabled."""
        ...


class NoneEmbeddingProvider:
    """No-op provider when vector embeddings are disabled (structured memory only)."""

    def __init__(self, dimension: int = 384) -> None:
        self._dim = dimension

    @property
    def dimension(self) -> int:
        return self._dim

    @property
    def provider_name(self) -> str:
        return "none"

    async def embed(self, _text: str) -> list[float] | None:
        """Gracefully return None without error."""
        return None


class MockEmbeddingProvider:
    """Deterministic local embedding provider for automated testing and offline development.

    Produces normalized float vectors based on character n-grams and hashing.
    """

    def __init__(self, dimension: int = 384) -> None:
        self._dim = dimension

    @property
    def dimension(self) -> int:
        return self._dim

    @property
    def provider_name(self) -> str:
        return "mock"

    async def embed(self, text: str) -> list[float] | None:
        """Generate a deterministic unit-length float vector from text hash."""
        if not text:
            return None

        # Seed pseudo-random vector from MD5 and SHA256 of text
        vec: list[float] = []
        clean = text.lower().strip()
        h1 = int(hashlib.md5(clean.encode()).hexdigest(), 16)
        h2 = int(hashlib.sha256(clean.encode()).hexdigest(), 16)

        for i in range(self._dim):
            val = math.sin((h1 + i * 31) % 10000) + math.cos((h2 + i * 17) % 10000)
            vec.append(val)

        # Normalize to unit length (L2 norm)
        norm = math.sqrt(sum(x * x for x in vec))
        if norm > 0:
            vec = [x / norm for x in vec]
        return vec


def get_embedding_provider(settings: Settings | None = None) -> EmbeddingProvider:
    """Instantiate configured embedding provider based on application settings."""
    app_settings = settings or get_settings()
    provider_type = app_settings.EMBEDDING_PROVIDER.lower()
    dim = app_settings.EMBEDDING_DIMENSION

    if provider_type == "mock":
        logger.info("Using MockEmbeddingProvider with dimension %d", dim)
        return MockEmbeddingProvider(dimension=dim)

    # Future integrations (e.g. openai, sentence-transformers) plug in here
    logger.debug(
        "Embeddings disabled (provider: %s). Running structured memory only.", provider_type
    )
    return NoneEmbeddingProvider(dimension=dim)
