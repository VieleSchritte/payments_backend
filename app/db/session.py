from __future__ import annotations

from collections.abc import AsyncIterator
from functools import lru_cache

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.config import Settings, get_settings


class SessionManager:
    """Own the async SQLAlchemy engine and session factory."""

    def __init__(self, settings: Settings) -> None:
        self.engine = create_async_engine(
            settings.database_url,
            pool_pre_ping=True,
            pool_recycle=1800,
        )
        self.session_maker = async_sessionmaker(
            bind=self.engine,
            class_=AsyncSession,
            autoflush=True,
            expire_on_commit=False,
        )

    async def close(self) -> None:
        """Dispose of the database connection pool."""
        await self.engine.dispose()


@lru_cache
def get_session_manager() -> SessionManager:
    return SessionManager(get_settings())


async def get_session() -> AsyncIterator[AsyncSession]:
    """Commit the request transaction on success and roll it back on failure."""
    async with get_session_manager().session_maker() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
