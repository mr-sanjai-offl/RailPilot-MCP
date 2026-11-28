"""Integration tests for /health and /ready FastAPI endpoints."""

from unittest.mock import AsyncMock, patch

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_health_endpoint(test_client: AsyncClient) -> None:
    """Test that GET /health returns HTTP 200 with service info."""
    response = await test_client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert data["service"] == "railpilot"
    assert "version" in data


@pytest.mark.asyncio
async def test_ready_endpoint_healthy(test_client: AsyncClient) -> None:
    """Test that GET /ready returns 200 when all dependencies are healthy."""
    response = await test_client.get("/ready")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ready"
    assert data["service"] == "railpilot"
    assert "database" in data["dependencies"]
    assert data["dependencies"]["database"]["status"] == "healthy"
    assert "redis" in data["dependencies"]
    assert data["dependencies"]["redis"]["status"] == "healthy"


@pytest.mark.asyncio
async def test_ready_endpoint_unhealthy_database(test_client: AsyncClient) -> None:
    """Test that GET /ready returns 503 when the database check fails."""
    mock_db = AsyncMock()
    mock_db.check_health = AsyncMock(return_value=False)

    with patch("railpilot.health.get_db_manager", return_value=mock_db):
        response = await test_client.get("/ready")
        assert response.status_code == 503
        data = response.json()
        assert data["status"] == "not_ready"
        assert data["dependencies"]["database"]["status"] == "unhealthy"


@pytest.mark.asyncio
async def test_serve_mcp_app_endpoint(test_client: AsyncClient) -> None:
    """Test that GET /app and /ui return HTTP 200 with HTML content."""
    res_app = await test_client.get("/app")
    assert res_app.status_code == 200
    assert "text/html" in res_app.headers["content-type"]
    assert "RailPilot MCP App" in res_app.text

    res_ui = await test_client.get("/ui")
    assert res_ui.status_code == 200
    assert "text/html" in res_ui.headers["content-type"]
    assert "RailPilot MCP App" in res_ui.text
