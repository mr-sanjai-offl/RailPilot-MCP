# RailPilot MCP — Incident Response & Runbook

## 1. Incident Classification

| Severity | Definition | Target Resolution |
|---|---|---|
| **P0 (Critical)** | Entire service down, `/health` failing, database connection pool exhausted | < 30 Minutes |
| **P1 (High)** | Tatkal scheduler failing due to lock contention or Redis degradation | < 1 Hour |
| **P2 (Medium)** | Degraded response latencies, memory cache misses elevated | < 4 Hours |
| **P3 (Low)** | Minor logging or non-critical diagnostic errors | < 24 Hours |

---

## 2. Emergency Runbooks

### Runbook 1: PostgreSQL Outage / Connection Failures
1. Check container status:
   ```bash
   docker compose -f docker-compose.prod.yml ps postgres
   docker compose -f docker-compose.prod.yml logs --tail=100 postgres
   ```
2. Verify disk space on volume mount:
   ```bash
   df -h /var/lib/docker/volumes
   ```
3. Restart postgres:
   ```bash
   docker compose -f docker-compose.prod.yml restart postgres
   ```

### Runbook 2: Redis Failure / Cache Unavailability
1. Inspect Redis logs:
   ```bash
   docker compose -f docker-compose.prod.yml logs --tail=50 redis
   ```
2. Restart Redis:
   ```bash
   docker compose -f docker-compose.prod.yml restart redis
   ```
   *Note: RateLimiter and MemoryService gracefully fallback when Redis is restarting.*

### Runbook 3: Potential Credential Compromise
If an API key or SECRET_KEY is accidentally exposed:
1. Immediately generate a new `SECRET_KEY`:
   ```bash
   python -c "import secrets; print(secrets.token_urlsafe(48))"
   ```
2. Update `/etc/railpilot/.env` with new `SECRET_KEY`.
3. Invalidate all active browser sessions:
   ```sql
   UPDATE browser_sessions SET status = 'EXPIRED' WHERE status IN ('CREATED', 'READY', 'USER_OPENED', 'USER_ACTION_REQUIRED');
   ```
4. Restart application container:
   ```bash
   docker compose -f docker-compose.prod.yml restart railpilot
   ```
5. Review access logs for unauthorized calls using `X-Request-ID`.

### Runbook 4: Tatkal Scheduler Worker Stalled
1. Check worker logs:
   ```bash
   docker compose -f docker-compose.prod.yml logs --tail=100 railpilot | grep "scheduler"
   ```
2. If distributed locks are stuck, clear expired lock keys in Redis:
   ```bash
   docker compose -f docker-compose.prod.yml exec redis redis-cli --scan --pattern "railpilot:tatkal:lock:*" | xargs -r docker compose -f docker-compose.prod.yml exec redis redis-cli del
   ```
3. Restart worker:
   ```bash
   docker compose -f docker-compose.prod.yml restart railpilot
   ```
