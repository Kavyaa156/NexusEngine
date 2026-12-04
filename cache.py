import json
from typing import Any

import redis.asyncio as redis

SESSION_TTL_SECONDS = 3600
DEFAULT_RATE_LIMIT_WINDOW_SECONDS = 60

def session_key(session_id: str) -> str:
    return f"sessions:{session_id}"

def rate_limit_key(scope: str, identifier: str) -> str:
    return f"ratelimit:{scope}:{identifier}"

async def set_session(
        client: redis.Redis,
        session_id: str,
        payload: dict[str, Any],
        ttl_seconds: int = SESSION_TTL_SECONDS,
) -> None:
    key = session_key(session_id)
    await client.set(key, json.dumps(payload), ex=ttl_seconds)

async def get_session(
        client: redis.Redis,
        session_id: str,
        *,
        refresh_ttl: bool = False,
        ttl_seconds: int = SESSION_TTL_SECONDS,
) -> dict[str, Any] | None:
    key = session_key(session_id)
    raw = await client.get(key)
    if raw is None:
        return None

    if refresh_ttl:
        await client.expire(key, ttl_seconds)

    return json.loads(raw)


async def delete_session(client: redis.Redis, session_id: str) -> int:
    """Delete a session immediately (e.g., on logout)."""
    return await client.delete(session_key(session_id))


async def get_ttl(client: redis.Redis, key: str) -> int:
    """Return remaining TTL in seconds (-2 if missing, -1 if no expiry)."""
    return await client.ttl(key)


async def hit_rate_limit_counter(
    client: redis.Redis,
    scope: str,
    identifier: str,
    window_seconds: int = DEFAULT_RATE_LIMIT_WINDOW_SECONDS,
) -> tuple[int, int]:
    """
    Atomically increment a rate-limit counter and ensure an expiry is set.
    Returns (current_count, ttl_remaining_seconds).
    """
    key = rate_limit_key(scope, identifier)

    async with client.pipeline(transaction=True) as pipe:
        pipe.incr(key)
        pipe.ttl(key)
        count, current_ttl = await pipe.execute()

    if count == 1 or current_ttl < 0:
        await client.expire(key, window_seconds)
        current_ttl = window_seconds

    return int(count), int(current_ttl)

