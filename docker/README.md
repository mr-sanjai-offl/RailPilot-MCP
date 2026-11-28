# RailPilot MCP Docker Environment

This directory contains containerization resources for RailPilot MCP.

## Components
- `Dockerfile`: Production multi-stage build for the RailPilot FastAPI / MCP server.
- `docker-compose.yml` (in project root): Orchestrates PostgreSQL (with pgvector), Redis, and the RailPilot application.

## Quickstart
To launch the full local stack:
```bash
docker compose up --build
```

To stop:
```bash
docker compose down -v
```
