"""Lightweight Redis-backed fixed-window rate limiter for RailPilot."""

import logging
import time

from railpilot.config import Settings, get_settings
from railpilot.exceptions import RateLimitExceededError
from railpilot.redis import RedisManager, get_redis_manager

logger = logging.getLogger(__name__)


class RateLimiter:
    """Fixed-window Redis rate limiter supporting IP, user, and tool scopes."""

    def __init__(
        self,
        redis_manager: RedisManager | None = None,
        settings: Settings | None = None,
    ) -> None:
        self.redis_manager = redis_manager or get_redis_manager()
        self.settings = settings or get_settings()

    async def check_rate_limit(
        self,
        identifier: str,
        limit: int | None = None,
        window_seconds: int | None = None,
        scope: str = "request",
    ) -> tuple[bool, int, int]:
        """Check whether the given identifier has exceeded request quota.

        Returns:
            Tuple of (is_allowed, current_count, retry_after_seconds)
        """
        if not self.settings.RATE_LIMIT_ENABLED:
            return True, 0, 0

        max_requests = limit or self.settings.RATE_LIMIT_REQUESTS
        window = window_seconds or self.settings.RATE_LIMIT_WINDOW_SECONDS

        current_window = int(time.time() // window)
        key = f"railpilot:ratelimit:{scope}:{identifier}:{current_window}"
        reset_seconds = int(((current_window + 1) * window) - time.time())

        try:
            client = await self.redis_manager.get_client()
            current_count = await client.incr(key)
            if current_count == 1:
                await client.expire(key, window + 5)

            if current_count > max_requests:
                logger.warning(
                    "Rate limit exceeded for scope='%s', id='%s' (%d/%d, reset in %ds)",
                    scope,
                    identifier,
                    current_count,
                    max_requests,
                    reset_seconds,
                )
                return False, current_count, max(1, reset_seconds)

            return True, current_count, max(1, reset_seconds)
        except Exception as exc:  # noqa: BLE001
            # In case of Redis outage or transient error, fail open to avoid service denial
            logger.warning("Rate limiter Redis check failed (failing open): %s", exc)
            return True, 0, 0

    async def enforce(
        self,
        identifier: str,
        limit: int | None = None,
        window_seconds: int | None = None,
        scope: str = "request",
    ) -> None:
        """Enforce rate limit; raises RateLimitExceededError if violated."""
        allowed, count, retry_after = await self.check_rate_limit(
            identifier=identifier,
            limit=limit,
            window_seconds=window_seconds,
            scope=scope,
        )
        if not allowed:
            raise RateLimitExceededError(
                message=f"Rate limit exceeded for {scope}. Try again in {retry_after} seconds.",
                details={
                    "scope": scope,
                    "count": count,
                    "retry_after_seconds": retry_after,
                },
            )


_default_rate_limiter: RateLimiter | None = None


def get_rate_limiter(
    redis_manager: RedisManager | None = None,
    settings: Settings | None = None,
) -> RateLimiter:
    """Return singleton rate limiter instance."""
    global _default_rate_limiter  # noqa: PLW0603
    if _default_rate_limiter is None:
        _default_rate_limiter = RateLimiter(redis_manager=redis_manager, settings=settings)
    return _default_rate_limiter
