# BLS-Track Project Control Center
# مركز التحكم والمرجعية الموحدة لمشروع BLS-Track

**Updated:** 2026-12-26 (Asia/Baghdad)  
**Repository:** https://github.com/samertts/Receipt-and-delivery  
**Integration branch:** `feature/bls-track-specimen-v2`  
**Production approval:** NOT GRANTED  
**Phase 1:** OPEN — acceptance gates remain.  
**Phase 2:** NOT STARTED — planning document only.

## Mission / الهدف

BLS-Track manages individual laboratory specimen identity, registration, receipt, dispatch, custody handover, acceptance/rejection, quarantine, recovery, barcode labels, forms and traceability across Iraqi PHC centers, sector laboratories, public-health laboratories and authorized health directorates.

The system is specimen-first. Do not convert legacy aggregate transaction records into fabricated individual specimens. Arabic and English must remain supported. Synthetic data only in CI and demonstrations.

## Current integration evidence / أدلة الدمج الحالية

| Work | Evidence | Status |
|---|---|---|
| Specimen core | PR #23; earlier exact head `6d1c5044392a7216a6cfdd89c42e213ee211877a`; CI [51793777387](https://github.com/samertts/Receipt-and-delivery/actions/runs/51793777387) | All six jobs passed on that earlier head only |
| Offline queue regression tests | PR #65 | Merged |
| Historical custody label authorization | PR #66 | Merged |
| Disable unscoped legacy sync | PR #67; exact head `473b1adef5e63886063c13b8f0f51988e92cf789`; CI [51795203321](https://github.com/samertts/Receipt-and-delivery/actions/runs/51795203321); merge `f1e1b8e1932619da57582534b0b42be86f2ee318` | Merged; all six jobs passed |
| Central specimen catalogue governance | PR #63; exact head `e0b8f331022e034c4020cd385d018997505be613`; CI [51794070290](https://github.com/samertts/Receipt-and-delivery/actions/runs/51794070290); merge `ffab9c5be24c16739554ceb0327a6ebad2043132` | Merged; all six jobs passed |
| Phase 2 security readiness plan | PR #64; CI [51792125032](https://github.com/samertts/Receipt-and-delivery/actions/runs/51792125032) | Planning only; all six jobs passed |
| Older legacy-sync duplicate | PR #60 | Closed as superseded by merged PR #67 |

### Exact integration-head CI

After merging PRs #67 and #63, the feature branch advanced to `ffab9c5be24c16739554ceb0327a6ebad2043132`. PR #23 validation was started on this exact head:
- Pull-request workflow [51908374274](https://github.com/samertts/Receipt-and-delivery/actions/runs/51908374274).
- Push workflow [51908369973](https://github.com/samertts/Receipt-and-delivery/actions/runs/51908369973).

At document creation time, the pull-request run had backend, lint, frontend and test jobs in progress. This head is not yet accepted as green. Never transfer an earlier green result to a newer commit.

## Phase 1 acceptance gates / شروط إغلاق المرحلة الأولى

Phase 1 remains OPEN until the following are evidenced:

1. Final exact-head CI, including all six jobs and quality gate, after the #63/#67 merges.
2. End-to-end review of specimen registration, dispatch, receipt, acceptance/rejection, quarantine, recovery, barcode labels, PHC/NBS/DBS forms, custody history, idempotency and migration behavior.
3. Offline boundary remains limited to specimen registration. Do not confirm dispatch, receipt or custody transfer offline until device-bound signatures, replay protection, event ordering, conflict reconciliation, revocation and field tests are complete.
4. Fail-closed desktop administrator bootstrap is verified. Historical vulnerable installers are not distributed for real health data; preserve release metadata/checksums and user data before containment.
5. Formally exclude the legacy PySide6/SQLite client from sensitive production use or prove complete encryption, key management, migration and recovery.
6. Demonstrate encrypted backups, separate Iraqi recovery site, WAL/replication/fencing, monitoring, restore/failover drills, and one measured and approved RPO/RTO pair.
7. Obtain written PHC and NBS/DBS form approval from authorized Iraqi laboratory, public-health and clinical owners.
8. Complete a supervised synthetic-data pilot using target devices, barcode printers/scanners, weak connectivity and power-loss scenarios, followed by formal operational acceptance.
9. Close the remaining security and operational blockers in [Issue #24](https://github.com/samertts/Receipt-and-delivery/issues/24).

CI is necessary but does not prove live DR, field acceptance, clinical approval, production security, or availability.

## Operating constraints / ضوابط التشغيل

- Protect `main`; use isolated branches and reviewed PRs.
- No destructive migration or real database change without a verified backup and sanitized rehearsal.
- Never place patient identifiers, passwords, tokens or production secrets in source, issues, CI or test data.
- Preserve append-only custody history and database-enforced immutability.
- Keep shared-environment legacy sync disabled until a fully scoped user/device/organization sync design is tested.
- No production deployment until the data owner authorizes cutover and all blockers have evidence.
- Do not claim native Android/iOS apps; current mobile delivery is PWA unless separately verified.
- Use free GitHub security/CI tooling and OSS only after license, provenance, vulnerability, maintenance and compatibility review.

## Phase 2 boundary / حدود المرحلة الثانية

PR #64 contains a documentation-only readiness plan. It does not authorize runtime implementation, schema changes, secret rotation, infrastructure changes or deployment. **Phase 2 has not started and must remain untouched until Phase 1 is formally accepted and explicit authorization is given.**

## Historical record

The detailed historical control-center snapshots and earlier evidence remain available in [PR #68](https://github.com/samertts/Receipt-and-delivery/pull/68). This document supersedes its older current-status snapshots for the 2026-12-26 execution state.


---

## Final integration verification — 2026-12-26

- Final Phase 1 integration head at this snapshot: `260dd5cf72090e80e2eadd23443db51350f416f8`.
- PR #23 exact-head workflow [51911311411](https://github.com/samertts/Receipt-and-delivery/actions/runs/51911311411) passed all six jobs: backend, lint, frontend, root/legacy tests, container/Compose/Nginx validation, and quality (tests, coverage, security and lint).
- PR #69 (current bilingual control center) merged as `149e7a9e88fb82102b7a41d74124904ed584b03e`.
- PR #72 (DR and field acceptance documentation) passed all six jobs in [run 51910111677](https://github.com/samertts/Receipt-and-delivery/actions/runs/51910111677) and merged as `260dd5cf72090e80e2eadd23443db51350f416f8`.
- PR #63 and PR #67 were merged after their exact-head six-job CI runs passed. PR #65 and PR #66 are also merged.
- Stale duplicates PR #58, #60, #68 and #70 are closed as superseded. Their history remains available.
- PR #64 remains a planning-only Phase 2 readiness artifact. Phase 2 has not started.

### Final boundary

Repository-side Phase 1 code and documentation integration is verified at `260dd5c`. Phase 1 is **not formally closed** until actual separate-site backup/restore/failover evidence, signed and measured RPO/RTO, authorized PHC/NBS/DBS form approvals, supervised field acceptance, and legacy installer containment are evidenced. No deployment, live-data migration, or merge to `main` has occurred.
