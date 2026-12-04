from fastapi import Depends, HTTPException, Request, Response, status
import redis.asyncio as redis

from cache import DEFAULT_RATE_LIMIT_WINDOW_SECONDS, hit_rate_limit_counter
from redis_client import get_redis


def _resolve_client_ip(request: Request) -> str:
    """Extract client IP address from request."""
    if request.client and request.client.host:
        return request.client.host
    return "unknown"


class RateLimiter:
    """
    FastAPI dependency factory enforcing fixed-window rate limits in Redis.
    Uses X-User-Id when present, falling back to client IP.
    """

    def __init__(
        self,
        max_requests: int = 20,
        window_seconds: int = DEFAULT_RATE_LIMIT_WINDOW_SECONDS,
    ) -> None:
        if max_requests < 1:
            raise ValueError("max_requests must be at least 1")
        if window_seconds < 1:
            raise ValueError("window_seconds must be at least 1")
        self.max_requests = max_requests
        self.window_seconds = window_seconds

    async def __call__(
        self,
        request: Request,
        response: Response,
        redis_conn: redis.Redis = Depends(get_redis),
    ) -> None:
        user_id = request.headers.get("X-User-Id")
        if user_id:
            scope = "user"
            identifier = user_id.strip()
        else:
            scope = "ip"
            identifier = _resolve_client_ip(request)

        count, ttl_seconds = await hit_rate_limit_counter(
            client=redis_conn,
            scope=scope,
            identifier=identifier,
            window_seconds=self.window_seconds,
        )

        remaining = max(0, self.max_requests - count)
        headers = {
            "X-RateLimit-Limit": str(self.max_requests),
            "X-RateLimit-Remaining": str(remaining),
            "X-RateLimit-Reset": str(ttl_seconds),
        }

        if count > self.max_requests:
            headers["Retry-After"] = str(ttl_seconds)
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Rate limit exceeded. Please try again later.",
                headers=headers,
            )

        response.headers.update(headers)