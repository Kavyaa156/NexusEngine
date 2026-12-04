```markdown
# NexusEngine

Asynchronous AI knowledge and analytics backend built with **FastAPI**, **Python (`asyncio`)**, and **Upstash Redis** (`redis.asyncio`), served via **Uvicorn**.

This stage of the project implements the **state, session caching, and rate-limiting foundation** along with core API routes and interactive testing via Swagger UI.

---

## Architecture & Module Responsibilities

* **`redis_client.py` (Connection Lifecycle & Pool)**
  * Initializes a shared async Upstash Redis connection pool on application startup (`init_redis()`).
  * Closes the connection cleanly on application shutdown (`close_redis()`).
  * Exposes the active Redis client to FastAPI routes and dependencies via `get_redis()`.
* **`cache.py` (Namespacing, Serialization, TTL Sessions & Atomic Counters)**
  * Namespaces Redis keys so session data and rate-limit counters stay isolated.
  * Serializes Python dictionaries to JSON when storing sessions and deserializes JSON back into Python objects on read.
  * Manages session CRUD (`set_session`, `get_session`, `delete_session`) and time-to-live (`TTL`) expiration / sliding refresh (`get_ttl`).
  * Implements fixed-window rate-limit counter updates (`hit_rate_limit_counter`) using atomic Redis `INCR` and `EXPIRE` operations.
* **`rate_limiter.py` (FastAPI Rate-Limiting Dependency)**
  * Provides a reusable `RateLimiter(max_requests=..., window_seconds=...)` dependency factory.
  * Resolves request identity by `X-User-Id` header (`scope="user"`) when present, falling back to the client IP address (`scope="ip"`).
  * Attaches `X-RateLimit-Limit`, `X-RateLimit-Remaining`, and `X-RateLimit-Reset` response headers.
  * Rejects requests above `max_requests` with `429 Too Many Requests` and a `Retry-After` header indicating remaining window seconds.
* **`main.py` (Application Entry Point & Routes)**
  * Wires `init_redis()` and `close_redis()` into FastAPI's `lifespan` context manager.
  * Defines reusable limiter instances (such as `standard_limit` and `strict_limit`) and attaches them via `Depends(...)`.
  * Exposes routes including `/health`, `/query`, `/stream`, and `/session/{session_id}` (Create/Update, Read, Delete).

---

## Tech Stack & Why Each Was Used

| Technology | Role | Reason for Selection |
| :--- | :--- | :--- |
| **Python (`asyncio`)** | Language & async runtime | Non-blocking I/O while awaiting network calls to Redis and downstream services. |
| **FastAPI** | Web framework & dependency injection | Clean `async` endpoints, request validation, `Depends(...)` composition, and automatic OpenAPI/Swagger UI docs. |
| **Upstash Redis (`redis.asyncio`)** | In-memory store, TTL & counters | Fast key-value operations, automatic TTL expiration, atomic `INCR`/`EXPIRE` counters, and managed TLS connectivity. |
| **Uvicorn** | ASGI server | Runs the FastAPI app locally with `--reload` support during development. |

---

## Project Structure

```text
NexusEngine/
├── main.py
├── redis_client.py
├── cache.py
├── rate_limiter.py
└── README.md

```

---

## Running & Testing Locally

### 1. Start the Server

From the project root with your virtual environment active:

```powershell
.\.venv\Scripts\python.exe -m uvicorn main:app --reload

```

### 2. Interactive Testing in Swagger UI

Open `http://127.0.0.1:8000/docs` in your browser to test:

1. **Create / Update Session:** `POST /session/{session_id}` (e.g., `session_id = test-1`, body `{"topic": "redis"}`) -> returns `200` with `"stored": true` and `x-ratelimit-*` headers.
2. **Read Session:** `GET /session/{session_id}` -> returns stored data and decrements `x-ratelimit-remaining`.
3. **Delete / TTL Expiry Check:** `DELETE /session/{session_id}` -> returns `200` with `"deleted": true` if still active, or `"deleted": false` if the session already expired via Redis TTL.
4. **Rate Limit (`429`) Check:** Send repeated requests to a rate-limited endpoint (such as `POST /query`) beyond `max_requests` within `window_seconds` to observe `429 Too Many Requests` and `Retry-After`.

### 3. Burst Rate-Limit Test via PowerShell

In a second PowerShell terminal while Uvicorn is running:

```powershell
1..7 | ForEach-Object {
    try {
        $r = Invoke-WebRequest -Uri "[http://127.0.0.1:8000/query](http://127.0.0.1:8000/query)" -Method POST -Body '{"q":"test"}' -ContentType "application/json"
        "Req $_ -> $($r.StatusCode) | Remaining: $($r.Headers['X-RateLimit-Remaining'])"
    } catch {
        "Req $_ -> $($_.Exception.Response.StatusCode.value__) | Retry-After: $($_.Exception.Response.Headers['Retry-After'])"
    }
}

```

### 4. Stop the Server

Press `Ctrl+C` in the Uvicorn terminal window when finished.

---

## Current Status & Next Steps

* **Completed:** Async Upstash Redis client lifecycle, JSON session caching with TTL, atomic `INCR` + `EXPIRE` rate limiting (`user` and `ip` scopes with `429` + `Retry-After`), and end-to-end Swagger UI verification.
* **Upcoming:** Implement business logic inside `/query` and `/stream` (AI knowledge retrieval, analytics, and streaming responses), refine user authentication/proxy IP handling as needed, and add automated test coverage.

```

```