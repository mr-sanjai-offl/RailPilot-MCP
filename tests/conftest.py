"""Pytest configuration and test fixtures."""

from collections.abc import AsyncGenerator
from unittest.mock import AsyncMock, patch

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from railpilot.config import Settings
from railpilot.database.base import Base
from railpilot.database.session import DatabaseManager
from railpilot.main import create_app
from railpilot.redis import RedisManager


@pytest.fixture(scope="session")
def test_settings() -> Settings:
    """Return isolated test settings."""
    return Settings(
        APP_NAME="RailPilot MCP Test",
        APP_ENV="testing",
        APP_VERSION="0.1.0-test",
        LOG_LEVEL="DEBUG",
        DATABASE_URL="sqlite+aiosqlite:///:memory:",
        REDIS_URL="redis://localhost:6379/15",
        SECRET_KEY="test-secret-key-32-chars-long-minimum!",
    )


@pytest.fixture
async def test_db_manager(test_settings: Settings) -> AsyncGenerator[DatabaseManager, None]:
    """Provide a DatabaseManager backed by an in-memory SQLite database."""
    manager = DatabaseManager(test_settings)
    manager.initialize()

    # Create all schema tables in memory
    async with manager.engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    yield manager

    async with manager.engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)

    await manager.close()


@pytest.fixture
async def db_session(test_db_manager: DatabaseManager) -> AsyncGenerator[AsyncSession, None]:
    """Provide an isolated database session per test with automatic rollback."""
    async with test_db_manager.session() as session:
        yield session


@pytest.fixture
def mock_redis_manager() -> RedisManager:
    """Return a mock Redis manager simulating healthy responses."""
    manager = RedisManager()
    manager._client = AsyncMock()

    async def empty_scan_iter(_match: str = "*"):
        if False:
            yield ""

    manager._client.scan_iter = empty_scan_iter
    manager.check_health = AsyncMock(return_value=(True, 0.5, None))  # type: ignore[method-assign]
    manager.get = AsyncMock(return_value="mock_value")  # type: ignore[method-assign]
    manager.set = AsyncMock(return_value=True)  # type: ignore[method-assign]
    manager.delete = AsyncMock(return_value=1)  # type: ignore[method-assign]
    manager.close = AsyncMock()  # type: ignore[method-assign]
    return manager


@pytest.fixture
async def test_client(
    test_settings: Settings,
    test_db_manager: DatabaseManager,
    mock_redis_manager: RedisManager,
) -> AsyncGenerator[AsyncClient, None]:
    """Provide an AsyncClient for testing FastAPI endpoints without external services."""
    app = create_app(test_settings)

    with (
        patch("railpilot.health.get_db_manager", return_value=test_db_manager),
        patch("railpilot.health.get_redis_manager", return_value=mock_redis_manager),
        patch("railpilot.main.get_db_manager", return_value=test_db_manager),
        patch("railpilot.main.get_redis_manager", return_value=mock_redis_manager),
    ):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            yield client
