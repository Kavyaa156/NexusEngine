# NexusEngine

A high-performance asynchronous AI knowledge, hybrid retrieval, and execution-tracking backend built with **Python (`asyncio`)**, **FastAPI**, **Pydantic V2**, **PostgreSQL (`asyncpg` + SQLAlchemy 2.0)**, and **Upstash Redis (`redis.asyncio`)**.

NexusEngine is architected to combine non-blocking concurrency, token-level response streaming, durable relational persistence, and low-latency distributed caching and rate limiting into a modular, production-oriented API service.

---

## Core Capabilities & Implemented Architecture

### 1. Asynchronous Concurrency & Background Task Queue
* **Concurrent Execution (`test_async.py`):** Non-blocking I/O orchestration leveraging `asyncio.gather()` and `asyncio.as_completed()` to handle parallel network operations efficiently.
* **Producer-Consumer Worker Pipeline (`task_queue.py`):** Decoupled asynchronous background job processing built on `asyncio.Queue()`, enabling scalable, non-blocking task dispatch and worker consumption.

### 2. Async API Layer, Validation & Observability
* **FastAPI Application & Lifecycle (`main.py`):** Fully asynchronous route handlers paired with FastAPI's `lifespan` context manager to initialize and cleanly close shared database and Redis resources.
* **Strict Schema Validation (`models.py`):** Strongly typed request and response contracts powered by **Pydantic V2**, complete with custom field validators for input integrity.
* **Middleware & Fault Tolerance (`main.py`):** Request-tracing middleware measuring end-to-end execution latency (`X-Process-Time`) alongside centralized asynchronous exception handlers for consistent error responses.

### 3. Real-Time Token Streaming (Server-Sent Events)
* **Chunked HTTP Streaming (`stream_router.py`):** Real-time token-by-chunk response delivery over `/stream` implemented with `StreamingResponse` and asynchronous generators (`async def` / `yield`), providing low-latency progressive output over standard HTTP.

### 4. Asynchronous Relational Persistence (Repository Pattern)
* **Async Database Engine (`database.py`):** Non-blocking PostgreSQL connectivity configured with `asyncpg`, SQLAlchemy 2.0 `AsyncSession`, and async context managers.
* **Domain Data Models (`models_db.py`):** Strongly typed SQLAlchemy 2.0 mapped ORM entities for `Users`, `Executions`, and `Logs`.
* **Decoupled Data Access (`repo.py`):** Clean **Repository pattern** abstraction isolating persistence queries from API routing and business logic.

### 5. Distributed Session Store & Traffic Rate Limiting
* **Async Redis Client (`redis_client.py`):** Shared `redis.asyncio` connection pool managed across application startup and shutdown and injected via FastAPI dependencies.
* **Namespaced Caching & TTL Sessions (`cache.py`):** Key-namespaced Redis storage with JSON serialization/deserialization, CRUD session helpers, and automatic Time-To-Live (`TTL`) expiration.
* **User & IP-Scoped Rate Limiter (`rate_limiter.py`):** Reusable FastAPI dependency enforcing fixed-window rate limits via atomic Redis `INCR` and `EXPIRE` operations, emitting standard `X-RateLimit-*` headers and returning `429 Too Many Requests` with `Retry-After` guidance when thresholds are exceeded[cite: 3, 4, 6].

---

## Technology Stack

| Layer | Technology | Purpose |
| :--- | :--- | :--- |
| **Runtime & Concurrency** | Python 3, `asyncio` | Non-blocking I/O, concurrent task orchestration, and `asyncio.Queue` workers |
| **Web Framework & Validation** | FastAPI, Pydantic V2, Uvicorn | Async REST/SSE endpoints, dependency injection, strict schema validation, and OpenAPI docs |
| **Relational Database** | PostgreSQL, `asyncpg`, SQLAlchemy 2.0 | Asynchronous ORM persistence and Repository-pattern data access |
| **In-Memory Store & Throttling** | Upstash Redis (`redis.asyncio`) | Low-latency JSON session storage, TTL expiration, and atomic rate-limit counters |

---

## Project Structure

```text
NexusEngine/
├── main.py              # FastAPI app entry point, lifespan management, middleware & core routes
├── models.py            # Pydantic V2 schemas and custom validation rules
├── stream_router.py     # Server-Sent Events (SSE) async streaming endpoint
├── task_queue.py        # Async producer-consumer worker queue (asyncio.Queue)
├── database.py          # Async SQLAlchemy 2.0 engine and AsyncSession configuration
├── models_db.py         # SQLAlchemy 2.0 mapped ORM models (Users, Executions, Logs)
├── repo.py              # Repository-pattern persistence layer
├── redis_client.py      # Shared async Redis client and connection pool lifecycle
├── cache.py             # Namespaced JSON session store, TTL management & atomic counters
├── rate_limiter.py      # Reusable User/IP rate-limiting dependency (429 + Retry-After)
├── test_async.py        # Concurrent async I/O benchmark and verification script
├── verify_setup.py      # Environment and service connectivity verification script
├── .gitignore           # Excludes environment secrets, virtual environments, and cache artifacts
└── README.md            # Project documentation

```

---

## Getting Started

### Prerequisites

* Python 3.11+
* PostgreSQL instance (configured via `DATABASE_URL` in `.env`)
* Redis / Upstash Redis instance (configured via `REDIS_URL` in `.env`)

### Local Setup & Execution

1. **Create and activate a virtual environment, then install dependencies:**
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

```


2. **Verify environment configuration:**
```powershell
python verify_setup.py

```


3. **Start the ASGI server:**
```powershell
uvicorn main:app --reload

```


4. **Explore interactive API documentation:**
Navigate to `http://127.0.0.1:8000/docs` to inspect schemas and test endpoints (`/health`, `/query`, `/stream`, and `/session/{session_id}`).



---

## Verification & Testing

* **SSE Streaming Check:**
```powershell
curl -N [http://127.0.0.1:8000/stream](http://127.0.0.1:8000/stream)

```


* **Rate-Limiting Verification:**
Burst requests against protected endpoints (e.g., `POST /query`) return `X-RateLimit-Limit`, `X-RateLimit-Remaining`, and `X-RateLimit-Reset` headers on allowed calls and HTTP `429 Too Many Requests` with a `Retry-After` header once the window threshold is reached.



---

## Roadmap

* Integrate end-to-end hybrid retrieval and execution logging (`Users`, `Executions`, `Logs`) directly into `/query` and `/stream` pipelines.
* Expand automated unit and integration test suites with `pytest` and `httpx.AsyncClient`.
* Add token-based authentication and reverse-proxy header validation for production deployment.

---

## Author

**Kavyaa More** — Final-year B.E. Artificial Intelligence & Data Science

Building at the intersection of computer vision, deep learning security, and digital privacy.

[GitHub](https://github.com/Kavyaa156)
