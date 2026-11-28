"""Integration tests for Redis distributed locking for Tatkal scheduler."""

import uuid
from unittest.mock import AsyncMock

import pytest

from railpilot.redis import RedisManager
from railpilot.scheduler.locks import TatkalDistributedLock


@pytest.mark.asyncio
async def test_tatkal_distributed_lock_acquire_and_release() -> None:
    """Verify lock acquisition and clean release with RedisManager mock."""
    redis_mock = AsyncMock(spec=RedisManager)
    redis_mock.client = AsyncMock()
    # Mock redis set: returns True on successful acquisition
    redis_mock.client.set = AsyncMock(return_value=True)
    # Mock redis eval (Lua release script): returns 1 on successful release
    redis_mock.client.eval = AsyncMock(return_value=1)

    job_id = uuid.uuid4()
    lock = TatkalDistributedLock(redis_manager=redis_mock, job_id=job_id, ttl_seconds=60)

    # 1. Acquire lock
    acquired = await lock.acquire()
    assert acquired is True
    assert lock.is_locked is True
    redis_mock.client.set.assert_called_once()
    assert f"railpilot:tatkal:lock:{job_id}" in redis_mock.client.set.call_args[0]

    # 2. Release lock
    released = await lock.release()
    assert released is True
    assert lock.is_locked is False
    redis_mock.client.eval.assert_called_once()


@pytest.mark.asyncio
async def test_tatkal_distributed_lock_contention() -> None:
    """Verify contention: second worker cannot acquire an active lock."""
    redis_mock = AsyncMock(spec=RedisManager)
    redis_mock.client = AsyncMock()
    # First call succeeds, second call fails (set returns None/False)
    redis_mock.client.set = AsyncMock(side_effect=[True, None])

    job_id = uuid.uuid4()
    lock1 = TatkalDistributedLock(redis_manager=redis_mock, job_id=job_id)
    lock2 = TatkalDistributedLock(redis_manager=redis_mock, job_id=job_id)

    # Worker 1 acquires
    assert await lock1.acquire() is True
    # Worker 2 attempts same job and fails
    assert await lock2.acquire() is False


@pytest.mark.asyncio
async def test_tatkal_distributed_lock_context_manager() -> None:
    """Verify async context manager acquires and releases automatically."""
    redis_mock = AsyncMock(spec=RedisManager)
    redis_mock.client = AsyncMock()
    redis_mock.client.set = AsyncMock(return_value=True)
    redis_mock.client.eval = AsyncMock(return_value=1)

    job_id = uuid.uuid4()
    async with TatkalDistributedLock(redis_manager=redis_mock, job_id=job_id) as lock:
        assert lock.is_locked is True

    assert lock.is_locked is False
    redis_mock.client.eval.assert_called_once()


@pytest.mark.asyncio
async def test_tatkal_distributed_lock_redis_none_safe_fallback() -> None:
    """Verify safe degradation when Redis is None / unavailable."""
    job_id = uuid.uuid4()
    lock = TatkalDistributedLock(redis_manager=None, job_id=job_id)

    # Safe fallback safely rejects lock acquisition and release when Redis is unavailable
    assert await lock.acquire() is False
    assert await lock.release() is False
