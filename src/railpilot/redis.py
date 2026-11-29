"""Lightweight asynchronous Redis client manager."""

import logging
import time
from typing import Any

import redis.asyncio as aioredis
from redis.asyncio.client import Redis

from railpilot.config import Settings, get_settings
from railpilot.exceptions import ExternalServiceError

logger = logging.getLogger(__name__)


class RedisManager:
    """Manages Redis connection pool, ping checks, and basic key-value operations."""

    def __init__(self, settings: Settings | None = None) -> None:
        self._settings = settings or get_settings()
        self._client: Redis | None = None

    @property
    def client(self) -> Redis:
        """Return the active async Redis client, raising an error if uninitialized."""
        if self._client is None:
            raise ExternalServiceError("RedisManager is not initialized. Call initialize() first.")
        return self._client

    async def get_client(self) -> Redis:
        """Return active Redis client, auto-initializing if needed."""
        if self._client is None:
            self.initialize()
        return self.client

    def initialize(self) -> None:
        """Initialize the async Redis connection."""
        if self._client is not None:
            return

        self._client = aioredis.from_url(
            self._settings.REDIS_URL,
            socket_timeout=self._settings.REDIS_SOCKET_TIMEOUT,
            socket_connect_timeout=self._settings.REDIS_CONNECT_TIMEOUT,
            decode_responses=True,
        )
        safe_url = (
            self._settings.REDIS_URL.split("@")[-1]
            if "@" in self._settings.REDIS_URL
            else self._settings.REDIS_URL
        )
        logger.info("RedisManager initialized connection to %s", safe_url)

    async def close(self) -> None:
        """Close Redis connection cleanly."""
        if self._client is not None:
            await self._client.aclose()
            self._client = None
            logger.info("RedisManager connection closed cleanly.")

    async def check_health(self) -> tuple[bool, float, str | None]:
        """Ping Redis to test connectivity. Returns (is_healthy, latency_ms, error_message)."""
        if self._client is None:
            return False, 0.0, "RedisManager uninitialized"
        start = time.perf_counter()
        try:
            res = await self._client.ping()
            latency = (time.perf_counter() - start) * 1000
            if res:
                return True, round(latency, 2), None
            return False, round(latency, 2), "Ping returned falsy response"
        except Exception as exc:  # noqa: BLE001
            latency = (time.perf_counter() - start) * 1000
            logger.error("Redis ping check failed: %s", exc)
            return False, round(latency, 2), str(exc)

    # Lightweight helpers for caching / state
    async def get(self, key: str) -> str | None:
        """Fetch a value from Redis."""
        try:
            val = await self.client.get(key)
            if isinstance(val, bytes):
                return val.decode("utf-8")
            return val
        except Exception as exc:  # noqa: BLE001
            logger.warning("Redis GET failed for key '%s': %s", key, exc)
            return None

    async def set(self, key: str, value: Any, ex: int | None = None) -> bool:
        """Store a key-value pair with optional TTL in seconds."""
        try:
            res = await self.client.set(key, str(value), ex=ex)
            return bool(res)
        except Exception as exc:  # noqa: BLE001
            logger.warning("Redis SET failed for key '%s': %s", key, exc)
            return False

    async def delete(self, *keys: str) -> int:
        """Delete one or more keys from Redis."""
        try:
            res = await self.client.delete(*keys)
            return int(res)
        except Exception as exc:  # noqa: BLE001
            logger.warning("Redis DELETE failed for keys: %s", exc)
            return 0


# Module-level singleton
_redis_manager: RedisManager | None = None


def get_redis_manager() -> RedisManager:
    """Return or initialize the singleton RedisManager."""
    global _redis_manager  # noqa: PLW0603
    if _redis_manager is None:
        _redis_manager = RedisManager()
    return _redis_manager
