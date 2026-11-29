# RailPilot MCP — Backup & Disaster Recovery Guide

## 1. Authoritative Data Boundaries

In RailPilot MCP, data persistence and authority boundaries are strictly separated:

| Component | Role | Authoritative? | Recovery Expectation |
|---|---|---|---|
| **PostgreSQL 16 + pgvector** | System of Record (Users, Bookings, Passengers, Memories, Scheduled Jobs, Browser Sessions) | **YES** | Point-in-time recovery required. Must be backed up regularly. |
| **Redis 7** | Short-lived cache, distributed locks, rate limiting | **NO** | Transient. Can be safely rebuilt or flushed at any time without data loss. |

---

## 2. PostgreSQL Backup Procedure

### Automated Logical Backup (`pg_dump`)
Run daily or hourly via cron / systemd timer:

```bash
# Set timestamp
TIMESTAMP=$(date +"%Y%m%d_%H%M%S")
BACKUP_DIR="/var/backups/railpilot"
mkdir -p "$BACKUP_DIR"

# Perform compressed custom-format dump
pg_dump -h localhost -p 5434 -U railpilot_admin -d railpilot_production \
  --format=custom \
  --file="$BACKUP_DIR/railpilot_db_$TIMESTAMP.dump"

# Retain last 30 daily backups
find "$BACKUP_DIR" -type f -name "railpilot_db_*.dump" -mtime +30 -delete
```

### pgvector Specific Considerations
`pgvector` vector embeddings in the `memories` table are fully serializable by `pg_dump`. When restoring to a fresh PostgreSQL instance, ensure the vector extension is available:

```sql
CREATE EXTENSION IF NOT EXISTS vector;
```

---

## 3. Database Restore Procedure

To restore from a backup file:

```bash
# 1. Stop application containers to prevent write skew
docker compose -f docker-compose.prod.yml stop railpilot

# 2. Restore schema and data
pg_restore -h localhost -p 5434 -U railpilot_admin -d railpilot_production \
  --clean --if-exists --no-owner --no-privileges \
  "$BACKUP_DIR/railpilot_db_YYYYMMDD_HHMMSS.dump"

# 3. Verify migrations status
alembic current
alembic upgrade head

# 4. Restart application
docker compose -f docker-compose.prod.yml start railpilot
```

---

## 4. Redis Recovery Procedure

If Redis crashes, suffers data corruption, or restarts without persistence:
1. Restart the Redis container:
   ```bash
   docker compose -f docker-compose.prod.yml restart redis
   ```
2. RailPilot automatically recovers:
   - Rate limiting windows reset safely.
   - Distributed Tatkal scheduler locks automatically re-acquire via `RecoveryManager` on the next poll.
   - Memory query caches gracefully re-populate from PostgreSQL on the next cache miss.

---

## 5. Migration Recovery

If an Alembic migration fails midway:
1. Inspect the current version:
   ```bash
   alembic current
   ```
2. Rollback the incomplete migration:
   ```bash
   alembic downgrade -1
   ```
3. Fix the migration script or database constraint issue.
4. Re-apply:
   ```bash
   alembic upgrade head
   ```
