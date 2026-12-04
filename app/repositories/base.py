"""Base repository for common database operations."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from sqlalchemy import delete, select, update

if TYPE_CHECKING:
    from sqlalchemy.ext.asyncio import AsyncSession
    from sqlalchemy.orm import InstrumentedAttribute


class BaseRepository:
    """Base repository providing common CRUD operations."""

    model: type[Any]

    def __init__(self, session: AsyncSession):
        self.session = session

    async def get(self, primary_key: Any) -> Any | None:
        """Get entity by primary key."""
        pk_col = getattr(self.model, self._get_pk_column())
        stmt = select(self.model).where(pk_col == primary_key)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def list(
        self,
        order_by: list[str | InstrumentedAttribute] | None = None,
        limit: int | None = None,
        offset: int | None = None,
    ) -> list[Any]:
        """List entities with optional ordering and pagination."""
        stmt = select(self.model)

        if order_by:
            stmt = stmt.order_by(*order_by)
        if limit is not None:
            stmt = stmt.limit(limit)
        if offset is not None:
            stmt = stmt.offset(offset)

        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def create(self, entity: Any) -> Any:
        """Create a new entity."""
        self.session.add(entity)
        await self.session.flush()
        return entity

    async def update(self, primary_key: Any, **kwargs: Any) -> Any | None:
        """Update entity by primary key."""
        pk_col = getattr(self.model, self._get_pk_column())

        stmt = (
            update(self.model).where(pk_col == primary_key).values(**kwargs).returning(self.model)
        )
        result = await self.session.execute(stmt)
        await self.session.flush()
        return result.scalar_one_or_none()

    async def delete(self, primary_key: Any) -> bool:
        """Delete entity by primary key. Returns True if deleted."""
        pk_col = getattr(self.model, self._get_pk_column())

        stmt = delete(self.model).where(pk_col == primary_key)
        result = await self.session.execute(stmt)
        await self.session.flush()
        return result.rowcount > 0

    def _get_pk_column(self) -> str:
        """Get the primary key column name."""
        return self.model.__tablename__ + "_id" if hasattr(self.model, "__tablename__") else "id"


class Repository(BaseRepository):
    """Alias for BaseRepository for backwards compatibility."""

    pass
