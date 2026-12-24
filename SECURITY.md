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
- **Attachments:** SHA-256 integrity/deduplication is not encryption.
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

## Production Deployment Checklist

- [ ] Create the first administrator once through the audited bootstrap CLI; no shared default credentials are supported.
- [ ] Implement and enforce MFA for all privileged accounts (not yet implemented; production blocker).
- [ ] Set a strong `SECRET_KEY` in the protected production environment.
- [ ] Restrict CORS origins to specific domains
- [ ] Enable HTTPS (reverse proxy: nginx/caddy)
- [ ] Configure three independent database identities and prove the FastAPI role is not a superuser or schema owner.
- [ ] Confirm runtime role cannot UPDATE, DELETE or TRUNCATE specimen custody events.
- [ ] Deploy encrypted PostgreSQL full backups and continuous WAL archiving to a separate site.
- [ ] Complete an isolated restore drill and prove approved RPO/RTO before enabling production writes.
- [ ] Do not set `AUTO_BACKUP_ENABLED=true` until a real backup agent is deployed and restore-verified.
- [ ] Set log level to `WARNING` in production and verify that credentials/tokens/health data never enter logs.
- [ ] Start production with the `malware-scan` profile; verify ClamAV engine >=1.5.5 and signature database age <=72 hours.
- [ ] Inject a valid AES-256-GCM keyring from Vault/secret storage; never commit key material.
- [ ] Back up the keyring separately from encrypted files/database and perform a decryption restore drill.
- [ ] Retain old key IDs during rotation; do not remove a key until every file encrypted under it has been re-encrypted and verified.
- [ ] Regular security audits
