# BLS-Track Current Release Status and Production Blockers
# الحالة الفعلية لإصدار BLS-Track وموانع الإنتاج

**Date:** 2026-12-24  
**Applies to:** `feature/bls-track-specimen-v2` and the BLS-Track web/API product  
**Purpose:** authoritative status clarification; this is not a production certificate.

## 1. Scope distinction

The repository contains two related but distinct product tracks:

1. **Legacy LabReceiptSystem:** a PySide6/SQLite desktop application for receipt/transaction records. Historical documents and the `v1.1.0` release describe this product.
2. **BLS-Track:** the newer Vue PWA + FastAPI + PostgreSQL system for individual laboratory specimen registration, shipment, custody and receipt workflows.

Historical `PRODUCTION_CERTIFICATION.md`, `DEPLOYMENT_VALIDATION.md`, `PILOT_REPORT.md` and `OPERATIONAL_ACCEPTANCE_REPORT.md` certify or describe the legacy v1.1.0 desktop scope and its simulated/automated tests. They do **not** certify BLS-Track, the new API, its MFA, its offline specimen queue, national-scale capacity or the two-site deployment.

The legacy public Windows installers have a separate security/distribution issue documented in Issue #24. Do not use those historical installers with real patient or specimen data until the vulnerable releases are contained and a safe replacement/migration path is approved.

## 2. BLS-Track implemented on the development branch

The following items exist in source code on the development branch. Their presence is not by itself production acceptance:

- Individual specimen registration, shipment manifests and custody event workflows.
- Organization hierarchy and organization-scoped workflows, subject to full cross-organization authorization/IDOR acceptance.
- Versioned draft form templates for PHC and newborn screening; they remain unapproved drafts.
- Barcode/QR identifiers designed not to embed direct patient identifiers.
- Encrypted IndexedDB queue for specimen registration only. Shipment dispatch, receipt and form submission remain online-only.
- Append-only PostgreSQL custody event protection using database privileges and mutation-rejection triggers.
- Separate PostgreSQL migrator and runtime roles; runtime may append custody events but must not rewrite/delete/truncate custody history.
- TOTP MFA enrollment and login challenge, AES-256-GCM encrypted TOTP secrets, one-time hashed recovery codes, replay protection, lockout controls and privileged-role enforcement in production/staging configuration.
- A separate development branch contains a two-person administrative MFA recovery API, its forward-only request-table migration, re-authentication, audit events, session revocation and manual notification-outcome recording. This is not yet part of the BLS integration branch or production-approved.
- User token-version session revocation across authenticated requests and refresh.
- Shared login rate limiting backed by PostgreSQL and shared general API rate limiting backed by authenticated Valkey/Redis protocol. Production fails closed when the shared API limiter is unavailable.
- Docker Compose network segmentation: PostgreSQL/Valkey/migration service on the internal data network; Nginx/frontend on the application network; backend attached to both.
- CI integration coverage for PostgreSQL role separation, append-only custody history, real Valkey concurrency and Compose network assertions.

## 3. Explicitly not implemented or not accepted

| Area | Current state | Production evidence still required |
|---|---|---|
| MFA administrative recovery | Two-person API implemented in Draft PR #49; not merged or accepted. See [implementation status](security/MFA_ADMIN_RECOVERY_IMPLEMENTATION.md). | Exact-head CI, independent security review, three-person recovery drill, approved target-notification channel and distributed endpoint rate limits |
| MFA key lifecycle | Dedicated key required; staged rotation procedure is documented, but operational key escrow/recovery drill is not evidenced | Test rotation and recovery with independent escrow custodians; record evidence |
| MFA security acceptance | TOTP implemented in development | Exact-head CI, concurrency, threat review and field recovery drill |
| Tenant/facility isolation | Organization-subtree checks exist; full national tenant isolation not certified | Negative IDOR tests for all APIs, exports, attachments, jobs, sync and WebSockets |
| Trusted proxy boundary | Compose has a forwarded-IP allowlist setting, but real ingress trust chain is not approved | Sanitize inbound forwarding headers, narrow trusted proxy CIDRs, test spoofed headers |
| Valkey HA | Single private Valkey node in Compose | Persistence/restart test and redundant topology for site failover |
| Offline operations | Specimen registration queue only | Device binding, revocation/quarantine behavior and field tests; custody transfer remains online-only |
| Desktop parity/encryption | PySide6/SQLite client is legacy; not BLS specimen workflow parity and local DB/attachments are not fully encrypted | Explicitly exclude from BLS production or implement full encryption and validated BLS parity |
| PostgreSQL DR | Architecture documented; no operational secondary site/replication evidence | Provision separate site, WAL/backup, fencing, restore and failover drills |
| Automated backups | Compose sets auto-backup off; no production backup agent is installed | Encrypted backup service, immutable copy, monitored WAL archive and verified restore |
| Clinical forms | PHC/NBS/DBS templates are draft | Written approval by laboratory/public-health owners and versioned release |
| Field acceptance | No evidence of live device/label/network/power testing | Synthetic pilot at selected PHC, sector and receiving laboratory; signed acceptance |
| National scale | Architecture supports configurable hierarchy; no national-scale proof | Load tests with realistic facility/staff/specimen volumes and p95/p99 targets |
| Cloudflare | Deployment profile is documentation only | Approved zone/domain, data-governance review, staging Tunnel/Pages and outage tests |
| RPO/RTO | Proposed RPO <= 5 minutes and RTO <= 2 hours; neither approved nor measured | Service owner approval and witnessed backup/restore/failover exercise; see `docs/security/BACKUP_AND_RECOVERY_GUIDE.md` |

## 4. CI status rules

CI evidence must always be reported against the exact commit SHA. A green run on an earlier commit does not certify a later branch head. A successful backend/frontend job does not replace the final quality gate. A successful CI run does not certify production infrastructure, clinical forms, security operations or field acceptance.

For the corrected MFA recovery-rotation tests, commit `c1ad958dcd47405c3f4b0f3f97c3c379126d9430` corrected the tests to use the fresh session returned after MFA enrollment. Workflow `51585785456` completed backend, frontend, lint, test and container/Compose jobs successfully; its final quality job was still running at the time of the recorded check. Subsequent documentation-only commits changed the branch head, so a new exact-head run is required before any release decision.

## 5. Release policy

- Keep PR #23 in Draft until code, security and quality gates are complete.
- Keep the Ministry expansion and Cloudflare architecture proposal separate from BLS code release certification.
- Do not merge to `main`, tag a production release, or deploy real data on the strength of historical v1.1.0 reports.
- Do not run migrations on a live database without a verified restorable backup and a rehearsed change plan.
- Use synthetic data in CI and development.
- Do not declare offline shipment dispatch/receipt; only specimen registration is currently queued offline.
- Do not expose PostgreSQL, Valkey, migration service or administrative interfaces to the public Internet.
- Do not route sensitive health data through third-party edge services without the Iraqi data controller's documented approval.

## 6. Immediate priority order

1. Obtain a final green CI result on the exact feature-branch head.
2. Close authorization/IDOR and trusted-proxy gaps; complete exact-head CI, security review, distributed MFA endpoint limits and field recovery drills for the isolated two-person MFA recovery implementation.
3. Contain the legacy installer credential issue and publish a safe, data-preserving replacement path.
4. Provision and test the primary and secondary Iraqi hosting sites, backups, WAL archive, restore and failover.
5. Obtain formal PHC/NBS/DBS form approvals and field acceptance.
6. Run measured performance and resilience tests on representative Directorate infrastructure.
7. Only then submit a production cutover decision for approval by the responsible Ministry/Directorate owner.

**Decision:** BLS-Track is an active development/pilot candidate. It is not currently certified for production patient/specimen data or national Ministry-wide deployment.
