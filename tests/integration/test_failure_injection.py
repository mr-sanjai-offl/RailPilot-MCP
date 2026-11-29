"""Integration failure injection tests verifying system resilience."""

from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

import pytest

from railpilot.database.session import DatabaseManager
from railpilot.exceptions import (
    AuthorizationError,
    ExternalServiceError,
)
from railpilot.redis import RedisManager
from railpilot.security.rate_limiter import RateLimiter


@pytest.mark.asyncio
async def test_redis_failure_resilience_in_rate_limiter() -> None:
    """When Redis is unreachable, RateLimiter fails open without denying service."""
    mock_redis = MagicMock(spec=RedisManager)
    mock_redis.get_client = AsyncMock(side_effect=ExternalServiceError("Redis connection refused"))

    limiter = RateLimiter(redis_manager=mock_redis)
    allowed, count, reset = await limiter.check_rate_limit("test-client")
    assert allowed is True
    assert count == 0


@pytest.mark.asyncio
async def test_redis_failure_in_health_check() -> None:
    """When Redis fails ping, RedisManager.check_health returns False and error message."""
    mock_client = AsyncMock()
    mock_client.ping = AsyncMock(side_effect=ConnectionError("Cannot reach Redis"))

    manager = RedisManager()
    manager._client = mock_client

    is_healthy, latency, err = await manager.check_health()
    assert is_healthy is False
    assert err is not None
    assert "Cannot reach Redis" in err


@pytest.mark.asyncio
async def test_database_uninitialized_check_health() -> None:
    """When database manager is uninitialized, check_health returns False cleanly."""
    manager = DatabaseManager()
    is_healthy = await manager.check_health()
    assert is_healthy is False


def test_cross_user_isolation_failure() -> None:
    """Attempting to access another user's booking raises AuthorizationError."""
    from railpilot.auth.authorization import require_booking_owner

    user_1 = uuid4()
    user_2 = uuid4()
    booking = MagicMock(user_id=user_1, id=uuid4())

    with pytest.raises(AuthorizationError):
        require_booking_owner(user_2, booking)
