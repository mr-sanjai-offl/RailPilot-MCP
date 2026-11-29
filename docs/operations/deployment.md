# RailPilot MCP — Production Deployment Guide

## 1. System Requirements

- **Operating System**: Linux (Ubuntu 22.04 LTS / Debian 12 recommended)
- **Container Engine**: Docker 24+ and Docker Compose v2+
- **Host Specs**: Minimum 2 vCPU, 4GB RAM, 20GB SSD
- **Network**: Port 8000 exposed (HTTP/MCP). Ports 5432 and 6379 strictly internal.

---

## 2. Environment Configuration

Create `/etc/railpilot/.env` or deploy via your secret orchestrator (e.g., Vault, AWS Secrets Manager):

```env
APP_NAME="RailPilot MCP"
APP_ENV=production
APP_VERSION=0.1.0
LOG_LEVEL=INFO
TIMEZONE=Asia/Kolkata

# Minimum 32 characters, randomly generated
SECRET_KEY=generate_a_cryptographically_secure_random_key_min_32_chars

POSTGRES_USER=railpilot_admin
POSTGRES_PASSWORD=use_a_strong_database_password_here
POSTGRES_DB=railpilot_production

DATABASE_URL=postgresql+asyncpg://railpilot_admin:use_a_strong_database_password_here@postgres:5432/railpilot_production
REDIS_URL=redis://redis:6379/0

# Rate Limiting & Security
RATE_LIMIT_ENABLED=true
RATE_LIMIT_REQUESTS=60
RATE_LIMIT_WINDOW_SECONDS=60
CORS_ALLOWED_ORIGINS=["https://railpilot.yourdomain.com"]

# Browser Handoff
BROWSER_HANDOFF_ENABLED=true
BROWSER_PROVIDER=human
```

---

## 3. Deployment with Docker Compose

To deploy the production stack:

```bash
# 1. Clone repository
git clone https://github.com/your-org/railpilot-mcp.git
cd railpilot-mcp

# 2. Build and start production stack
docker compose -f docker-compose.prod.yml up -d --build

# 3. Apply database migrations
docker compose -f docker-compose.prod.yml exec railpilot alembic upgrade head

# 4. Verify deployment health
curl -f http://localhost:8000/health
curl -f http://localhost:8000/ready
```

---

## 4. MCP Host Integration

Connect FastMCP hosts (Claude Desktop, Cursor, Antigravity) via SSE or HTTP transport:

```json
{
  "mcpServers": {
    "railpilot": {
      "url": "https://railpilot.yourdomain.com/mcp",
      "headers": {
        "X-API-Key": "your-assigned-user-api-key"
      }
    }
  }
}
```

---

## 5. Reverse Proxy & TLS (Nginx Example)

```nginx
server {
    listen 443 ssl http2;
    server_name railpilot.yourdomain.com;

    ssl_certificate /etc/letsencrypt/live/railpilot.yourdomain.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/railpilot.yourdomain.com/privkey.pem;

    client_max_body_size 1M;

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_set_header X-Request-ID $request_id;
    }
}
```

---

## 6. Rollback Procedure

To roll back a faulty deployment:

```bash
# Revert to previous release git tag / commit
git checkout <previous_verified_commit>

# Rebuild and restart
docker compose -f docker-compose.prod.yml up -d --build railpilot

# Check health
curl -f http://localhost:8000/health
```
