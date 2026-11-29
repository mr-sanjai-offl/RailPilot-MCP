"""Asynchronous database manager and session lifecycle handling."""

import logging
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from typing import Any

from sqlalchemy import text
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from railpilot.config import Settings, get_settings
from railpilot.exceptions import DatabaseError

logger = logging.getLogger(__name__)


class DatabaseManager:
    """Manages async database engine, session factory, and connection lifecycle."""

    def __init__(self, settings: Settings | None = None) -> None:
        self._settings = settings or get_settings()
        self._engine: AsyncEngine | None = None
        self._sessionmaker: async_sessionmaker[AsyncSession] | None = None

    @property
    def engine(self) -> AsyncEngine:
        """Return the active async engine, raising an error if uninitialized."""
        if self._engine is None:
            raise DatabaseError(
                "DatabaseManager has not been initialized. Call initialize() first."
            )
        return self._engine

    @property
    def sessionmaker(self) -> async_sessionmaker[AsyncSession]:
        """Return the async session factory, raising an error if uninitialized."""
        if self._sessionmaker is None:
            raise DatabaseError(
                "DatabaseManager has not been initialized. Call initialize() first."
            )
        return self._sessionmaker

    def initialize(self) -> None:
        """Create the AsyncEngine and sessionmaker with connection pooling."""
        if self._engine is not None:
            return

        db_url = self._settings.DATABASE_URL
        is_sqlite = db_url.startswith("sqlite")

        engine_kwargs: dict[str, Any] = {
            "echo": False,
        }

        # Apply connection pooling options for PostgreSQL (SQLite does not support these)
        if not is_sqlite:
            engine_kwargs.update(
                {
                    "pool_size": self._settings.DB_POOL_SIZE,
                    "max_overflow": self._settings.DB_MAX_OVERFLOW,
                    "pool_timeout": self._settings.DB_POOL_TIMEOUT,
                    "pool_recycle": self._settings.DB_POOL_RECYCLE,
                    "pool_pre_ping": self._settings.DB_POOL_PRE_PING,
                }
            )

        self._engine = create_async_engine(db_url, **engine_kwargs)
        self._sessionmaker = async_sessionmaker(
            bind=self._engine,
            class_=AsyncSession,
            expire_on_commit=False,
            autoflush=False,
            autocommit=False,
        )
        logger.info(
            "DatabaseManager initialized with engine for %s",
            db_url.split("@")[-1] if "@" in db_url else db_url,
        )

    def get_pool_status(self) -> dict[str, Any]:
        """Return connection pool metrics for observability."""
        if self._engine is None:
            return {"status": "uninitialized"}
        pool = self._engine.pool
        if hasattr(pool, "size"):
            checked_in = getattr(pool, "checkedin", lambda: 0)()
            checked_out = getattr(pool, "checkedout", lambda: 0)()
            overflow = getattr(pool, "overflow", lambda: 0)()
            return {
                "pool_size": pool.size(),
                "checked_in": checked_in,
                "checked_out": checked_out,
                "overflow": overflow,
            }
        return {"status": "non_pooling"}

    async def prepare_extensions(self) -> None:
        """Prepare database extensions such as pgvector if supported."""
        if self._engine is None:
            return
        if self._settings.DATABASE_URL.startswith("postgresql"):
            try:
                async with self._engine.begin() as conn:
                    await conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector;"))
                    logger.info("PostgreSQL pgvector extension verified or created.")
            except Exception as exc:  # noqa: BLE001
                logger.warning("Could not enable pgvector extension: %s", exc)

    async def close(self) -> None:
        """Dispose of the database engine and all pooled connections."""
        if self._engine is not None:
            await self._engine.dispose()
            self._engine = None
            self._sessionmaker = None
            logger.info("DatabaseManager connections disposed cleanly.")

    async def check_health(self) -> bool:
        """Ping database to verify live connectivity."""
        if self._engine is None:
            return False
        try:
            async with self._engine.connect() as conn:
                result = await conn.execute(text("SELECT 1"))
                return result.scalar() == 1
        except Exception as exc:  # noqa: BLE001
            logger.error("Database health check failed: %s", exc)
            return False

    @asynccontextmanager
    async def session(self) -> AsyncGenerator[AsyncSession, None]:
        """Context manager providing an isolated AsyncSession with auto-rollback on error."""
        if self._sessionmaker is None:
            raise DatabaseError("Database sessionmaker is not initialized.")

        session: AsyncSession = self._sessionmaker()
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


# Module-level singleton
_db_manager: DatabaseManager | None = None


def get_db_manager() -> DatabaseManager:
    """Return or initialize the singleton DatabaseManager."""
    global _db_manager  # noqa: PLW0603
    if _db_manager is None:
        _db_manager = DatabaseManager()
    return _db_manager


async def get_db_session() -> AsyncGenerator[AsyncSession, None]:
    """FastAPI dependency for obtaining an async database session per request."""
    manager = get_db_manager()
    async with manager.session() as session:
        yield session
