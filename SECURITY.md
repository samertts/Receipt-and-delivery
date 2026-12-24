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
- **Attachments:** SHA-256 integrity/deduplication is not encryption.
- **Backups:** The production Compose stack does not provision a PostgreSQL backup agent; a verified restore is required before any production use.

## API Security

- CORS: Configurable allowed origins (default: localhost)
- All endpoints except `/auth/login` and `/health` require JWT
- Input validation via Pydantic schemas
- SQL injection prevented via parameterized queries / ORM

## Reporting Vulnerabilities

For security issues, contact the system administrator immediately.
Do not disclose vulnerabilities publicly until they are resolved.

## Production Deployment Checklist

- [ ] Create the first administrator once through the audited bootstrap CLI; no shared default credentials are supported.
- [ ] Implement and enforce MFA for all privileged accounts (not yet implemented; production blocker).
- [ ] Set a strong `SECRET_KEY` in the protected production environment.
- [ ] Restrict CORS origins to specific domains
- [ ] Enable HTTPS (reverse proxy: nginx/caddy)
- [ ] Configure proper database credentials
- [ ] Deploy encrypted PostgreSQL full backups and continuous WAL archiving to a separate site.
- [ ] Complete an isolated restore drill and prove approved RPO/RTO before enabling production writes.
- [ ] Do not set `AUTO_BACKUP_ENABLED=true` until a real backup agent is deployed and restore-verified.
- [ ] Set log level to `WARNING` in production and verify that credentials/tokens/health data never enter logs.
- [ ] Regular security audits
