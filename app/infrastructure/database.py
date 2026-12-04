"""Database infrastructure - SQLAlchemy async engine and session."""

from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.config import settings


def build_engine() -> AsyncEngine:
    """Create async SQLAlchemy engine."""
    return create_async_engine(
        settings.database_url,
        pool_pre_ping=True,
        pool_size=10,
        max_overflow=20,
        pool_timeout=30,
    )


# Module-level engine and session maker
_engine = build_engine()
SessionLocal = async_sessionmaker(_engine, class_=AsyncSession, expire_on_commit=False)


async def get_session() -> AsyncSession:
    """Get a database session (FastAPI dependency)."""
    async with SessionLocal() as session:
        yield session


async def close_engine() -> None:
    """Close all database connections."""
    await _engine.dispose()
