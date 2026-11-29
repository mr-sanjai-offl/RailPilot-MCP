# RailPilot MCP

[![Python Version](https://img.shields.io/badge/python-3.12%2B-blue.svg)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115%2B-009688.svg)](https://fastapi.tiangolo.com/)
[![FastMCP](https://img.shields.io/badge/FastMCP-Server-purple.svg)](https://github.com/jlowin/fastmcp)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16%2B%20%2B%20pgvector-336791.svg)](https://www.postgresql.org/)
[![License](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)

**RailPilot MCP** is a production-grade conversational railway booking platform built on the Model Context Protocol (MCP). It provides a reliable, deterministic backend designed for conversational train discovery, preference management, Tatkal scheduling, and human-in-the-loop railway booking.

> [!NOTE]
> **Phase 01–07 Production-Grade Conversational Railway Platform**: Established core architecture, database models, async session management, Alembic migrations (`001_initial` through `005_browser_sessions`), Redis caching & distributed locking, structured logging, health probes, railway provider abstraction (`MockRailwayProvider`), deterministic station resolver, booking state machine, 22 production FastMCP tools, interactive MCP App presentation layer (`ui://railpilot/app.html`), token-efficient semantic memory engine with pgvector, high-precision deterministic Tatkal scheduler (10:00 AM IST AC / 11:00 AM IST Non-AC), secure browser session handoff with cryptographically hashed one-time tokens, and complete production hardening (rate limiting, security headers, non-root containers, CI/CD, operational runbooks). Real IRCTC automation, payment processing, CAPTCHA bypass, and live browser execution remain strictly human-in-the-loop.

---

## Architecture

```text
MCP Host / Chat Interface (Claude, Cursor, Antigravity)
                        │
                        ▼
               RailPilot MCP Server
            (FastMCP 22 Domain Tools)
        ┌───────────────┼───────────────┬──────────────────┐
        ▼               ▼               ▼                  ▼
  Booking Engine  Memory Engine  Tatkal Scheduler  Browser Handoff
 (State Machine) (pgvector+Redis)(10/11 AM IST)   (HITL Sessions)
        │               │               │                  │
        └───────────────┼───────────────┴──────────────────┘
                        ▼
             PostgreSQL 16 + pgvector
                        │
                        ▼
              Redis (Cache & Locks)
```

---

## Features

- [x] **Async Architecture**: Fully non-blocking I/O using FastAPI, SQLAlchemy 2.x async, and asyncpg.
- [x] **Database & Migrations**: PostgreSQL schema managed via Alembic with UUID primary keys and relational integrity (`001_initial`, `002_booking_domain`).
- [x] **pgvector Ready**: Native database schema designed for semantic memory and passenger preferences.
- [x] **Redis Layer**: Asynchronous connection pooling for distributed locks, caching, and state management.
- [x] **Railway Provider Abstraction**: Clean provider protocol with deterministic `MockRailwayProvider` supporting realistic train schedules and availability.
- [x] **Station Resolver**: Deterministic alias resolver supporting variations like `Erode`, `ERD`, `Erode Junction`, `Chennai`, `MAS`, `Central`, `CBE`.
- [x] **Deterministic State Machine**: Strict 12-state workflow machine enforcing valid sequential transitions (`IDLE` -> `COLLECTING_DETAILS` -> `SEARCHING` -> `TRAIN_SELECTED` -> `PASSENGERS_READY` -> `REVIEW`).
- [x] **Production MCP Tools**: 22 low-token JSON tools with compact responses and structured error envelopes (`search_trains`, `get_availability`, `get_passengers`, `get_booking_context`, `select_train`, `select_passengers`, `prepare_booking`, `save_booking`, `remember_preference`, `get_memories`, `retrieve_memory`, `forget_memory`, `schedule_tatkal_booking`, `get_scheduled_jobs`, `get_scheduled_job`, `cancel_scheduled_job`, `create_browser_handoff`, `get_browser_session`, `list_browser_sessions`, `close_browser_session`, `complete_browser_handoff`, `railpilot_status`).
- [x] **User Isolation**: Comprehensive data boundary checks preventing cross-user passenger, booking, memory, or scheduled job access.
- [x] **Structured Logging & Redaction**: Automatic redaction of passwords, tokens, cookies, and sensitive credentials.
- [x] **Health & Readiness Probes**: `/health` for liveness and `/ready` with dependency checks.
- [x] **MCP App Presentation Layer**: Production-grade lightweight UI built with React, TypeScript, and Vite, packaged via `vite-plugin-singlefile` into an SEP-1865 compliant MCP App resource (`ui://railpilot/app.html`), with user preferences drawer and interactive Tatkal scheduler panel with client-side zero-LLM countdown.
- [x] **Memory & Token Efficiency Layer (Phase 04)**: Deterministic preference taxonomy, duplicate resolution, structured-first retrieval fast path, pgvector cosine search, Redis query caching with invalidation, and strict token budget enforcement (`MEMORY_MAX_RESULTS=5`, `MEMORY_MAX_CONTEXT_CHARS=1200`).
- [x] **Tatkal Scheduler (Phase 05)**: High-precision deterministic Tatkal scheduler respecting railway rules (10:00:00 AM IST for AC classes, 11:00:00 AM IST for Non-AC classes 1 calendar day before travel), state machine enforcement, Redis distributed locking (`railpilot:tatkal:lock:{job_id}`), restart recovery (`RecoveryManager`), and human-in-the-loop handoff (`USER_ACTION_REQUIRED`).
- [x] **Browser Session Handoff (Phase 06)**: Secure browser-session abstraction with deterministic state machine (8 states: `CREATED` -> `READY` -> `USER_OPENED` -> `USER_ACTION_REQUIRED` -> `COMPLETED`/`CLOSED`/`EXPIRED`/`FAILED`), cryptographically secure one-time handoff tokens (`secrets.token_urlsafe(32)`, SHA-256 hashed in database, never logged), 5 dedicated MCP tools, interactive `BrowserSessionPanel.tsx` in MCP App with zero-LLM local countdown and human compliance checklist, and strict Human-in-the-Loop authorization preventing autonomous railway transactions or CAPTCHA bypass.
- [x] **Production Hardening & Operations (Phase 07)**: Hardened configuration with fail-fast production validators, API key authentication with principal context propagation, centralized authorization guards, Redis-backed rate limiting, security headers, request size limits, non-root Docker deployment, production compose topology, CI/CD pipeline, and comprehensive operational runbooks.

---

## Tech Stack

- **Backend Framework**: Python 3.12+, FastAPI, Uvicorn
- **MCP Framework**: FastMCP
- **Data Validation & Settings**: Pydantic v2, pydantic-settings
- **Database & ORM**: PostgreSQL 16, pgvector, SQLAlchemy 2.x (async), asyncpg
- **Database Migrations**: Alembic
- **Caching & Locks**: Redis 7+ (`redis.asyncio`)
- **Containerization**: Docker, Docker Compose
- **Quality & Testing**: pytest, pytest-asyncio, httpx, Ruff, Mypy

---

## Project Structure

```text
railpilot/
├── apps/
│   └── mcp_app/            # MCP App UI widgets (Phase 03)
├── src/
│   └── railpilot/
│       ├── booking/        # Booking domain workflows (Phase 02+)
│       ├── memory/         # Semantic memory engine (Phase 04+)
│       ├── scheduler/      # Tatkal scheduling jobs (Phase 05+)
│       ├── browser/        # Browser session handoff (Phase 06+)
│       ├── database/
│       │   ├── models/     # SQLAlchemy declarative models
│       │   ├── repositories/# Async repository pattern
│       │   ├── base.py     # Base declarative model & mixins
│       │   └── session.py  # Async database manager & session pool
│       ├── server/         # FastMCP server & diagnostic tools
│       ├── services/       # Core application services
│       ├── schemas/        # Pydantic v2 schemas
│       ├── config.py       # Pydantic-settings environment configuration
│       ├── logging.py      # Structured logger with secret redaction
│       ├── redis.py        # Async Redis manager
│       ├── health.py       # Liveness and readiness endpoints
│       └── main.py         # FastAPI application entrypoint
├── tests/
│   ├── unit/               # Fast, isolated unit tests
│   ├── integration/        # Database, Redis, and API integration tests
│   └── conftest.py         # Shared fixtures and mock clients
├── migrations/             # Alembic database migration scripts
├── docker/                 # Production Dockerfile & container docs
├── .env.example            # Environment configuration template
├── docker-compose.yml      # Local development multi-container stack
├── pyproject.toml          # Build configuration and dependencies
└── Makefile                # Development automation commands
```

---

## Local Setup

### 1. Prerequisites
- Python 3.12+
- Docker & Docker Compose
- `uv` (recommended) or `pip`

### 2. Installation
```bash
git clone https://github.com/your-org/railpilot-mcp.git
cd railpilot-mcp

# Create and activate virtual environment
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate

# Install dependencies in editable mode
pip install -e ".[dev]"
```

### 3. Environment Configuration
Copy the template configuration:
```bash
cp .env.example .env
```
Update `.env` with your development database and redis connection strings if needed.

---

## Database Migrations

Apply database migrations to the latest version:
```bash
alembic upgrade head
```

To rollback a migration:
```bash
alembic downgrade -1
```

---

## Running the Application

### Running with Docker Compose (Recommended)
Launch PostgreSQL (with pgvector), Redis, and RailPilot:
```bash
docker compose up --build
```

### Running Locally with Uvicorn
Start the FastAPI HTTP service:
```bash
uvicorn railpilot.main:app --reload --host 0.0.0.0 --port 8000
```
Check health:
```bash
curl http://localhost:8000/health
curl http://localhost:8000/ready
```

### Running the MCP Server
Run the FastMCP server directly:
```bash
fastmcp run src/railpilot/server/server.py
```

---

## Testing & Quality

Run the automated test suite:
```bash
pytest
```

Run code formatting and linting:
```bash
ruff check .
ruff format --check .
```

Run static type checking:
```bash
mypy src
```

---

## Roadmap

- **Phase 01**: Foundation, Database, Redis, Logging, Probes, MCP skeleton (Completed)
- **Phase 02**: MCP Booking Tools, station search, availability queries (Completed)
- **Phase 03**: Interactive MCP App UI components & SEP-1865 resource (Completed)
- **Phase 04**: Memory & Token Efficiency Layer with pgvector and Redis cache (Completed)
- **Phase 05**: High-precision Tatkal scheduler with deterministic 10 AM / 11 AM IST rules (Completed)
- **Phase 06**: Browser session handoff & Human-in-the-loop authorization (Completed)
- **Phase 07**: Production hardening, security auditing, and deployment (Completed)

---

## Operational Documentation

- [Production Deployment Guide](docs/operations/deployment.md)
- [Security & Compliance Architecture](docs/operations/security.md)
- [Backup & Disaster Recovery](docs/operations/backup-recovery.md)
- [Incident Response & Runbooks](docs/operations/incident-response.md)
