# BLS-Track — Operational Architecture and Release Controls

## 1. Scope

BLS-Track records the identity, location, handling, handover and receipt of physical laboratory specimens. It is not a LIMS and does not replace laboratory analysis, result validation or clinical reporting.

The application must not be used with production patient data until the release gates in this document have passed and the Directorate of Health Babylon has approved the pilot.

## 2. Target hosting topology

- **Primary:** centrally managed application and PostgreSQL service inside the Directorate of Health Babylon's approved data-centre environment.
- **Secondary:** a separately powered, separately connected recovery site under the same Iraqi public-sector data-governance authority.
- **LAN:** facilities reach the primary service over the Directorate's private network even when the public Internet is unavailable.
- **Internet:** remote authorized facilities use TLS through the approved government gateway or VPN. PostgreSQL is never exposed directly to the Internet.
- **Local offline:** the PWA can queue specimen-registration requests in encrypted browser storage. A queued request is not a centrally confirmed specimen until the server acknowledges synchronization.
- **Sector-local server:** optional future capability, enabled only where a field connectivity study demonstrates need. It is not represented as implemented by the current PWA queue.

Shipment dispatch and receipt confirmations remain online-only in this release. This prevents an offline device from asserting custody transfer against stale central state. A later offline custody-event workflow must use signed, append-only events, unique event IDs, conflict review and reconciliation tests before activation.

## 3. Recovery design

Use PostgreSQL physical streaming replication or a supported managed equivalent between the primary and secondary sites. Start with asynchronous replication; synchronous commit is a later decision only after measuring inter-site latency and availability. Never enable automatic promotion without fencing the old primary and a tested split-brain prevention procedure.

Provisional service objectives for the pilot:

| Measure | Target | Evidence required |
|---|---:|---|
| Recovery point objective (RPO) | <= 5 minutes | measured WAL/archive lag during failure exercise |
| Recovery time objective (RTO) | Pending formal approval | timed failover against the approved target; no numeric target is currently adopted or verified |
| Backup freshness | <= 24 hours for full backup, continuous WAL archive | automated backup and archive monitoring |
| Restore exercise | monthly | successful isolated restore report |
| Primary availability | 99.9% monthly target | monitored service-level report; not yet achieved or certified |

These are acceptance targets, not current service guarantees. The Directorate must approve final RPO/RTO based on its network, power and staffing capability.

**RTO decision status:** the earlier illustrative values of 60 minutes and 2 hours are both superseded. No numeric RTO is currently adopted, approved or measured. The Directorate service owner must formally approve one RTO after the primary/secondary topology and network capacity are established; production acceptance remains blocked until a timed recovery exercise proves that target.

### Backup policy

1. Daily encrypted full database backup.
2. Continuous WAL archiving to the secondary site.
3. Retain at least 30 daily recovery points and 12 monthly recovery points, subject to the approved Iraqi records-retention schedule.
4. Keep one immutable/offline copy separated from the production credentials and network.
5. Store encryption keys separately from backup files; restrict key access to named custodians.
6. Monitor backup completion, archive lag, storage capacity and last successful restore.
7. Perform monthly isolated restore tests and quarterly disaster-recovery exercises.
8. Never treat a successful backup job as proof of recoverability; only a verified restore counts.

### Failover sequence

1. Declare an incident and stop new writes if primary integrity is uncertain.
2. Fence or power-isolate the old primary to prevent split brain.
3. Verify the secondary's replay position and recorded RPO.
4. Promote the secondary using the approved runbook.
5. Switch the application endpoint through the approved gateway/DNS mechanism.
6. Verify database health, migrations, authentication, organization scope, specimen lookup, shipment receipt and audit-log continuity.
7. Re-enable writes only after the incident commander signs off.
8. Rebuild the former primary as a replica; never merge two writable primaries.

## 4. Offline and synchronization rules

- Every offline registration receives a cryptographically random idempotency key and device ID.
- Local queued specimen data is encrypted with a non-exportable browser key where the browser supports it.
- The queue is ordered and retries use the same payload and idempotency key.
- The server returns the existing specimen for an identical replay and rejects reuse of a key with changed content.
- A specimen whose collection-to-registration delay exceeds its configured limit is recorded in quarantine for review; it is not silently discarded.
- An offline queue is device-local. Device loss, browser-profile deletion or storage eviction can destroy unsynchronized records. Staff must synchronize before device replacement and report any lost device immediately.
- Dispatch and receipt are not confirmed offline in this release.

## 5. Security baseline

- Use TLS for every network hop outside a physically protected host boundary.
- Keep PostgreSQL on a private subnet; permit connections only from application and backup hosts.
- Enforce role permissions and organization-subtree scope on every list, detail and mutation route.
- Require MFA for privileged accounts and prohibit shared staff accounts.
- **Implementation status (development branch):** TOTP MFA is implemented for enrollment, login challenge, recovery codes and privileged-role enforcement, using encrypted secrets and token-version session revocation. It is not production-approved. Distributed MFA-specific throttling, administrative reset, bootstrap, key rotation/recovery procedures, multi-worker security testing and field acceptance remain open. WebAuthn/passkeys are not implemented.
- Use managed secrets or protected environment injection; never commit production secrets.
- Keep audit and custody events append-only. Corrections are new events with reason and actor.
- QR contains only an opaque token; Code 128 contains the specimen reference. Neither contains patient name, national ID, phone number or diagnosis.
- Apply encrypted backups, least-privilege database users, host patching and log access controls.
- Keep patient and specimen data within the approved Iraqi public-sector hosting jurisdiction unless a written legal authorization states otherwise.

## 6. Pilot sequence

1. Approve organization hierarchy, specimen types, transport limits and acceptance rules by the responsible laboratory authority.
2. Configure the primary and secondary environments and complete restore/failover exercises.
3. Create a test-only tenant and synthetic specimen records.
4. Pilot one health centre, its receiving sector and one designated laboratory.
5. Test QR and Code 128 printing on the actual label stock and scanners.
6. Simulate Internet loss, LAN loss, application restart, duplicate submissions, delayed synchronization, wrong receiver, temperature excursion, missing specimen and database failover.
7. Compare paper/electronic handover records for a controlled period.
8. Obtain written sign-off from laboratory operations, public health, IT/security and Directorate management.
9. Expand by sector only after the pilot meets all acceptance thresholds.

## 7. Release gates

A release is not production-ready until all of the following are evidenced:

- CI passes on the exact release commit.
- PostgreSQL upgrade, downgrade rehearsal and schema-drift check pass.
- Backup restore and secondary-site failover meet approved RPO/RTO.
- Organization-scope and permission tests pass, including cross-organization denial.
- Offline registration replay creates no duplicates and does not lose acknowledged records.
- Custody transitions, missing/recovered samples and quarantine decisions are auditable.
- Label scans and printing pass on actual devices.
- Laboratory owners approve the specimen catalog and each published form version.
- Load tests on Directorate reference hardware meet the agreed latency and memory budgets.
- No unresolved critical/high security finding remains; documented exceptions require written risk acceptance.

## 8. Current implementation boundary

The feature branch contains the application-level foundations and test coverage for specimen registration, shipments, custody events, organization hierarchy, form versioning, NBS/PHC draft templates, barcode/QR labels and encrypted local specimen-registration queue.

The current Vue PWA is the only client in this branch with the BLS individual-specimen workflow. The PySide6/SQLite desktop client remains the legacy receipt/transaction application and has not been shown to provide specimen-workflow parity. Its local SQLite database and attachments are not fully encrypted; ADR-003 remains under evaluation. Keep the desktop client outside production use with patient/specimen data until it is either formally excluded from the BLS production scope or receives full encryption, key recovery and a validated BLS workflow.

The secondary site, database replication, production backups, automated failover, sector-local servers and field-device acceptance tests are operational deployment work and are **not** claimed as completed by source-code changes alone.

The earlier statement that MFA is absent is superseded by the current development implementation. TOTP MFA exists on the feature branch, but must not be described as production-certified until the exact release head passes CI and the remaining security, operational and recovery gates are closed.


## 9. Container deployment safeguards

- The production Compose file binds the web container to `127.0.0.1:8080`; a trusted host reverse proxy must terminate TLS and forward the original `X-Forwarded-Proto: https`, `X-Forwarded-For` and `X-Real-IP` headers.
- Generate URL-safe secrets with `openssl rand -hex 32` for both `POSTGRES_PASSWORD` and `SECRET_KEY`; put them in the untracked `.env` file. Set `ALLOWED_ORIGINS` to the exact public HTTPS origin (scheme and host, no path).
- The backend container is not published directly to the host. PostgreSQL remains bound to localhost for controlled administration and backup.
- Production Compose forces `ENVIRONMENT=production`, `DEBUG=false`, a non-empty `SECRET_KEY` and explicit `ALLOWED_ORIGINS`. The application rejects default database credentials and insecure HTTP CORS origins in production.
- The primary node may use `RUN_MIGRATIONS=true`. A warm standby must use `RUN_MIGRATIONS=false` while its database is a read-only replica; promote and fence the database first, then apply any approved pending migration before opening writes.
- Never expose the Compose web port directly to the public Internet without the approved TLS reverse proxy and firewall rules.
- A staging-only start, after creating and reviewing `.env`, is:

```bash
docker compose -f docker-compose.prod.yml config
docker compose -f docker-compose.prod.yml up -d --build
```

This starts the single-site stack only. It does not configure the secondary site, PostgreSQL replication, backup storage, TLS proxy, DNS or failover. Do not treat it as the complete national or Directorate production deployment.


## 10. Custody history immutability

Alembic revision `f5c8e3d0b721` installs PostgreSQL triggers that reject UPDATE, DELETE and TRUNCATE against `sample_custody_events`. Corrections must be recorded as new compensating events with a reason; operators must not edit or erase historical custody evidence. The migration is PostgreSQL-specific and is covered by the PostgreSQL migration pipeline.


## 11. Offline registration and time handling

- Specimen registration uses a write-ahead local queue: the encrypted, idempotent command is committed to IndexedDB before the online API request is attempted. A lost response therefore cannot silently discard the operation key.
- Each queued command is bound to the user account that created it. Sign back in as that same account before synchronization. A different account is blocked from sending those commands; do not clear the local queue as a workaround.
- The offline queue currently supports specimen registration only. Shipment dispatch/receipt and form submission require a live server connection; do not represent those operations as offline-capable.
- The maximum collection-to-laboratory time is evaluated when the receiving organization is configured as a laboratory. It is not evaluated when a center registers the specimen or when an intermediate sector receives it.
- New specimen and shipment timestamps are normalized to UTC for storage. Date-based reports interpret user-selected dates in `Asia/Baghdad` and convert the boundaries to UTC before querying.
- Local IndexedDB encryption protects queued payloads at rest in the browser profile, but it is not a substitute for device encryption, screen locking, account controls or endpoint security. Use HTTPS for browser cryptography and synchronization.


## 12. Specimen-type acceptance policy

The catalog enforces configured transport-time and temperature limits and whether temperature must be recorded. The `acceptance_rules` JSON is retained as a versioned policy reference for the laboratory; it is **not** an executable clinical rules engine. Final accept/reject/quarantine decisions remain with an authorized laboratory professional. Do not publish a specimen type until its handling and acceptance references have been reviewed and approved by the responsible laboratory.


## 13. Quarantined specimens

A quarantined specimen cannot be dispatched to another health center or sector. It may be forwarded only to an authorized laboratory for assessment. The quarantine flag remains active through that transit and laboratory receipt; only the laboratory's recorded decision can accept or reject it. A temperature excursion at an intermediate sector must not leave the specimen permanently stranded at that sector.


## 14. Offline catalog cache

- The active specimen-type catalog and the user's authorized active organizations are cached encrypted in IndexedDB after a successful online refresh.
- The cache is bound to the same user ID, assigned organization and role as the offline queue, and expires after 24 hours. A different account or changed role/assigned organization cannot reuse it.
- If there is no fresh matching catalog cache, offline registration is blocked rather than allowing selection against unknown or stale organizations and specimen types.
- Organization hierarchy or permission changes made while a device is offline cannot be known until reconnection. The server revalidates every queued registration against current permissions before accepting it.


## 15. Missing specimen recovery

A specimen marked missing remains assigned to its last confirmed location. If found later, an authorized receiving user records the actual finding organization, reason and idempotency key through the recovery workflow. The system appends a new custody event; it does not rewrite the original missing event or shipment record.


## 16. Offline authenticated session

- After a successful online profile load, the minimal user profile and permissions are encrypted in IndexedDB for up to 24 hours so the installed PWA can reopen during an outage.
- The cached profile is a local offline-session convenience only. It is not a server credential and grants no online API access; the server revalidates the actual HttpOnly-cookie session and organization scope when queued work is synchronized.
- Explicit logout removes the offline profile but leaves queued specimen operations encrypted and bound to their original user ID. The original user must authenticate again online before those operations can synchronize.
- Use dedicated, physically controlled workstations or devices, operating-system login/lock, and explicit logout at shift handover. Do not use shared public devices for offline specimen registration.


## 17. Intermediate-sector forwarding and custody visibility

A specimen received at an intermediate sector may be prepared for dispatch and forwarded along an approved route without being marked finally accepted by a laboratory. A facility retains read access to a specimen it handled in the custody history, including a shipment declared missing at the receiving end; missing shipment events are linked to the recorded shipment endpoints without falsely claiming physical receipt. Recovery requires the operator to be authorized for the specimen's custody history and for the actual organization where it was found.


## 17. Production deployment and database migrations

Production web containers do not run schema migrations automatically. This is deliberate: a primary node and a standby node must never race to apply the same Alembic migration during simultaneous startup or failover.

For a single controlled deployment operator, after confirming a verified backup and a maintenance/change window:

1. Start or verify the PostgreSQL primary and confirm it is healthy.
2. Run the one-shot migration service: `docker compose -f docker-compose.prod.yml --profile migration run --rm migrate`.
3. Confirm the migration command completed successfully and inspect `alembic current`.
4. Start or update the application services with `docker compose -f docker-compose.prod.yml up -d backend frontend`.
5. Keep `RUN_MIGRATIONS=false` on all web and standby application nodes.
6. For a standby database, use a documented PostgreSQL replication/failover design. Do not point two writable application sites at independently writable databases and assume application-level sync will preserve custody integrity.

Never apply migrations to the only production database without a verified, restorable backup. Rehearse upgrades and rollback/forward-recovery procedures on a recent sanitized copy first.


### Private PostgreSQL replication network

The Compose database port binds to loopback by default. If a separate standby site requires physical streaming replication, set `POSTGRES_BIND_ADDRESS` to the primary site's private VPN/interface IP only after the network tunnel, host firewall, PostgreSQL `pg_hba.conf`, and a dedicated least-privilege replication account have been configured. Permit TCP 5432 only from the standby's fixed private address; never publish PostgreSQL to the public Internet. If no approved replication link is configured, leave the loopback default unchanged.


## 18. Rate-limiting deployment gate

The current development branch implements two distinct shared controls:

- **Login attempts:** an atomic PostgreSQL-backed fixed-window counter shared by API workers. Client addresses are HMAC-hashed before storage; raw IP addresses are not persisted. If the database-backed counter cannot be checked, login fails closed with HTTP 503.
- **General API requests (including MFA endpoints):** an atomic Redis-protocol sliding-window limiter backed by the private Valkey service in production Compose. A Lua script uses the Valkey server clock and an atomic sorted-set operation. Client keys are HMAC-SHA-256 pseudonymized using the shared application secret. Production requires an authenticated REDIS_URL, checks the shared store at startup, and returns HTTP 503 if the limiter becomes unavailable; it does not fall back to per-process memory.

The Valkey Compose service uses AOF persistence and is isolated on the internal data network. It is currently a single node, not a highly available multi-site service. The login limiter is database-backed and separate from the general API limiter.

Remaining acceptance work:
- Test Valkey persistence across restart and recovery from corrupted/unavailable state.
- Provision and test redundant Valkey service for site failover before multi-site production.
- Validate forwarded client IP handling at the real ingress. Do not trust client-supplied X-Forwarded-For or X-Real-IP headers; sanitize/overwrite them at the trusted proxy and narrow Uvicorn's forwarded-allowlist to the actual proxy identity.
- Test limits across multiple API replicas and during a Valkey outage.
- Retain one Uvicorn worker per container until ingress and distributed behavior are accepted.

Login counters use fixed windows (default 5 attempts per 60 seconds) and stale hashed keys are periodically cleaned. A successful CI integration test is necessary but does not replace production network, persistence, failover or security acceptance.


## 19. Automated backup status

The current Compose stack does not install or schedule a PostgreSQL backup agent. Therefore `AUTO_BACKUP_ENABLED` remains false in production examples. The documented pgBackRest/WAL-archive design is an operational target, not an implemented service. Do not set this flag to true or claim backups are active until the approved backup agent is deployed, its credentials and encryption keys are provisioned, and a restore drill has passed.


## 20. Legacy transaction data preservation

The legacy receipt/transaction tables and their records are retained. The BLS-Track specimen module does not automatically convert old aggregate `TransactionItem` quantities into individual `Specimen` records: aggregate counts do not prove the identity, collection time, custody chain, or handling history of each physical sample. Converting them into synthetic specimens would create false traceability.

The pilot begins with individually registered specimens. Historical backfill is permitted only when source records provide a verifiable per-specimen identity and custody evidence, and after a reviewed, reversible import plan has been tested on a sanitized copy. Until then, legacy records remain historical records and are not mixed into live specimen counts or chain-of-custody metrics.


## 21. MFA encryption-key rotation procedure

The application supports a bounded temporary key ring: one active MFA_ENCRYPTION_KEY plus up to two comma-separated previous keys in MFA_ENCRYPTION_KEY_PREVIOUS. New enrollment always uses the active key. Previous keys are decryption-only.

Use the exact staged procedure in BACKUP_AND_RECOVERY_GUIDE.md. The operator must:

- Verify a restorable database backup and independent key escrow before rotation.
- Upgrade all application instances to key-ring-capable code before changing active key material.
- Configure the new active key and old previous key consistently on all nodes.
- Run the read-only verification command for all stored TOTP secrets, including pending enrollments, before the explicit --apply operation.
- Re-run read-only verification after re-encryption, remove the old key from runtime configuration, and verify TOTP login on controlled accounts.
- Record the maintenance window, operator, approval, backup ID, before/after key fingerprints (never key values), number of re-encrypted credentials, and verification result in the controlled operations log.

Do not run multiple rotation jobs concurrently. This procedure is implemented in the development branch but has not yet been rehearsed on a sanitized production-like PostgreSQL copy; production acceptance remains blocked.
