"""Redis distributed locking for Tatkal scheduled jobs."""

import logging
import uuid
from typing import Self

from railpilot.redis import RedisManager

logger = logging.getLogger(__name__)

# Atomic lock release script: only deletes if the token matches
RELEASE_SCRIPT = """
if redis.call("get", KEYS[1]) == ARGV[1] then
    return redis.call("del", KEYS[1])
else
    return 0
end
"""


class TatkalDistributedLock:
    """Distributed lock using Redis to prevent duplicate worker execution for a Tatkal job."""

    def __init__(
        self,
        redis_manager: RedisManager | None,
        job_id: uuid.UUID,
        ttl_seconds: int = 120,
    ) -> None:
        self.redis_manager = redis_manager
        self.job_id = job_id
        self.ttl_seconds = ttl_seconds
        self.lock_key = f"railpilot:tatkal:lock:{job_id}"
        self.lock_token = str(uuid.uuid4())
        self._acquired = False

    @property
    def is_locked(self) -> bool:
        """Return True if this lock instance has successfully acquired the lock."""
        return self._acquired

    async def acquire(self) -> bool:
        """Attempt to acquire the distributed lock with NX and expiration."""
        if not self.redis_manager:
            logger.warning("No Redis manager configured. Lock acquisition rejected for safety.")
            return False

        try:
            client = self.redis_manager.client
            # Set key only if it doesn't exist (nx=True), with expiration in seconds (ex=ttl)
            res = await client.set(self.lock_key, self.lock_token, nx=True, ex=self.ttl_seconds)
            self._acquired = bool(res)
            if self._acquired:
                logger.debug("Acquired distributed lock for Tatkal job %s", self.job_id)
            else:
                logger.debug(
                    "Failed to acquire distributed lock for Tatkal job %s (already locked)",
                    self.job_id,
                )
            return self._acquired
        except Exception as exc:  # noqa: BLE001
            logger.warning(
                "Redis distributed lock acquisition failed for job %s: %s", self.job_id, exc
            )
            self._acquired = False
            return False

    async def release(self) -> bool:
        """Safely release the distributed lock if held by this instance."""
        if not self._acquired or not self.redis_manager:
            return False

        try:
            client = self.redis_manager.client
            # Try atomic eval first
            try:
                res = await client.eval(RELEASE_SCRIPT, 1, self.lock_key, self.lock_token)
                released = bool(res)
            except Exception:
                # Fallback check-and-delete
                current_val = await client.get(self.lock_key)
                if current_val == self.lock_token:
                    await client.delete(self.lock_key)
                    released = True
                else:
                    released = False

            if released:
                self._acquired = False
                logger.debug("Released distributed lock for Tatkal job %s", self.job_id)
            return released
        except Exception as exc:  # noqa: BLE001
            logger.error("Error releasing distributed lock for job %s: %s", self.job_id, exc)
            self._acquired = False
            return False

    async def __aenter__(self) -> Self:
        await self.acquire()
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: object,
    ) -> None:
        await self.release()
