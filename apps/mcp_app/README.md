# RailPilot MCP App

The **RailPilot MCP App** is a lightweight, responsive, accessible presentation and interaction layer for the RailPilot railway booking platform.

Built on React, TypeScript, and Vite, it packages into a single self-contained document (`dist/index.html`) using `vite-plugin-singlefile`, conforming with the Model Context Protocol Apps specification (SEP-1865).

---

## Architecture

```text
MCP Host / Chat Interface (Claude, Cursor, Antigravity)
                         │
                         ▼
           RailPilot MCP App (Presentation)
     (Embedded iframe via ui://railpilot/app.html)
                         │ (JSON-RPC postMessage / Tools)
                         ▼
               RailPilot MCP Server
            (FastMCP 9 Domain Tools)
                         │
                         ▼
            Booking & Passenger Services
         ┌───────────────┴───────────────┐
         ▼                               ▼
   Booking State Machine          Railway Provider
   (IDLE -> REVIEW -> READY)       (MockRailwayProvider)
         │                               │
         └───────────────┬───────────────┘
                         │
                         ▼
              PostgreSQL 16 + Redis
```

---

## 8-Step Deterministic UI Workflow

1. **Search**: Origin, Destination, Journey Date, Class, Quota, swap stations, and validation.
2. **Train Results**: Train number, name, timings, duration, and selection.
3. **Availability**: Real-time status (`AVAILABLE`, `RAC`, `WAITLIST`), seat counts, fare, and class/quota switcher.
4. **Passengers**: Multi-selection of registered user passenger profiles with berth preferences.
5. **Review**: Comprehensive trip and fare breakdown, incomplete field detection (`prepare_booking`).
6. **Preparation Result**: Transition into authoritative engine `REVIEW` state.
7. **Human Confirmation**: Explicit user intent confirmation screen ("Ready for booking handoff").
8. **Handoff**: Handoff confirmation for user-controlled transaction completion.

---

## Quick Start & Development

### Prerequisites
- Node.js >= 20
- pnpm or npm

### Commands

```bash
# Navigate to MCP App directory
cd apps/mcp_app

# Install dependencies
pnpm install

# Run development server
pnpm run dev

# Run Vitest test suite
pnpm run test

# Typecheck with TypeScript
pnpm run typecheck

# Production build (outputs self-contained single-file dist/index.html)
pnpm run build
```

---

## MCP Server Integration

The compiled single-file bundle is exposed by the FastMCP server as a presentation resource:

```python
@server.resource(
    "ui://railpilot/app.html",
    name="RailPilot Booking UI",
    mime_type="text/html;profile=mcp-app",
    meta={"ui": {"prefersBorder": False}},
)
def railpilot_app_ui() -> str: ...
```

It is also reachable over HTTP at `/app` and `/ui` when running the FastAPI server.

---

## Safety & Security Boundary

- **No Secrets**: No database credentials, API keys, or railway credentials are included in frontend source.
- **Human-in-the-Loop**: RailPilot never performs autonomous payment, CAPTCHA solving, or final real-ticket booking execution.
- **Authoritative Server**: Backend services and PostgreSQL remain the single source of truth for booking state transitions and user authorization.
