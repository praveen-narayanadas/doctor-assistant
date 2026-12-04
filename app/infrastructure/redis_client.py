"""Redis infrastructure - async Redis client."""

import json
from typing import Any

import redis.asyncio as redis

from app.config import settings


def create_redis_client() -> redis.Redis:
    """Create async Redis client."""
    return redis.from_url(settings.redis_url, decode_responses=True)


# Module-level client
_redis = create_redis_client()


async def get_redis() -> redis.Redis:
    """Get Redis client (FastAPI dependency)."""
    return _redis


# Convenience functions for common operations
async def get(key: str) -> Any:
    """Get value from Redis, JSON decoded if applicable."""
    value = await _redis.get(key)
    if value is None:
        return None
    try:
        return json.loads(value)
    except json.JSONDecodeError:
        return value


async def set(  # noqa: PLR0913, PLR0917
    key: str,
    value: Any,
    ex: int | None = None,
    px: int | None = None,
    nx: bool = False,  # noqa: FBT001, FBT002
    xx: bool = False,  # noqa: FBT001, FBT002
) -> bool:
    """Set value in Redis, JSON encoded if applicable."""
    try:
        data = json.dumps(value) if not isinstance(value, str) else value
    except (TypeError, ValueError):
        data = value
    return await _redis.set(key, data, ex=ex, px=px, nx=nx, xx=xx)


async def delete(key: str) -> int:
    """Delete key from Redis."""
    return await _redis.delete(key)


async def exists(key: str) -> bool:
    """Check if key exists in Redis."""
    return await _redis.exists(key) > 0
