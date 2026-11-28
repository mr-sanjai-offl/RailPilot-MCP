"""Unit tests for configuration loading and validation."""

import os
from unittest.mock import patch

from railpilot.config import Settings, get_settings


def test_default_settings() -> None:
    """Test default values of application settings."""
    settings = Settings()
    assert settings.APP_NAME == "RailPilot MCP"
    assert settings.APP_ENV == "development"
    assert settings.APP_VERSION == "0.1.0"
    assert settings.LOG_LEVEL == "INFO"
    assert "asyncpg" in settings.DATABASE_URL
    assert "redis" in settings.REDIS_URL
    assert settings.is_development is True
    assert settings.is_production is False
    assert settings.is_testing is False


def test_environment_override() -> None:
    """Test that environment variables correctly override default settings."""
    with patch.dict(
        os.environ,
        {
            "APP_ENV": "production",
            "LOG_LEVEL": "WARNING",
            "MCP_SERVER_PORT": "9000",
        },
    ):
        settings = Settings()
        assert settings.APP_ENV == "production"
        assert settings.LOG_LEVEL == "WARNING"
        assert settings.MCP_SERVER_PORT == 9000
        assert settings.is_production is True
        assert settings.is_development is False


def test_cached_get_settings() -> None:
    """Test get_settings returns a valid Settings instance."""
    settings = get_settings()
    assert isinstance(settings, Settings)
    assert settings.APP_NAME is not None
