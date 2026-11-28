"""Integration tests for Redis abstraction and ping connectivity."""

from unittest.mock import AsyncMock

import pytest

from railpilot.config import Settings
from railpilot.redis import RedisManager


@pytest.mark.asyncio
async def test_redis_manager_lifecycle() -> None:
    """Test Redis manager initialization, mock ping, and close."""
    settings = Settings(REDIS_URL="redis://localhost:6379/15")
    manager = RedisManager(settings)

    mock_client = AsyncMock()
    mock_client.ping = AsyncMock(return_value=True)
    mock_client.aclose = AsyncMock()
    mock_client.get = AsyncMock(return_value="cached_val")
    mock_client.set = AsyncMock(return_value=True)
    mock_client.delete = AsyncMock(return_value=1)

    manager._client = mock_client

    healthy, latency, err = await manager.check_health()
    assert healthy is True
    assert err is None

    # Test basic get/set
    val = await manager.get("test_key")
    assert val == "cached_val"

    await manager.close()
    mock_client.aclose.assert_called_once()
