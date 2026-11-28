"""Integration tests for FastMCP server and diagnostic tool."""

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from railpilot.server.server import create_mcp_server
from railpilot.services.status import StatusService


@pytest.mark.asyncio
async def test_mcp_server_initialization() -> None:
    """Test FastMCP server instance creation."""
    server = create_mcp_server()
    assert server is not None
    assert server.name == "RailPilot MCP"


@pytest.mark.asyncio
async def test_status_service() -> None:
    """Test StatusService diagnostics."""
    mock_db = AsyncMock()
    mock_db.initialize = MagicMock()
    mock_db.check_health = AsyncMock(return_value=True)

    mock_redis = AsyncMock()
    mock_redis.initialize = MagicMock()
    mock_redis.check_health = AsyncMock(return_value=(True, 1.0, None))

    with (
        patch("railpilot.services.status.get_db_manager", return_value=mock_db),
        patch("railpilot.services.status.get_redis_manager", return_value=mock_redis),
    ):
        service = StatusService()
        status_res = await service.get_system_status()
        assert status_res.service == "railpilot"
        assert status_res.status == "ready"
        assert status_res.version == "0.1.0"
