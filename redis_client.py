import os
from collections.abc import AsyncGenerator

import redis.asyncio as redis
from dotenv import load_dotenv

load_dotenv()

redis_client: redis.Redis | None = None


async def init_redis() -> redis.Redis:
    """Initialize a shared async Redis client with connection pooling."""
    global redis_client
    load_dotenv()
    redis_url = os.getenv("REDIS_URL")
    if not redis_url:
        raise RuntimeError("REDIS_URL is not set in environment or .env")

    if redis_client is None:
        redis_client = redis.from_url(
            redis_url,
            encoding="utf-8",
            decode_responses=True,
            max_connections=20,
        )
    return redis_client


async def close_redis() -> None:
    """Close the async Redis client cleanly on shutdown."""
    global redis_client
    if redis_client is not None:
        await redis_client.aclose()
        redis_client = None


async def get_redis() -> AsyncGenerator[redis.Redis, None]:
    """FastAPI dependency that yields the shared async Redis client."""
    client = await init_redis()
    yield client