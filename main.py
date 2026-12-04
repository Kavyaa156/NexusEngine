from fastapi import FastAPI, Request, status, Depends
from fastapi.responses import JSONResponse
import asyncio
import time
from models import QueryRequest
from stream_router import router as stream_router
from contextlib import asynccontextmanager
from redis_client import close_redis, init_redis, get_redis
from cache import delete_session, get_session, set_session
from rate_limiter import RateLimiter
import redis.asyncio as redis

@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_redis()
    try:
        yield 
    finally:
        await close_redis()

app = FastAPI(title="NexusEngine", lifespan=lifespan)

# Example reusable limiters
standard_limit = RateLimiter(max_requests=30, window_seconds=60)
strict_limit = RateLimiter(max_requests=5, window_seconds=60)

@app.get("/health", dependencies=[Depends(standard_limit)])
async def health_check():
    return {"status": "ok"}


@app.post("/query", dependencies=[Depends(strict_limit)])
async def run_query(payload: dict):
    return {"received": payload}


@app.post("/session/{session_id}")
async def create_or_update_session(
    session_id: str,
    data: dict,
    redis_conn: redis.Redis = Depends(get_redis),
    _: None = Depends(standard_limit),
):
    await set_session(redis_conn, session_id, data)
    return {"session_id": session_id, "stored": True}


@app.get("/session/{session_id}")
async def read_session(
    session_id: str,
    redis_conn: redis.Redis = Depends(get_redis),
    _: None = Depends(standard_limit),
):
    session_data = await get_session(redis_conn, session_id, refresh_ttl=True)
    return {"session_id": session_id, "data": session_data}


@app.delete("/session/{session_id}")
async def remove_session(
    session_id: str,
    redis_conn: redis.Redis = Depends(get_redis),
    _: None = Depends(standard_limit),
):
    deleted = await delete_session(redis_conn, session_id)
    return {"session_id": session_id, "deleted": bool(deleted)}

app.include_router(stream_router)

class NexusEngineError(Exception):
    def __init__(self, message: str, error_code: str):
        self.message = message
        self.error_code = error_code

@app.exception_handler(NexusEngineError)
async def nexus_engine_exception_handler(request: Request, exc: NexusEngineError):
    return JSONResponse(
        status_code = status.HTTP_400_BAD_REQUEST,
        content = {
            "status": "error",
            "error_code": exc.error_code,
            "message": exc.message,
        },
    )

@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    return JSONResponse(
        status_code = status.HTTP_500_INTERNAL_SERVER_ERROR,
        content = {
            "status": "error",
            "error_code": "INTERNAL_SERVER_ERROR",
            "message": "An unexpected error occured inside NexusEngine",
        },
    )

# --- Performance-Tracking Middleware ---
@app.middleware("http")
async def add_process_time_header(request: Request, call_next):
    start_time = time.monotonic()
    response = await call_next(request)
    process_time = time.monotonic() - start_time
    response.headers["X-Process-Time"] = f"{process_time:.4f} seconds"
    return response

# --- Route Handler ---
@app.post("/query")
async def run_query(body: QueryRequest):
    user_prompt = body.prompt
    
    temp = body.temperature
    tokens = body.max_tokens

    await asyncio.sleep(1.0)

    return {
        "status": "success",
        "received_prompt": user_prompt,
        "parameters_used": {
            "temperature": temp,
            "max_tokens": tokens
        },
        "engine_response": f"NexusEngine successfully processed your query: '{user_prompt}'"    
    }