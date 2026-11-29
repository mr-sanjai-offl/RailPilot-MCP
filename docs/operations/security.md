# RailPilot MCP — Security & Compliance Architecture

## 1. Core Operating Principle

> **"RailPilot prepares. Human controls. Railway website executes."**

RailPilot MCP is architecturally restricted from performing autonomous transactions on external railway platforms.

---

## 2. Security Boundaries

### 1. Zero Credential Persistence
- IRCTC credentials, passwords, transaction pins, credit/debit card numbers, and banking OTPs are **never accepted, stored, or processed** by RailPilot.
- All live submissions occur solely in the user's personal browser window.

### 2. No Autonomous Execution
Under no circumstances does RailPilot automate:
- CAPTCHA resolution or bypass.
- Anti-bot / proof-of-work challenge bypass.
- Final booking or payment confirmation buttons.
- SMS / email OTP interception.

### 3. Cryptographic Handoff Tokens
- Generated using `secrets.token_urlsafe(32)` (256-bit cryptographic entropy).
- Stored exclusively as SHA-256 hashes in PostgreSQL (`handoff_token_hash`).
- Raw token returned **exactly once** upon session creation.
- 15-minute TTL (`BROWSER_HANDOFF_TTL_SECONDS=900`) with auto-expiration.

### 4. Tenant Isolation & Authorization
- Every user-scoped resource (Passenger, Booking, Memory, Tatkal Job, Browser Session) is bounded by `user_id`.
- Centralized authorization guards (`require_booking_owner`, `require_browser_session_owner`, `require_scheduled_job_owner`) prevent horizontal privilege escalation.

### 5. Network Hardening
- Only port 8000 is published to the network.
- PostgreSQL (5432) and Redis (6379) are kept strictly within internal Docker bridge networks.

---

## 3. Data Retention Policy

| Category | Retention Duration | Cleanup Strategy |
|---|---|---|
| **Browser Sessions** | 24 Hours | Stale records marked EXPIRED after 15m; swept every 60s. |
| **Scheduled Jobs** | 30 Days | Retained for auditability; archived periodically. |
| **User Memories** | Indefinite (User-controlled) | Explicit deletion via `forget_memory` tool. |
| **Booking Records** | 90 Days | Authoritative booking snapshots retained for travel history. |
| **Logs** | 14 Days | Rotated daily via logrotate; secrets automatically redacted. |
