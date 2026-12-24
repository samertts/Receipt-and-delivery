# Deployment Guide — superseded

This file contains legacy deployment instructions and is retained only as a pointer for existing bookmarks.

**Do not use its former production commands, single-database-role setup, or default administrator credentials.** They are obsolete and conflict with the current security model.

Use the maintained deployment instructions instead:

- [DEPLOYMENT.md](DEPLOYMENT.md) — current production architecture, separated PostgreSQL identities, one-time administrator bootstrap, backups, TLS, controlled migrations, ClamAV and encryption-key requirements.
- [docs/CLAMAV_OPERATIONS.md](docs/CLAMAV_OPERATIONS.md) — mandatory production malware-scanner profile, signature freshness, network isolation, and failure behavior.
- [docs/ADMIN_ORDER_ENCRYPTION.md](docs/ADMIN_ORDER_ENCRYPTION.md) — AES-256-GCM storage format, keyring, backups and key rotation.
- [SECURITY.md](SECURITY.md) — security policy and production blockers.

There are no supported shared default administrator credentials. The web deployment uses the one-time audited bootstrap CLI documented in DEPLOYMENT.md.
