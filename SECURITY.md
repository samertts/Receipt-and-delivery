# Security Policy - نظام إدارة الاستلام المختبري

## Authentication

- Passwords hashed with **bcrypt** (12 salt rounds)
- JWT tokens with **HS256** algorithm, configurable expiry (default: 120 min)
- Refresh tokens supported (default: 7 days)
- Rate limiting: 5 login attempts per minute per IP

## Password Policy

- Minimum 8 characters
- Requires: uppercase, lowercase, digit, special character
- Maximum 128 characters

## Authorization (RBAC)

| Role | Permissions |
|------|------------|
| Admin | Full system access |
| Supervisor | CRUD transactions, view users, manage orgs |
| User | View and create transactions |
| Auditor | View dashboard and audit logs |

## Data Protection

- **SQLite (legacy desktop):** WAL mode and foreign keys; full at-rest encryption of the database and attachments is not implemented. Do not use with live patient/specimen data.
- **PostgreSQL:** Connection pooling; production TLS and private-network restrictions are mandatory.
- **Database identities:** `lab_user` is a bootstrap/operator identity only; `bls_migrator` owns the schema and runs Alembic; `bls_runtime` is a non-owner, non-superuser application role. FastAPI must never receive the bootstrap or migrator password.
- **Custody history:** `bls_runtime` receives `SELECT, INSERT` only on `sample_custody_events`; it has no `UPDATE`, `DELETE`, `TRUNCATE`, `TRIGGER` or ownership rights there. PostgreSQL triggers separately reject row mutation and truncation. Both privilege and trigger layers are checked in CI.
- **Distributed API rate limiting:** Valkey is the shared store; one Lua script performs the sliding-window count and insert atomically. Production requires an authenticated `REDIS_URL`, checks Valkey during startup, and returns HTTP 503 if the shared store fails after startup. It never silently downgrades to per-process memory.
- **General attachments:** SHA-256 integrity/deduplication is not encryption; do not infer at-rest encryption for legacy attachment stores.
- **Administrative-order archive:** PDF/JPEG/PNG payloads are scanned through internal ClamAV before persistence and encrypted at rest with AES-256-GCM. Production/staging upload requires a dedicated 32-byte `ARCHIVE_ENCRYPTION_KEY` and healthy ClamAV. Scanner outages fail closed. The archive key must be stored and backed up separately from database and file backups; losing it makes documents unrecoverable.
- **Backups:** The production Compose stack does not provision a PostgreSQL backup agent; a verified restore is required before any production use.

## API Security

- CORS: Configurable allowed origins (default: localhost)
- All endpoints except `/auth/login` and `/health` require JWT
- Input validation via Pydantic schemas
- SQL injection prevented via parameterized queries / ORM

## Reporting Vulnerabilities

Do not publish exploit details, patient data, specimen identifiers, national IDs, clinical results, signed administrative orders, credentials, tokens, or production logs in public GitHub issues.

Use GitHub's **Report a vulnerability** flow under the repository's Security tab when private vulnerability reporting is available. If that option is unavailable, contact the repository maintainer privately through the maintainer's GitHub profile and request a private disclosure channel before sharing technical details.

Include the affected commit/release, component and deployment mode, reproduction steps using synthetic/de-identified data only, expected and observed impact, and any suggested mitigation. Do not test against production health facilities or real patient data without explicit institutional authorization.

Security fixes are developed on isolated branches and reviewed before merge. Production release requires passing CI, dependency/security scans, and manual review. Open draft branches and draft pull requests are not production-supported releases.

## Production Deployment Checklist

- [ ] Create the first administrator once through the audited bootstrap CLI; no shared default credentials are supported.
- [ ] Implement and enforce MFA for all privileged accounts (not yet implemented; production blocker).
- [ ] Set a strong `SECRET_KEY` in the protected production environment.
- [ ] Generate `ARCHIVE_ENCRYPTION_KEY` offline, store it in a secret manager, and test separate key backup/recovery.
- [ ] Deploy the internal ClamAV service with current signatures, health monitoring and resource limits; keep port 3310 private.
- [ ] Verify no legacy plaintext administrative-order files remain, or complete the reviewed re-encryption migration before production downloads are enabled.
- [ ] Restrict CORS origins to specific domains
- [ ] Enable HTTPS (reverse proxy: nginx/caddy)
- [ ] Configure three independent database identities and prove the FastAPI role is not a superuser or schema owner.
- [ ] Confirm runtime role cannot UPDATE, DELETE or TRUNCATE specimen custody events.
- [ ] Deploy encrypted PostgreSQL full backups and continuous WAL archiving to a separate site.
- [ ] Complete an isolated restore drill and prove approved RPO/RTO before enabling production writes.
- [ ] Do not set `AUTO_BACKUP_ENABLED=true` until a real backup agent is deployed and restore-verified.
- [ ] Set log level to `WARNING` in production and verify that credentials/tokens/health data never enter logs.
- [ ] Regular security audits
