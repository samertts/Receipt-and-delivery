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


## Phase 1 continuation — 2026-12-26

**Current integration head:** `149e7a9e88fb82102b7a41d74124904ed584b03e`.
**Exact-head CI:** [run 51909743518](https://github.com/samertts/Receipt-and-delivery/actions/runs/51909743518) completed successfully on this exact integration head: lint, frontend, backend, tests, Container Build and Compose Validation, and quality all passed.

### Additional repository audit and corrections
- Production Compose now explicitly selects the mounted PostgreSQL configuration file; a bind mount alone did not activate it.
- The application version fallback and environment templates now match `VERSION=1.2.0`.
- Deployment documentation now reflects Node 24, PostgreSQL 16.16 and Valkey 9.2.2.
- RTO references no longer conflict: 60-minute and 2-hour examples are superseded; the Directorate must approve one measured target.
- The backup guide now clearly separates the legacy desktop SQLite backup feature from an actually deployed BLS PostgreSQL backup/DR service.
- A separate Draft PR #73 hardens `.gitignore` so local `.env.*` files, alternate `*.env` files, local database backups and private-key material are ignored while the two example environment templates remain tracked.

### Current isolated PR state
- PR #34 trusted-proxy hardening — rebased on the integration head; current-head CI run 51910235212.
- PR #35 report/attachment tenant isolation — rebased on the integration head; current-head CI run 51910251589.
- PR #36 national deployment documentation — rebased on the integration head; current-head CI run 51910268278.
- PR #71 frontend-only UI extraction from stale PR #25 — rebased on the integration head; current-head CI run 51910289234.
- PR #25 remains Draft and non-mergeable. Its frontend-only changes were isolated in PR #71; its remaining mixed backend/API/authorization/docs scope is not safe to merge as one unit.
- PR #57's audit migration correction passed all six jobs on its corrected head, but it remains on the older UI branch and is not integrated.
- PR #44 and PR #56 remain Draft on the older UI branch. PR #64 remains a planning-only Phase 2 document.

### Phase 1 remains open
The exact integration-head CI gate is now satisfied. Remaining acceptance gates require owner or real-world evidence:
1. Configure branch protection/ruleset on `main`. The repository currently reports `protected=false` and an empty rulesets list; the connected GitHub integration cannot write this setting.
2. Add deprecation/security warnings directly to the public historical GitHub release pages. Their current descriptions are empty; preserve the binaries, metadata and checksums, do not delete them.
3. Approve the formal exclusion of the legacy PySide6/SQLite client from BLS production data handling, or authorize a complete encryption/migration/recovery programme. The safe recommendation is temporary exclusion.
4. Provision a physically separate Iraqi recovery site and prove encrypted backup, WAL/archive/replication, fencing, restore, failover and a single approved RPO/RTO.
5. Obtain written PHC and NBS/DBS clinical/public-health form approval.
6. Run and sign off a supervised synthetic-data pilot on actual target devices, barcode printers/scanners, weak networks and power-loss scenarios.
7. Close the remaining security findings in Issue #24.

**Phase 2 remains NOT STARTED.** No new MFA/session/IDOR implementation, secret rotation, infrastructure deployment, production migration or release has been performed in this continuation.

## Superseding status — 2026-12-26 (latest integration update)

**Current integration head:** `260dd5cf72090e80e2eadd23443db51350f416f8`.
**Exact-head CI:** [push run 51911306845](https://github.com/samertts/Receipt-and-delivery/actions/runs/51911306845) and [PR run 51911311411](https://github.com/samertts/Receipt-and-delivery/actions/runs/51911311411) both passed all six jobs on this exact head.

### Latest repository state
- The integration branch includes the Phase 1 field-acceptance checklist and PostgreSQL backup/DR runbook. These are planning/acceptance documents only; they do not provision infrastructure or constitute signed clinical/field acceptance.
- Runtime documentation is being aligned to Node 24, PostgreSQL 16.16 and Valkey 9.2.2. The previous 60-minute and 2-hour RTO examples are superseded; no numerical RPO/RTO is approved.
- PR #73 adds `.gitignore` protections and this report/control-center refresh. Its earlier head passed all six CI jobs; this updated head is rebased onto the latest integration commit and requires fresh CI.
- PR #74 adds CodeQL, Dependabot and OpenSSF Scorecard and removes the direct-push dependency lock refresh workflow. CodeQL completed Python, JavaScript/TypeScript and GitHub Actions analysis on its prior head; the rebased head requires fresh validation.
- PR #34 current head `8803cae26f1f8e21b2e9db07fb22e24822f264ca`, run 51912229615 in progress.
- PR #35 current head `1d0ea73d5c1e1e876e649da7a42bbc34ebe63310`, run 51912240834 in progress.
- PR #36 current head `fb50cb44ca4900da431087b9ab03ea7b84e43238`, run 51912273870 in progress.
- PR #71 current head `3de75ab5c8c2a6f57e5fb03de92970622d9e4571`, run 51912284041 in progress.
- PR #25 remains mixed-scope and non-mergeable. Its frontend-only portion is isolated in PR #71; remaining backend/API/security/docs changes require separate review.

### Main ruleset correction
The earlier snapshot saying that `main` was unprotected is superseded. GitHub now reports `main.protected=true` with active ruleset `BLS-MAIN-PROTECTION` (ID 30544680). It blocks deletion/non-fast-forward updates, requires strict CI checks and CodeQL scanning, dismisses stale approvals, resolves review threads, requires linear history, allows squash-only merges, and has no bypass actors. **However, `required_approving_review_count=0`; the owner must set it to 1 independent approval before any merge.**

### Phase 1 remains OPEN
Outstanding owner/real-world gates:
1. Set the ruleset's required independent approvals to 1.
2. Add visible deprecation/security warnings directly to the public GitHub release pages for historical Windows assets; preserve binaries, checksums and metadata.
3. Approve temporary exclusion of the legacy PySide6/SQLite client from BLS production data handling, or authorize a complete encryption/recovery programme. Temporary exclusion remains the safer recommendation.
4. Provision a separate Iraqi recovery site and prove encrypted backups, WAL/archive/replication, fencing, restore/failover, and one approved RPO/RTO.
5. Obtain written clinical/public-health approval for PHC and NBS/DBS forms.
6. Complete a supervised synthetic-data pilot on actual target devices, printers/scanners, weak networks and power-loss scenarios.
7. Resolve the remaining mixed-scope PR #25 backend/API review and close the remaining findings in Issue #24.

**Phase 2 remains NOT STARTED.** No PR merge, production deployment, production migration, real health-data use, or Phase 2 implementation has occurred in this continuation.