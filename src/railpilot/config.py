"""Application configuration management using Pydantic Settings."""

from functools import lru_cache
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """RailPilot runtime configuration settings."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )

    # Application
    APP_NAME: str = Field(default="RailPilot MCP", description="Application service name")
    APP_ENV: Literal["development", "testing", "staging", "production"] = Field(
        default="development", description="Runtime environment"
    )
    APP_VERSION: str = Field(default="0.1.0", description="Application version")
    LOG_LEVEL: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = Field(
        default="INFO", description="Logging verbosity level"
    )
    TIMEZONE: str = Field(default="Asia/Kolkata", description="Application default timezone")
    SECRET_KEY: str = Field(
        default="dev-insecure-secret-key-change-in-production-min-32-chars",
        description="Secret key for signing and hashing",
    )

    # Database
    DATABASE_URL: str = Field(
        default="postgresql+asyncpg://postgres:postgres@localhost:5432/railpilot_dev",
        description="Asyncpg PostgreSQL connection URI",
    )
    DB_POOL_SIZE: int = Field(default=5, description="Connection pool size")
    DB_MAX_OVERFLOW: int = Field(default=10, description="Max overflow connections")
    DB_POOL_TIMEOUT: float = Field(default=30.0, description="Pool checkout timeout in seconds")
    DB_POOL_RECYCLE: int = Field(default=1800, description="Connection recycle interval in seconds")

    # Redis
    REDIS_URL: str = Field(
        default="redis://localhost:6379/0",
        description="Redis connection URI",
    )
    REDIS_SOCKET_TIMEOUT: float = Field(default=5.0, description="Redis socket timeout in seconds")

    # MCP / HTTP Server
    MCP_SERVER_HOST: str = Field(default="0.0.0.0", description="Bind host for the server")
    MCP_SERVER_PORT: int = Field(default=8000, description="Bind port for the server")

    # Memory & Vector Embeddings (Phase 04)
    EMBEDDING_PROVIDER: Literal["none", "mock", "openai", "sentence-transformers"] = Field(
        default="none",
        description="Embedding provider type ('none' for structured-only, 'mock' for local tests)",
    )
    EMBEDDING_DIMENSION: int = Field(
        default=384,
        description="Vector dimension size for pgvector embeddings",
    )
    MEMORY_MAX_RESULTS: int = Field(
        default=5,
        description="Maximum number of memories to return in retrieval",
    )
    MEMORY_MAX_CONTEXT_CHARS: int = Field(
        default=1200,
        description="Maximum character budget for token-efficient memory context",
    )
    MEMORY_CACHE_TTL_SECONDS: int = Field(
        default=300,
        description="Short-lived Redis cache TTL for memories in seconds",
    )

    # Tatkal Scheduler (Phase 05)
    SCHEDULER_ENABLED: bool = Field(
        default=True,
        description="Enable background Tatkal scheduler worker",
    )
    SCHEDULER_POLL_INTERVAL_SECONDS: int = Field(
        default=30,
        description="Fallback poll interval for due jobs in seconds",
    )
    SCHEDULER_LOCK_TTL_SECONDS: int = Field(
        default=120,
        description="Redis distributed lock TTL for Tatkal jobs in seconds",
    )

    # Browser Session Handoff (Phase 06)
    BROWSER_HANDOFF_ENABLED: bool = Field(
        default=True,
        description="Enable browser session handoff for human-in-the-loop bookings",
    )
    BROWSER_HANDOFF_TTL_SECONDS: int = Field(
        default=900,
        description="Expiration lifetime for browser handoff sessions in seconds (default 15 minutes)",
    )
    BROWSER_SESSION_CLEANUP_INTERVAL_SECONDS: int = Field(
        default=60,
        description="Interval in seconds for sweeping expired browser sessions",
    )
    BROWSER_PROVIDER: Literal["mock", "human"] = Field(
        default="mock",
        description="Browser session provider implementation ('mock' for testing, 'human' for production)",
    )

    @property
    def is_development(self) -> bool:
        """Check if environment is development."""
        return self.APP_ENV == "development"

    @property
    def is_production(self) -> bool:
        """Check if environment is production."""
        return self.APP_ENV == "production"

    @property
    def is_testing(self) -> bool:
        """Check if environment is testing."""
        return self.APP_ENV == "testing"


@lru_cache
def get_settings() -> Settings:
    """Return a cached instance of application settings."""
    return Settings()
