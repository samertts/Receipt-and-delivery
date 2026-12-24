# Deployment Guide — Ubuntu 22.04 LTS (Production)

## Table of Contents

1. [Prerequisites](#1-prerequisites)
2. [Quick Start (Docker Compose)](#2-quick-start-docker-compose)
3. [Manual Bare-Metal Deployment](#3-manual-bare-metal-deployment)
4. [Nginx Reverse Proxy with SSL](#4-nginx-reverse-proxy-with-ssl)
5. [Environment Configuration](#5-environment-configuration)
6. [Database Setup & Migrations](#6-database-setup--migrations)
7. [Systemd Services](#7-systemd-services)
8. [Firewall & Security Hardening](#8-firewall--security-hardening)
9. [Backup & Restore](#9-backup--restore)
10. [Logging & Monitoring](#10-logging--monitoring)
11. [Updating](#11-updating)
12. [Troubleshooting](#12-troubleshooting)

---

## 1. Prerequisites

### System Packages

```bash
sudo apt update && sudo apt upgrade -y
sudo apt install -y \
    curl wget git \
    python3 python3-pip python3-venv \
    postgresql postgresql-client \
    nginx \
    certbot python3-certbot-nginx \
    ufw \
    redis-server \
    libpq-dev
```

### Node.js 20 LTS

```bash
curl -fsSL https://deb.nodesource.com/setup_20.x | sudo -E bash -
sudo apt install -y nodejs
node --version
npm --version
```

### Python Virtual Environment (if not using Docker)

```bash
sudo apt install -y python3.12 python3.12-venv  # or use system Python 3.10
```

---

## 2. Quick Start (Docker Compose — Production)

The production stack uses `docker-compose.prod.yml` with:

| Service | Image | Role |
|---|---|---|
| `db` | `postgres:16-alpine` | PostgreSQL with tuned config |
| `backend` | Custom `backend/Dockerfile` | FastAPI via uvicorn; production schema changes are applied by a separate one-shot migration service |
| `frontend` | Custom `frontend/Dockerfile` | Multi‑stage build: Vite produces static files → nginx:alpine serves them + proxies `/api/` to backend |

No separate nginx reverse proxy is needed for a single-node pilot — the frontend container includes it. API calls from the SPA go to `/api/*` (same origin), and nginx forwards them to the backend. For a multi-site deployment, place an approved TLS-terminating gateway/load balancer in front of the sites. CORS must remain explicitly restricted to approved origins.

### 2.1 Install Docker

```bash
# Docker Engine
curl -fsSL https://get.docker.com | sudo sh
sudo usermod -aG docker $USER
newgrp docker

# Docker Compose plugin
sudo apt install -y docker-compose-plugin
```

### 2.2 Clone & Prepare

```bash
cd /opt
sudo git clone <your-repo-url> lab-receipt-system
sudo chown -R $USER:$USER lab-receipt-system
cd lab-receipt-system
cp deploy/.env.prod.example .env
chmod 600 .env
```

### 2.3 Configure `.env`

Copy `deploy/.env.prod.example` to `.env`, set `SECRET_KEY`, and generate **three different database passwords**. Use 32 random bytes encoded as hexadecimal (64 characters), which is URI-safe:

```bash
openssl rand -hex 32   # POSTGRES_PASSWORD
openssl rand -hex 32   # POSTGRES_MIGRATOR_PASSWORD
openssl rand -hex 32   # POSTGRES_RUNTIME_PASSWORD
openssl rand -hex 32   # VALKEY_PASSWORD
```

Put each independently generated value in its matching `.env` field. Do not reuse values or send them in chat, GitHub issues, logs or source control. Keep `.env` readable only by the deployment operator (`chmod 600 .env`).

The database identities are deliberately separated:
- `lab_user` is the PostgreSQL bootstrap administrator; only the database container's initialization process receives it.
- `bls_migrator` owns the application schema and is used only by the one-shot Alembic migration service.
- `bls_runtime` is used by FastAPI. It is not a superuser or schema owner, and it cannot update, delete or truncate `sample_custody_events`.

The API's distributed request limiter uses a private, password-protected Valkey service (BSD-licensed, Redis-protocol compatible). The application performs each sliding-window check in one Lua script, and production startup requires a healthy shared store. If the store becomes unavailable, API requests fail with HTTP 503 rather than falling back to per-process memory. Valkey is a single service in this Compose profile, so production high availability still requires a separately provisioned/monitored second Valkey node or an approved redundant topology.

The initialization script in `deploy/postgres/init` runs **only when PostgreSQL initializes an empty data directory**. It does not run again when an existing `pgdata` volume is mounted. For an existing installation, do not delete the volume and do not start the new application against it until a verified backup, a sanitized-clone rehearsal and a DBA-led role/ownership migration have been completed. See [Database role migration for existing data](#database-role-migration-for-existing-data).

### 2.4 Build, migrate once, and start

Production administrative-order uploads require both the ClamAV malware-scanning profile and an AES-256-GCM encryption keyring. Do not let every backend replica run Alembic at startup. Apply migrations exactly once from the designated deployment operator after a verified backup:

```bash
docker compose --profile migration --profile malware-scan -f docker-compose.prod.yml build
docker compose --profile migration --profile malware-scan -f docker-compose.prod.yml up -d db valkey
docker compose --profile migration --profile malware-scan -f docker-compose.prod.yml run --rm migrate
docker compose --profile malware-scan -f docker-compose.prod.yml up -d
docker compose --profile malware-scan -f docker-compose.prod.yml ps
```

Set ADMIN_ORDER_ENCRYPTION_KEYS and ADMIN_ORDER_ENCRYPTION_ACTIVE_KEY_ID in the protected environment before running Compose. The scanner must become healthy and its signatures must be no older than 72 hours before administrative-order uploads are accepted. If scanning or encryption is unavailable, the upload is rejected. See [ClamAV operations](docs/CLAMAV_OPERATIONS.md) and [archive encryption/key management](docs/ADMIN_ORDER_ENCRYPTION.md).

Keep `RUN_MIGRATIONS=false` on all application nodes. The migration profile is a one-shot job; do not run it concurrently on primary and standby sites.

### 2.5 Create the initial administrator (one time only)

The bootstrap command is available only as a container-side CLI; there is no unauthenticated HTTP bootstrap endpoint. It refuses to create an administrator if an admin account already exists.

```bash
read -r -p "Admin username: " BLS_BOOTSTRAP_USERNAME
read -r -p "Admin full name: " BLS_BOOTSTRAP_FULL_NAME
read -r -s -p "Strong admin password: " BLS_BOOTSTRAP_PASSWORD
echo
export BLS_BOOTSTRAP_USERNAME BLS_BOOTSTRAP_FULL_NAME BLS_BOOTSTRAP_PASSWORD
docker compose -f docker-compose.prod.yml exec \
  -e BLS_BOOTSTRAP_USERNAME \
  -e BLS_BOOTSTRAP_FULL_NAME \
  -e BLS_BOOTSTRAP_PASSWORD \
  backend python -m scripts.bootstrap_admin
unset BLS_BOOTSTRAP_USERNAME BLS_BOOTSTRAP_FULL_NAME BLS_BOOTSTRAP_PASSWORD
```

Use a unique password of at least the configured password policy. Store it in the approved Iraqi government credential vault; never commit it to `.env`, shell scripts, CI variables or Git. The CLI prints the created username and ID, never the password.

### 2.6 Verify

```bash
curl http://localhost/api/health
```

The frontend is available at `http://<server-ip>` (port 80).

### 2.7 Production Architecture

```
                         Internet
                            |
                         [UFW: 80, 443]
                            |
                    [frontend:80 (nginx)]
                      /              \
            serves /                  proxies /api/
        /usr/share/nginx/html      → http://backend:8000
          (Vue SPA, static)              |
                                     [FastAPI]
                                         |
                                     [PostgreSQL]
```

---

## 3. Manual Bare-Metal Deployment

For greater control or when Docker is not an option.

### 3.1 PostgreSQL Setup

Create three independent roles. Keep the PostgreSQL superuser outside the application and migration environment:

```bash
sudo -u postgres psql
```

```sql
CREATE ROLE bls_migrator LOGIN PASSWORD '<unique-64-hex-migrator-secret>'
  NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT;
CREATE ROLE bls_runtime LOGIN PASSWORD '<different-64-hex-runtime-secret>'
  NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT;
CREATE DATABASE lab_txn OWNER bls_migrator;
\c lab_txn
ALTER SCHEMA public OWNER TO bls_migrator;
REVOKE CREATE ON SCHEMA public FROM PUBLIC;
GRANT CONNECT ON DATABASE lab_txn TO bls_migrator, bls_runtime;
GRANT USAGE ON SCHEMA public TO bls_runtime;
ALTER DEFAULT PRIVILEGES FOR ROLE bls_migrator IN SCHEMA public
  GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO bls_runtime;
ALTER DEFAULT PRIVILEGES FOR ROLE bls_migrator IN SCHEMA public
  GRANT USAGE, SELECT ON SEQUENCES TO bls_runtime;
\q
```

The SQL above is for a **new empty database**. For an existing database, do not run it blindly: inspect existing object ownership and permissions on a sanitized clone first. The application runtime role must not own the database, schema, tables or custody history.

### 3.2 Frontend Build

```bash
cd /opt/lab-receipt-system/frontend
npm ci
npm run build
```

The output is in `frontend/dist/`. This will be served by Nginx.

### 3.3 Backend Setup

```bash
cd /opt/lab-receipt-system/backend
python3 -m venv venv
source venv/bin/activate
pip install --no-cache-dir -r requirements.txt

# Create a production .env
cp ../.env.example .env
# Edit .env with production values
```

Ensure the backend service environment uses the limited runtime identity:

```ini
DATABASE_URL=postgresql+psycopg://bls_runtime:<runtime-secret>@localhost:5432/lab_txn
```

### 3.4 Run Migrations

Run migrations separately with the schema-owner identity. Do not put this URL in the FastAPI service environment:

```bash
cd /opt/lab-receipt-system/backend
source venv/bin/activate
DATABASE_URL='postgresql+psycopg://bls_migrator:<migrator-secret>@localhost:5432/lab_txn' alembic -c alembic.ini upgrade head
```

### 3.5 Archive Scanning and Encryption (Bare Metal)

Before enabling administrative-order uploads, provide a private ClamAV 1.5.5-or-newer daemon reachable only over localhost or a trusted internal interface. Configure the backend with CLAMAV_HOST, CLAMAV_PORT, MALWARE_SCAN_REQUIRED=true, MALWARE_SCAN_TIMEOUT_SECONDS=10 and MALWARE_SCAN_MAX_SIGNATURE_AGE_HOURS=72. Keep the signature database fresh; stale signatures block uploads.

Configure ADMIN_ORDER_ENCRYPTION_KEYS as a JSON keyring containing base64-encoded 32-byte keys and ADMIN_ORDER_ENCRYPTION_ACTIVE_KEY_ID as the active key ID. Inject these values from Vault or an approved secret manager into the backend service environment; do not put key material in Git or the database. Production startup rejects missing scanner or encryption configuration. See [ClamAV operations](docs/CLAMAV_OPERATIONS.md) and [archive encryption](docs/ADMIN_ORDER_ENCRYPTION.md).

### 3.6 Create Storage Directory

```bash
mkdir -p /opt/lab-receipt-system/backend/storage
sudo chown -R $USER:$USER /opt/lab-receipt-system/backend/storage
```

---

## 4. Nginx Reverse Proxy with SSL

This section applies to both Docker and bare-metal deployments. The proxy sits in front of the FastAPI backend (port 8000) and serves the built frontend static files.

### 4.1 Nginx Configuration

Create `/etc/nginx/sites-available/lab`:

```nginx
server {
    listen 80;
    server_name lab.yourdomain.com;
    return 301 https://$server_name$request_uri;
}

server {
    listen 443 ssl http2;
    server_name lab.yourdomain.com;

    # SSL — replace with your cert paths or use certbot (Section 4.2)
    ssl_certificate     /etc/letsencrypt/live/lab.yourdomain.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/lab.yourdomain.com/privkey.pem;
    ssl_protocols       TLSv1.2 TLSv1.3;
    ssl_ciphers         HIGH:!aNULL:!MD5;

    # Security headers
    add_header X-Frame-Options "SAMEORIGIN" always;
    add_header X-Content-Type-Options "nosniff" always;
    add_header X-XSS-Protection "1; mode=block" always;
    add_header Strict-Transport-Security "max-age=31536000; includeSubDomains" always;

    # Frontend static files
    root /opt/lab-receipt-system/frontend/dist;
    index index.html;

    # Gzip
    gzip on;
    gzip_types text/plain text/css application/json application/javascript text/xml image/svg+xml;
    gzip_min_length 256;

    # PWA service worker — never cache
    location ~* (service-worker\.js)$ {
        add_header Cache-Control "no-store, no-cache, must-revalidate, proxy-revalidate, max-age=0";
        expires off;
        proxy_no_cache 1;
        proxy_cache_bypass 1;
    }

    # Static assets with long cache
    location /assets/ {
        expires 1y;
        add_header Cache-Control "public, immutable";
    }

    # PWA icons
    location /icons/ {
        expires 1y;
        add_header Cache-Control "public, immutable";
    }

    # SPA fallback — all non-file routes serve index.html
    location / {
        try_files $uri $uri/ /index.html;
    }

    # API reverse proxy
    location /api/ {
        proxy_pass http://127.0.0.1:8000;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_read_timeout 90s;

        # Increase body size for file uploads
        client_max_body_size 50M;
    }

    # API docs (optional — restrict in production)
    location /api/docs {
        proxy_pass http://127.0.0.1:8000/api/docs;
        proxy_set_header Host $host;
        # Uncomment to restrict docs access by IP
        # allow 10.0.0.0/8;
        # allow 192.168.0.0/16;
        # deny all;
    }

    location /api/redoc {
        proxy_pass http://127.0.0.1:8000/api/redoc;
        proxy_set_header Host $host;
    }

    # Health check (internal)
    location /api/health {
        proxy_pass http://127.0.0.1:8000/api/health;
        proxy_set_header Host $host;
        access_log off;
    }

    # Storage files served by backend (do not serve directly from disk)
    location /storage/ {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
    }
}
```

Enable the site:

```bash
sudo ln -sf /etc/nginx/sites-available/lab /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl reload nginx
```

### 4.2 SSL with Let's Encrypt

```bash
sudo certbot --nginx -d lab.yourdomain.com --non-interactive --agree-tos -m admin@yourdomain.com
```

Auto-renewal is enabled by default. Test it:

```bash
sudo certbot renew --dry-run
```

---

## 5. Environment Configuration

Create an environment file that will be used by the systemd services (see Section 7).

```bash
sudo mkdir -p /etc/lab-system
sudo cp /opt/lab-receipt-system/backend/.env /etc/lab-system/env
sudo chmod 600 /etc/lab-system/env
```

The FastAPI service environment must contain only the runtime database URL and application settings. Do not copy the database bootstrap or migration secrets into the backend service environment.

| Variable | Description | Example |
|---|---|---|
| `SECRET_KEY` | JWT signing key (generate with `secrets.token_hex(32)`) | protected 64-hex value |
| `DATABASE_URL` | Limited application connection | `postgresql+psycopg://bls_runtime:…@localhost:5432/lab_txn` |
| `REDIS_URL` | Authenticated private Valkey connection (required in production) | `redis://default:…@valkey:6379/0` |
| `CLAMAV_HOST` / `CLAMAV_PORT` | Internal ClamAV scanner endpoint | `clamav` / `3310` |
| `MALWARE_SCAN_REQUIRED` | Must be `true` in production | `true` |
| `MALWARE_SCAN_TIMEOUT_SECONDS` | Scanner request timeout | `10` |
| `MALWARE_SCAN_MAX_SIGNATURE_AGE_HOURS` | Maximum signature database age | `72` |
| `ADMIN_ORDER_ENCRYPTION_KEYS` | JSON keyring of key IDs to base64 32-byte AES keys | Vault-injected JSON object |
| `ADMIN_ORDER_ENCRYPTION_ACTIVE_KEY_ID` | Key ID used for new uploads; old keys remain for decryption | `v1` |
| `ALLOWED_ORIGINS` | Comma-separated allowed CORS origins | `https://lab.yourdomain.com` |
| `DEBUG` | Must be `false` in production | `false` |
| `LOG_LEVEL` | `INFO` or `WARNING` | `INFO` |
| `STORAGE_ROOT` | Path to uploaded files directory | `storage` |

The one-shot migration environment alone receives `DATABASE_URL=postgresql+psycopg://bls_migrator:…@…/lab_txn`. The PostgreSQL bootstrap secret is restricted to the database initialization/operator environment.

---

## 6. Database Setup & Migrations

### 6.1 PostgreSQL Tuning (Production)

Edit `/etc/postgresql/14/main/postgresql.conf`:

```ini
listen_addresses = 'localhost'
max_connections = 100
shared_buffers = 256MB          # ~25% of RAM
effective_cache_size = 768MB    # ~50% of RAM
work_mem = 8MB
maintenance_work_mem = 64MB
wal_level = replica
max_wal_size = 1GB
min_wal_size = 256MB
random_page_cost = 1.1          # SSD optimization
```

Restart:

```bash
sudo systemctl restart postgresql
```

### 6.2 Apply Database Migrations

Production and staging must use Alembic migrations; `Base.metadata.create_all()` is disabled in these environments. Run migrations once from a designated operator shell after a verified backup, never from every application replica.

```bash
cd /opt/lab-receipt-system/backend
source venv/bin/activate
alembic -c alembic.ini upgrade head
alembic -c alembic.ini current
alembic -c alembic.ini check
```

### 6.3 Create the Initial Administrator

Use the one-time audited bootstrap CLI described in section 2.5. Do not call undocumented `create_user` functions or insert plaintext credentials into scripts. The bootstrap command refuses to run if any administrator already exists.

---

## 7. Systemd Services

### 7.1 Backend Service

Create `/etc/systemd/system/lab-backend.service`:

```ini
[Unit]
Description=Lab Receipt System — FastAPI Backend
After=network.target postgresql.service
Requires=postgresql.service

[Service]
Type=simple
User=www-data
Group=www-data
WorkingDirectory=/opt/lab-receipt-system/backend
EnvironmentFile=/etc/lab-system/env
ExecStart=/opt/lab-receipt-system/backend/venv/bin/uvicorn app.main:app \
    --host 127.0.0.1 \
    --port 8000 \
    --workers 4 \
    --log-level info
ExecReload=/bin/kill -s HUP $MAINPID
KillMode=process
Restart=always
RestartSec=10

# Security hardening
ProtectHome=true
ProtectSystem=full
PrivateTmp=true
NoNewPrivileges=true
ReadWritePaths=/opt/lab-receipt-system/backend/storage

[Install]
WantedBy=multi-user.target
```

### 7.2 Enable and Start

```bash
sudo systemctl daemon-reload
sudo systemctl enable lab-backend
sudo systemctl start lab-backend
sudo systemctl status lab-backend
```

### 7.3 Useful Service Commands

```bash
sudo journalctl -u lab-backend -f          # tail logs
sudo systemctl restart lab-backend         # restart
sudo systemctl reload lab-backend          # graceful reload
```

---

## 8. Firewall & Security Hardening

### 8.1 UFW (Uncomplicated Firewall)

```bash
sudo ufw default deny incoming
sudo ufw default allow outgoing
sudo ufw allow ssh                 # port 22
sudo ufw allow http                # port 80
sudo ufw allow https               # port 443
sudo ufw --force enable
sudo ufw status verbose
```

### 8.2 Fail2ban

```bash
sudo apt install -y fail2ban
sudo systemctl enable --now fail2ban
```

Create `/etc/fail2ban/jail.local`:

```ini
[DEFAULT]
bantime = 3600
findtime = 600
maxretry = 5

[sshd]
enabled = true

[lab-backend]
enabled = true
port = http,https
filter = lab-backend
logpath = /var/log/syslog
maxretry = 10
```

### 8.3 Automatic Security Updates

```bash
sudo apt install -y unattended-upgrades
sudo dpkg-reconfigure unattended-upgrades
```

### 8.4 Disable Root Login & Password Auth (SSH)

Edit `/etc/ssh/sshd_config`:

```ini
PermitRootLogin no
PasswordAuthentication no
PubkeyAuthentication yes
```

Restart SSH:

```bash
sudo systemctl restart sshd
```

---

## 9. Backup & Restore

### 9.1 Database Backup Script

Create `/usr/local/bin/backup-lab.sh`:

```bash
#!/usr/bin/env bash
set -euo pipefail

TIMESTAMP=$(date +%Y%m%d_%H%M%S)
BACKUP_DIR="/var/backups/lab-system"
DB_NAME="lab_txn"
DB_USER="lab_user"
RETENTION_DAYS=30

mkdir -p "$BACKUP_DIR"

# Dump database
pg_dump -U "$DB_USER" "$DB_NAME" | gzip > "$BACKUP_DIR/db_${TIMESTAMP}.sql.gz"

# Backup uploaded files
tar czf "$BACKUP_DIR/storage_${TIMESTAMP}.tar.gz" -C /opt/lab-receipt-system/backend storage

# Remove backups older than retention period
find "$BACKUP_DIR" -name "db_*.sql.gz" -mtime +$RETENTION_DAYS -delete
find "$BACKUP_DIR" -name "storage_*.tar.gz" -mtime +$RETENTION_DAYS -delete

echo "Backup completed: ${BACKUP_DIR}/db_${TIMESTAMP}.sql.gz"
```

Make it executable and add a cron job:

```bash
sudo chmod +x /usr/local/bin/backup-lab.sh
sudo crontab -e
```

Add:

```cron
0 3 * * * /usr/local/bin/backup-lab.sh
```

### 9.2 Restore

```bash
# Database
gunzip -c /var/backups/lab-system/db_20250101_030000.sql.gz | psql -U lab_user -d lab_txn

# Files
sudo tar xzf /var/backups/lab-system/storage_20250101_030000.tar.gz -C /opt/lab-receipt-system/backend
```

### 9.3 Offsite Backup (Optional)

Install `rclone` and copy backups to S3 or another provider:

```bash
sudo apt install -y rclone
rclone config  # interactive setup
```

Add to crontab:

```cron
30 3 * * * rclone copy /var/backups/lab-system remote:lab-backups/
```

---

## 10. Logging & Monitoring

### 10.1 Log Rotation

Create `/etc/logrotate.d/lab-system`:

```
/var/log/lab-system/*.log {
    daily
    rotate 30
    compress
    delaycompress
    missingok
    notifempty
    copytruncate
}
```

### 10.2 Prometheus Node Exporter (Optional)

```bash
sudo apt install -y prometheus-node-exporter
sudo systemctl enable --now prometheus-node-exporter
```

### 10.3 Application Health Check

The backend exposes `GET /api/health`. Monitor with any external uptime service.

---

## Database role migration for existing data

**Do not remove or recreate the PostgreSQL volume.** PostgreSQL's `/docker-entrypoint-initdb.d` scripts are skipped for an already initialized data directory. A pre-existing installation therefore will not automatically gain `bls_migrator` and `bls_runtime`.

Before switching an existing installation:
1. Stop application writes using the currently approved maintenance procedure.
2. Take a full PostgreSQL backup and a separate copy of the attachment/storage volume; encrypt both and verify checksums.
3. Restore the backup into an isolated, sanitized rehearsal database. Do not rehearse on the live database.
4. Inspect owners of the database, schema, tables, sequences, views and functions. Plan a reviewed ownership transfer to `bls_migrator`; do not assume changing the database owner changes ownership of existing tables.
5. Create `bls_migrator` and `bls_runtime` with independent secrets. Assign the database and application schema to `bls_migrator`. Grant the runtime role only the required DML rights on ordinary application tables and `SELECT, INSERT` on `sample_custody_events`.
6. Run the new Alembic migration as `bls_migrator`; connect the application as `bls_runtime`. Confirm the app can register/read/update ordinary specimen records and can append/read custody events, while UPDATE, DELETE and TRUNCATE against custody events fail with PostgreSQL permission errors.
7. Validate application startup, migration status, attachment access, audit history and restore. Only then schedule the reviewed production cutover with a rollback/restore plan.

The migration rehearsal must preserve all existing specimen IDs, receipts, audit records and attachment bytes. Never invent individual specimens from aggregate historical transaction counts. If ownership or permission checks are unclear, stop and involve the database owner; do not use `docker compose down -v`, `DROP DATABASE`, or `TRUNCATE` as a workaround.

---

## 11. Updating

### 11.1 Bare-Metal Update

```bash
cd /opt/lab-receipt-system
sudo -u www-data git pull origin main

# Backend
cd backend
source venv/bin/activate
pip install --no-cache-dir -r requirements.txt
alembic upgrade head
sudo systemctl restart lab-backend

# Frontend
cd ../frontend
npm ci
npm run build
sudo systemctl reload nginx
```

### 11.2 Docker Update

```bash
cd /opt/lab-receipt-system
git pull origin main
docker compose -f docker-compose.prod.yml build --no-cache
docker compose -f docker-compose.prod.yml up -d --force-recreate
docker image prune -f
```

---

## 12. Troubleshooting

| Symptom | Likely Cause | Fix |
|---|---|---|
| `502 Bad Gateway` | Backend not running | `sudo systemctl status lab-backend` or `docker compose -f docker-compose.prod.yml ps` |
| `Connection refused` (DB) | PostgreSQL not started or wrong credentials | Check `DATABASE_URL` and `sudo systemctl status postgresql` |
| CORS errors in browser | `ALLOWED_ORIGINS` missing the domain | Update `.env` and restart backend |
| `413 Request Entity Too Large` | Nginx `client_max_body_size` too small | Increase in nginx config |
| Frontend shows blank page | Build output mismatch or SPA fallback missing | Verify `try_files $uri $uri/ /index.html;` in nginx |
| PWA not installing | Missing service worker or HTTPS required | Ensure HTTPS and check `manifest.json` is served |
| Slow queries | Missing DB indexes | Run `ANALYZE;` in PostgreSQL and check slow query log |
| `permission denied` on storage | Wrong owner on storage directory | `sudo chown -R www-data:www-data storage/` |

---

## Architecture Overview

### Docker Production

```
                         Internet
                            |
                         [UFW: 80, 443]
                            |
                    [frontend:80 (nginx)]
                      /              \
            serves static files    proxies /api/
          (Vue SPA from build)   → http://backend:8000
                                       |
                                   [FastAPI]
                                  (uvicorn x4)
                                       |
                                   [PostgreSQL]
                                 (port 5432)
```

### Bare-Metal Production

```
                         Internet
                            |
                         [UFW: 80, 443]
                            |
                       [Nginx (SSL termination)]
                         /        \
                        /          \
            /opt/lab-receipt/    127.0.0.1:8000
            frontend/dist/     [uvicorn x 4 workers]
           (static files)           |
                                [PostgreSQL]
                              (localhost:5432)
```

---

## Port Reference

| Port | Service | Bound To | Purpose |
|---|---|---|---|
| 22 | SSH | 0.0.0.0 | Secure shell access |
| 80 | Nginx (frontend container) | 0.0.0.0 | HTTP frontend + API proxy |
| 443 | Nginx (host, bare-metal) | 0.0.0.0 | HTTPS (production traffic) |
| 5432 | PostgreSQL | 127.0.0.1 (container) | Database (not exposed) |
| 8000 | uvicorn | container internal | FastAPI backend (not exposed) |
| 9100 | node_exporter | 127.0.0.1 | Metrics (optional) |


## 13. BLS-Track two-site availability and disaster recovery

The approved target is one central production site and one physically separate standby site, both hosted within Iraqi jurisdiction unless the competent authority explicitly approves otherwise.

### Database topology

- Use one writable PostgreSQL primary at a time.
- Use PostgreSQL physical streaming replication to a standby. For an inter-site link, asynchronous replication is normally the availability-preserving starting point; monitor replay lag and explicitly accept that failover may lose transactions not yet replicated.
- Do not run two independently writable databases and do not treat the offline specimen queue as database replication.
- Promote the standby only through a controlled failover procedure with fencing of the old primary to prevent split-brain writes.
- Keep independent encrypted base backups and WAL archives. Replication is not a backup: accidental deletion or logical corruption can replicate.
- Keep encryption keys separate from the backup storage and restrict access to named administrators.

### Initial service objectives (proposed, not yet measured)

| Measure | Initial target |
|---|---:|
| RPO for a declared site disaster | 5 minutes maximum, subject to measured replication lag |
| RTO for central-site failover | 2 hours |
| Backup restore exercise | Monthly |
| Full failover exercise | Quarterly |
| Replication lag alert | 60 seconds |
| Backup age alert | 24 hours |

These are engineering targets, not current guarantees. The authority must approve them after measuring WAN reliability, storage, and staffing. If replication lag exceeds the approved RPO, the dashboard must show degraded protection and the operator must not claim zero data loss.

### Controlled deployment and failover

1. Confirm the latest backup and WAL archive are complete and verified.
2. Confirm replication health and standby replay lag.
3. Apply schema migrations once on the designated primary before rolling out application nodes.
4. Keep standby application nodes in a non-writable/standby state until failover is declared.
5. During failover, fence the old primary, promote the standby, verify database identity and schema version, then direct application traffic to the new primary.
6. Rebuild the former primary as a replica; never reconnect it as an independent writer.
7. Record approvals, timestamps, operators, data-loss estimate, and post-failover reconciliation in the audit record.

No automatic failover is enabled by this repository alone. It requires infrastructure-level fencing, monitoring, replication, secure networking and rehearsed operator procedures.
