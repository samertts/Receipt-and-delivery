# BLS-Track Phase 1 Execution Update
# تحديث تنفيذ المرحلة الأولى من BLS-Track

**Snapshot:** 2026-12-26 (Asia/Baghdad)  
**Repository:** https://github.com/samertts/Receipt-and-delivery  
**Integration branch:** `feature/bls-track-specimen-v2`  
**Production status:** NOT APPROVED. No production deployment was performed.  
**Phase 2:** NOT STARTED. The Phase 2 readiness document remains planning-only.

## Verified integration work

| Item | Exact evidence | Result |
|---|---|---|
| PR #23 specimen core, prior head | `6d1c5044392a7216a6cfdd89c42e213ee211877a`; CI run [51793777387](https://github.com/samertts/Receipt-and-delivery/actions/runs/51793777387) | All six jobs passed. This evidence applies only to this prior head. |
| PR #65 offline queue regression tests | PR #65 | Closed as merged. This validates the added regression tests only; it does not authorize offline dispatch, receipt, or custody transfer. |
| PR #66 historical custody label scope | PR #66 | Closed as merged. Historical custody visibility is used for label access; unrelated organizations remain denied. |
| PR #67 unscoped legacy sync gate | Head `473b1adef5e63886063c13b8f0f51988e92cf789`; CI run [51795203321](https://github.com/samertts/Receipt-and-delivery/actions/runs/51795203321); merge commit `f1e1b8e1932619da57582534b0b42be86f2ee318` | All six CI jobs passed; merged into the Phase 1 integration branch. Legacy push/pull/status fail closed with HTTP 410 outside development/dev/test. |
| PR #63 global specimen catalogue governance | Head `e0b8f331022e034c4020cd385d018997505be613`; CI run [51794070290](https://github.com/samertts/Receipt-and-delivery/actions/runs/51794070290); merge commit `ffab9c5be24c16739554ceb0327a6ebad2043132` | All six CI jobs passed; merged into the Phase 1 integration branch. Catalogue writes are central-admin-only and audited. |
| PR #64 Phase 2 readiness plan | Head `4e81ad0a762a41a2ddff46aad33c0b8d562e9985`; CI run [51792125032](https://github.com/samertts/Receipt-and-delivery/actions/runs/51792125032) | All six CI jobs passed. Documentation only; no Phase 2 implementation. |
| PR #68 project control center | Head `1b42e3f35a00b3d46dd0b8a3328fc5f80743203c`; CI run [51793701781](https://github.com/samertts/Receipt-and-delivery/actions/runs/51793701781) | All six CI jobs passed on its then-current documentation head. This PR still needs this update integrated and its base reconciled. |

## Exact-head validation after Phase 1 merges

After PRs #67 and #63 were merged, the integration branch advanced to:

`ffab9c5be24c16739554ceb0327a6ebad2043132`

A new PR #23 CI run was queued for this exact head:
- [Run 51908374274](https://github.com/samertts/Receipt-and-delivery/actions/runs/51908374274) — pull_request event.
- [Run 51908369973](https://github.com/samertts/Receipt-and-delivery/actions/runs/51908369973) — push event.

At the time this update was prepared, the pull-request run had backend, lint, frontend and legacy test jobs in progress. This head is **not yet certified green**. The previous green result on `6d1c504` must not be carried forward to `ffab9c5`.

## Superseded work

- PR #60 was closed as superseded after PR #67 passed all six CI jobs and merged. Its branch/history was retained.
- PR #58 remains an older main-based documentation PR. Do not merge it; its earlier CI failure was caused by the legacy main baseline. PR #68 is the intended feature-branch replacement, subject to updating its documentation and validating its current head.

## Remaining Phase 1 acceptance gates

The code/CI work above is progress, not full Phase 1 closure. These gates remain open until supported by exact evidence:

1. Exact-head CI for the integration branch after the #67/#63 merges, including the final quality gate.
2. Review the complete specimen workflow and migrations on the final integration head; verify registration, dispatch, receipt, rejection/quarantine, recovery, barcode, forms, and idempotency.
3. Verify the PWA offline boundary remains limited to specimen registration. Offline shipment dispatch/receipt and custody transfer must remain disabled until device-bound signatures, replay protection, conflict ordering/reconciliation, and revocation controls are implemented and field-tested.
4. Verify fail-closed legacy desktop bootstrap and ensure historical insecure installers are not distributed for real health data. Preserve release metadata/checksums and user data before any release containment; do not perform destructive migration.
5. Decide formally whether the legacy PySide6/SQLite client is excluded from production handling of sensitive data or is fully encrypted with tested migration and recovery.
6. Demonstrate backup/restore and disaster recovery on actual Iraqi infrastructure: separate physical recovery site, encrypted backups, WAL/replication/fencing, monitoring, and a measured, approved single RPO/RTO pair.
7. Obtain written approval of PHC and NBS/DBS forms from the authorized Iraqi laboratory/public-health/clinical owners.
8. Complete a supervised synthetic-data pilot using the actual PHC/sector/public-health workflow, barcode printers/scanners, target devices, unstable network and power-loss scenarios; record formal acceptance.
9. Close any remaining security findings from the production blocker register: https://github.com/samertts/Receipt-and-delivery/issues/24.

## Phase boundary

**Phase 1 remains OPEN.** Do not declare production readiness based on CI alone.  
**Phase 2 remains NOT STARTED.** PR #64 is a planning artifact only. No MFA redesign, schema change, secret rotation, infrastructure change, or deployment under Phase 2 is authorized by this update.

Stop Phase 1 work only after every applicable acceptance gate above is evidenced and the final report identifies any external approvals that cannot be completed from GitHub alone.


---

## Final evidence update — 2026-12-26

This section supersedes the earlier in-progress CI snapshots in this report.

**Final integrated feature head:** `260dd5cf72090e80e2eadd23443db51350f416f8`.

**Exact-head CI:** PR #23 workflow [51911311411](https://github.com/samertts/Receipt-and-delivery/actions/runs/51911311411) completed successfully with all six jobs:
1. Backend: migration from empty database, migration drift, least-privileged database role, append-only custody triggers, forward-only migration checks, Valkey atomic rate limiting, backend tests and coverage.
2. Lint and security scans.
3. Frontend audit, integration tests and production build.
4. Root/legacy test suite.
5. Container build, production Compose validation and Nginx configuration.
6. Quality gate: tests, coverage threshold, security and lint.

### Integrated PRs and superseded duplicates

- PR #69 — bilingual current project control center; merged as `149e7a9e88fb82102b7a41d74124904ed584b03e`.
- PR #72 — backup/restore/DR runbook, field acceptance checklist, and harmonized RPO/RTO documentation; passed all six CI jobs in [run 51910111677](https://github.com/samertts/Receipt-and-delivery/actions/runs/51910111677); merged as `260dd5cf72090e80e2eadd23443db51350f416f8`.
- PRs #63 and #67 — specimen catalogue governance and fail-closed legacy sync gate; merged after exact-head CI passed.
- PRs #65 and #66 — offline queue regression tests and custody-scoped label access; merged.
- PRs #58, #60, #68 and #70 — closed as superseded, without merging their stale branches.

### Remaining external Phase 1 acceptance gates

1. Witnessed encrypted backup, isolated restore and failover drill on the actual central and physically separate Iraqi recovery sites.
2. One signed RPO/RTO pair based on measured WAN, storage, power, staffing and recovery performance. Numerical targets remain unapproved.
3. Written approval of PHC and NBS/DBS form versions and specimen acceptance/transport rules by the authorized Iraqi laboratory, public-health and clinical owners.
4. Supervised synthetic-data pilot across PHC → sector → Public Health Laboratory, including barcode printers/scanners, weak connectivity and power-loss tests, followed by formal sign-off.
5. Containment of historical insecure desktop installers and a formal decision to exclude the legacy SQLite desktop client from sensitive production use or prove encryption, key custody, migration and recovery.
6. Repository governance confirmation before any merge to `main`; production deployment remains unauthorized.

**Phase 1 status: repository-side integration and CI complete; formal operational/clinical acceptance remains OPEN.**  
**Phase 2: NOT STARTED.** No Phase 2 runtime, schema, secret, infrastructure or deployment changes were made.
