# Phase 2 — Security and identity readiness plan
# المرحلة الثانية — خطة الجاهزية للأمن والهوية

**Status:** Planning only — implementation NOT started  
**Prepared:** 2026-12-25  
**Precondition:** Phase 1 core workflow must be accepted and its integration PR merged by the maintainer.  
**Scope:** BLS-Track API/PWA and the deployment boundary. Legacy desktop distribution is treated as a separate containment workstream.

> This document prepares the next phase only. It does not authorize code changes, migrations, infrastructure changes, secret rotation, release publication or production deployment. Do not start Phase 2 implementation until the Phase 1 exit criteria are formally accepted.

## 1. Phase 2 objective

Establish independently verifiable security controls for identity, organization isolation, network ingress, file handling and privileged operations without changing the Phase 1 specimen workflow semantics.

Phase 2 must not introduce a broad architecture rewrite. Keep the modular monolith, PostgreSQL-backed custody store and Vue PWA boundary unless measured evidence justifies a change.

## 2. Entry criteria

All criteria must be met before implementation starts:

- [ ] Phase 1 BLS core workflow PR is accepted and merged to the designated integration line.
- [ ] Exact-head CI is green after the final Phase 1 merge.
- [ ] Specimen registration, dispatch, receipt, exception, recovery, barcode and form workflows pass their integration tests.
- [ ] Central specimen catalogue governance fix is accepted.
- [ ] No unresolved Phase 1 data-integrity regression is open.
- [ ] The maintainer identifies the Phase 2 technical owner and reviewer.
- [ ] A synthetic-data-only security test environment is available.

## 3. Work packages and dependencies

### P2-01 — Tenant isolation / IDOR closure

**Surfaces:** all versioned API routes, specimen detail and barcode lookup, routes, shipments, recovery, laboratory decisions, form templates/submissions, reports, PDF/XLSX exports, attachments, users, notifications, WebSockets, sync endpoints, background jobs and administrative order archive.

**Required approach:**
1. Build a route inventory from FastAPI's registered route table and map each route to its permission, data scope and organization boundary.
2. Build a role × organization × resource access matrix for admin, supervisor, user and auditor.
3. For each read/write/export/download route, test same-organization allow, parent/descendant policy, unrelated-organization deny, unassigned user deny, inactive organization behavior and ID enumeration behavior.
4. Verify list counts, pagination totals, aggregates, error bodies and timing do not expose cross-tenant metadata.
5. Verify background tasks and WebSocket subscriptions re-check authorization at execution and reconnect, not only at initial request.
6. Verify synchronization rejects foreign organization IDs and replays without leaking existence.
7. Add regression tests to every discovered gap. Never weaken authorization to satisfy an old test.

**Acceptance:**
- Every route has a named policy and test evidence.
- No cross-organization data, attachment bytes, barcode, specimen metadata or aggregate is returned.
- Unauthorized and nonexistent resource behavior follows one documented non-enumeration policy.
- All negative tests pass against PostgreSQL, not SQLite alone, for critical data paths.

**Dependencies:** P2-01 starts after Phase 1. PR #35 may supply partial implementation but is not accepted as full API-wide review.

### P2-02 — MFA and privileged identity lifecycle

**Surfaces:** administrator and supervisor login, enrollment, challenge, recovery codes, device/session revocation, administrative reset, secret rotation and break-glass recovery.

**Required approach:**
1. Review current TOTP enrollment, challenge, encrypted secret storage, replay protection, recovery-code hashing and token-version invalidation.
2. Verify privileged roles cannot bypass MFA through refresh, alternate login routes, API keys, offline cache or legacy endpoints.
3. Review the separate two-person administrative recovery proposal (requester, approver and target are distinct people).
4. Add idempotency/replay protection, bounded approval expiry, re-authentication, reason capture, secret invalidation and mandatory re-enrollment.
5. Define MFA encryption-key custody, rotation, backup, restore and compromise response.
6. Test lost authenticator, lost device, expired challenge, reused recovery code, concurrent reset, approver/target collision, disabled approver and audit failure.

**Acceptance:**
- No privileged login path bypasses MFA.
- Recovery requires distinct requester/approver/target and fresh authentication.
- Recovery approval expires and cannot be replayed.
- All affected sessions and old recovery credentials are invalidated.
- Audit records contain actor, target, reason, outcome and timestamps, never OTPs, secrets or recovery codes.
- Key rotation and recovery are demonstrated in a non-production drill.

**Dependencies:** P2-01's route inventory and P2-03's device/session policy.

### P2-03 — Trusted ingress and rate limiting

**Surfaces:** host TLS proxy, optional Cloudflare/Tunnel ingress, Nginx frontend, Uvicorn forwarded headers, API gateway and shared Valkey limiter.

**Required approach:**
1. Draw and approve the actual production request path before configuring trusted IP ranges.
2. Check Docker subnets against the Iraqi site LAN, VPN, WAN and other Docker networks.
3. Ensure the host TLS proxy overwrites client-supplied forwarding headers and accepts requests only from documented upstreams.
4. Test direct-to-backend denial and spoofed X-Forwarded-For / X-Real-IP headers at every hop.
5. Test rate limits across multiple backend workers and replicas, store outage, Valkey restart, key expiry, client IP pseudonymization and fail-closed behavior.
6. Decide whether API-wide limits live at an approved gateway or shared Valkey service; do not claim a single Valkey node is HA.
7. Document Cloudflare/Tunnel source validation and outage behavior before any edge integration.

**Acceptance:**
- Only the explicitly configured ingress chain can reach the backend.
- Client-controlled forwarding headers cannot change the effective client address.
- Rate limits are consistent across replicas and fail closed for protected operations.
- Network isolation and outage tests pass in staging.
- No subnet is accepted without a site network inventory.

**Dependencies:** real site topology and P2-01's endpoint inventory.

### P2-04 — Attachment and archive security

**Surfaces:** specimen attachments, administrative orders, PDFs, images, OCR staging, archive storage and download APIs.

**Required approach:**
1. Enforce private temporary staging, size limits, extension/MIME/magic-byte agreement and generated storage names.
2. Run malware scanning before files become visible or downloadable; scanner unavailable or error must fail closed.
3. Quarantine suspicious, malformed, encrypted or scanner-timeout files with a documented operator workflow.
4. Keep quarantine outside the web-served path; prevent direct object access.
5. Encrypt stored objects and define key rotation, retention, deletion and backup consistency.
6. Bind every object to organization/resource ownership and re-check authorization on download.
7. Test decompression bombs, polyglots, MIME spoofing, path traversal, duplicate IDs, scanner outages and cross-tenant download attempts.

**Acceptance:**
- No unscanned file is released to users.
- Scanner outage never falls back to allow.
- Quarantined files cannot be served.
- Storage encryption and tenant authorization are tested end-to-end.
- Backup/restore preserves object metadata and bytes consistently.

**Dependencies:** P2-01, storage owner decision and an available isolated scanning service.

### P2-05 — Legacy installer containment (separate urgent distribution task)

**Scope:** public historical Windows releases that contain shared bootstrap credentials or credential logging.

**Required approach:**
1. Preserve release metadata, exact assets and cryptographic checksums in an offline archive.
2. Publish a clear security deprecation notice and stop new distribution of vulnerable installers.
3. Do not delete user databases or attachments and do not run destructive migration scripts.
4. Prepare and test a data-preserving upgrade path on sanitized copies: verified backup, rotate shared credential, create named administrator, revoke sessions, review users/audit logs, restore test.
5. Patch the stable legacy source through a reviewed PR, separate from BLS specimen code.

**Acceptance:**
- Vulnerable public downloads are disabled or clearly withdrawn after archival and maintainer approval.
- A safe replacement is available and checksummed.
- Existing local data can be migrated and restored without loss.
- No shared credential remains valid.

**Dependencies:** maintainer control over GitHub Releases and a tested replacement build.

## 4. Shared security test matrix

Every package must include:
- Positive tests for authorized users.
- Negative cross-organization tests.
- Anonymous and inactive-account tests.
- Replay/idempotency and concurrency tests.
- Failure-mode tests (database, Valkey, scanner, key service, network).
- Audit verification and secret-redaction checks.
- PostgreSQL integration tests for database-enforced controls.
- A rollback/recovery test where state changes are involved.

Use synthetic organizations, synthetic specimen references and generated files only.

## 5. Non-functional acceptance

- No new external dependency without license, maintenance, CVE and supply-chain review.
- No patient or specimen identifiers in CI logs or GitHub issues.
- No broad database migration without a sanitized clone, verified backup and rollback rehearsal.
- No secret in source code, frontend assets, workflow logs or build artifacts.
- Security controls must be observable through metrics and safe audit events.
- Performance impact must be measured at p50/p95/p99 with realistic concurrency.
- No new microservices or orchestration layer without a measured operational need.

## 6. Phase 2 exit criteria

Phase 2 is complete only when:
- [ ] P2-01 route inventory and IDOR matrix are fully covered.
- [ ] P2-02 privileged MFA and recovery controls pass independent review and drills.
- [ ] P2-03 live ingress spoofing and distributed limiter tests pass.
- [ ] P2-04 scanning, quarantine, encryption and tenant download controls pass.
- [ ] P2-05 legacy distribution is contained and data-preserving replacement verified.
- [ ] Exact-head CI and security scans are green.
- [ ] Operational runbooks, ownership, alerting and rollback are reviewed.
- [ ] A security acceptance report is signed by the responsible maintainer and operational owner.

## 7. Explicitly out of scope for Phase 2

- National rollout or production cutover.
- Clinical approval of PHC/NBS/DBS forms.
- Offline shipment dispatch/receipt or offline custody transfer.
- New patient identity system or national health ID.
- Native Android/iOS application rewrites.
- GULA or other LIS integration rollout.
- National performance certification and two-site DR acceptance.

Those require separate planning and approval after security work and operational readiness.

## 8. Current readiness status

**Planning status:** prepared, not started.  
**Implementation status:** no Phase 2 implementation is authorized or included in this document.  
**Next permitted action:** complete Phase 1 acceptance, then request an explicit Phase 2 start decision from the project owner.
