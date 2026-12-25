# BLS-Track Project Control Center
# مركز التحكم والمرجعية الموحدة لمشروع BLS-Track

**Snapshot / تاريخ اللقطة:** 2026-12-25 (Asia/Baghdad)  
**Repository / المستودع:** https://github.com/samertts/Receipt-and-delivery  
**Default branch / الفرع الافتراضي:** `main`  
**Status / الحالة:** Development and security hardening; NOT production approved / تطوير وتحسين أمني؛ غير معتمد للإنتاج.

> This document is the canonical cross-conversation project reference. Update it whenever a material project decision, verified implementation, CI result, blocker, or operational constraint changes. A chat summary is not proof of implementation; Git commit, exact-head CI, tests, and operational evidence are required.
>
> هذه الوثيقة هي المرجع الموحد للمشروع بين محادثاته. يجب تحديثها عند أي قرار جوهري أو تنفيذ مثبت أو نتيجة CI أو مانع تشغيلي. ملخص المحادثة لا يثبت التنفيذ؛ الإثبات يكون بالكود والالتزام المحدد ونتائج الاختبار والدليل التشغيلي.

## 1. Mission / الهدف

BLS-Track manages individual laboratory specimen identity, receipt, dispatch, custody handover, acceptance/rejection, quarantine, recovery, and traceability across:

1. Primary Health Care Centers (PHC)
2. Sector laboratories
3. Public Health Laboratories
4. Health Directorates and authorized central administration

The system is specimen-first. Do not convert legacy aggregate transaction records into fabricated individual specimens.

النظام مخصص لإدارة هوية العينة المختبرية الفردية واستلامها وإرسالها وتسليم عهدتها وقبولها أو رفضها وحجرها واستعادتها وتتبعها بين مراكز الرعاية الصحية والمختبرات القطاعية ومختبرات الصحة العامة ودوائر الصحة. لا يجوز تحويل سجلات المعاملات الإجمالية القديمة إلى عينات فردية مصطنعة.

## 2. Repository facts / حقائق المستودع

- Public repository under MIT license (verify license and third-party notices before every reuse).
- Default branch is `main`.
- The repository contains legacy PySide6/SQLite desktop software and a newer FastAPI/PostgreSQL + Vue 3 PWA application.
- The current BLS specimen implementation is being developed on `feature/bls-track-specimen-v2`, proposed by draft PR #23 against `main`.
- At this snapshot there are **24 open pull requests** in the repository (including this control-center PR); they are drafts and must not be assumed merge-ready.
- Many PRs are stacked on other feature branches. Merge by dependency order, never by creation date or in parallel without checking base/head relationships.

المستودع يحتوي تطبيق سطح مكتب قديم PySide6/SQLite وتطبيق BLS أحدث باستخدام FastAPI/PostgreSQL وVue 3 PWA. التطوير الأساسي للعينات موجود في الفرع `feature/bls-track-specimen-v2) وطلب الدمج #23 باتجاه `main`. يوجد 24 طلب دمج مفتوحاً بعد إضافة طلب مركز التحكم #58، وجميعها مسودات؛ لا تعتبر جاهزة للدمج تلقائياً. كثير منها يعتمد على فروع أخرى، لذلك يكون الدمج حسب الاعتماديات وليس حسب تاريخ الإنشاء.

## 3. Open PR inventory / جرد طلبات الدمج المفتوحة

All entries below were observed open and draft on 2026-12-25. Recheck exact head SHA and CI before acting.

| PR | Purpose | Head branch | Base branch |
|---:|---|---|---|
| #23 | Specimen traceability, PHC forms, offline workflows | `feature/bls-track-specimen-v2` | `main` |
| #25 | UI modernization foundation | `feature/bls-ui-modernization-2026` | `feature/bls-track-specimen-v2` |
| #26 | Official receipts, organization logos, staff Excel assistant | `feature/bls-receipts-staff-ai-2026` | `feature/bls-track-specimen-v2` |
| #28 | Staff lifecycle and organization responsibility handover | `feature/bls-staff-lifecycle-2026` | `feature/bls-receipts-staff-ai-2026` |
| #29 | Immutable administrative order archive | `feature/bls-admin-order-archive-2026` | `feature/bls-staff-lifecycle-2026` |
| #32 | Device-local Arabic/English OCR | `feature/bls-device-local-ocr-2026` | `feature/bls-admin-order-archive-2026` |
| #34 | Trusted reverse-proxy client IP chain | `fix/bls-trusted-proxy-chain-v2-2026-12` | `feature/bls-track-specimen-v2` |
| #35 | Tenant isolation for reports and attachments | `fix/bls-tenant-isolation-reports-attachments-v2-2026-12` | `feature/bls-track-specimen-v2` |
| #36 | National health expansion and Cloudflare profile | `docs/bls-national-health-expansion-v2-2026-12` | `feature/bls-track-specimen-v2` |
| #37 | Backup, restore and disaster recovery runbook | `docs/bls-dr-backup-security-runbook-2026-12` | `feature/bls-track-specimen-v2` |
| #39 | SQLAlchemy 2.1 compatibility evaluation | `experiment/sqlalchemy-2.1-compat-2026-12` | `feature/security-dependency-refresh-2026-12` |
| #40 | Repository documentation and contribution workflow | `chore/repository-governance-2026-12` | `feature/bls-track-specimen-v2` |
| #41 | GitHub security automation and OSS provenance | `chore/bls-github-automation-oss-2026` | `feature/bls-device-local-ocr-2026` |
| #44 | Security automation and software supply chain | `chore/github-free-security-automation-2026` | `feature/bls-ui-modernization-2026` |
| #45 | ClamAV pre-storage scan for administrative orders | `feature/bls-clamav-quarantine-2026` | `chore/bls-github-automation-oss-2026` |
| #46 | BLS-Track specimen handoff contract with GULA LIS | `integration/gula-lab-contract-2026-12` | `feature/bls-track-specimen-v2` |
| #49 | Two-person administrative MFA recovery | `security/mfa-admin-recovery-2026-12` | `feature/bls-track-specimen-v2` |
| #50 | Repository portfolio reuse and consolidation policy | `architecture/repository-portfolio-governance-2026-12` | `feature/bls-track-specimen-v2` |
| #54 | Secure archive uploads with ClamAV and AES-GCM | `feature/bls-archive-secure-storage-2026` | `feature/bls-admin-order-archive-2026` |
| #55 | Fail-closed desktop admin bootstrap; stop credential logging | `security/admin-bootstrap-secret-2026-12` | `feature/bls-track-specimen-v2` |
| #56 | Active organization scope and refresh-token revocation | `security/auth-session-org-scope-2026` | `feature/bls-ui-modernization-2026` |
| #57 | PostgreSQL append-only audit log enforcement | `security/audit-log-immutability-2026` | `feature/bls-ui-modernization-2026` |
| #58 | Canonical bilingual project control center | `docs/project-control-center-2026-12` | `main` |

### Dependency-aware integration plan / خطة الدمج حسب الاعتماديات

1. Review and validate #23 first; it is the specimen-domain foundation and the only listed PR based directly on `main`.
2. Validate #25 on top of the exact accepted #23 head.
3. Validate #26 and independent #34, #35, #36, #37, #46, #49, #50, #55 against the intended common base; reconcile any changed base before merging.
4. Validate #28 after #26; #29 after #28; #32 and #54 after #29.
5. Validate #56 and #57 after #25, not directly against an unrelated stale base.
6. Validate #41 before #45; validate #44 against the accepted UI base.
7. Evaluate #39 only after the dependency-refresh branch is reviewed. Do not adopt a new major/minor dependency solely because it is the newest release.
8. No merge until current exact-head CI, security review, migration review, and dependency checks pass.

## 4. Confirmed blockers / موانع مثبتة

The following are release blockers recorded in GitHub Issue #24. This list is not waived by green CI:

### P0 — Legacy desktop administrator credential exposure
- Public legacy releases `v1.0.0`, `v1.1.0`, `v1.1.0-rc1`, and `v1.1.0-rc2` were identified as containing a fixed/shared administrator credential or generated-password disclosure path.
- The current `main` README and legacy code still expose insecure bootstrap behavior/documentation at this snapshot.
- PR #55 proposes fail-closed bootstrap and removal of credential logging, but it is draft and targets the BLS feature branch, not `main`.
- Treat affected historical installers as unsafe for real patient/specimen data. Do not distribute them for operational use. Preserve release metadata/checksums and an offline archive before any release-asset containment action. Never delete user databases or attachments.
- A sanitized-copy migration and credential/session rotation procedure is required before existing installations can be considered safe.

### P0 — MFA
- Mandatory MFA for privileged roles is not yet demonstrated as complete.
- Require TOTP or WebAuthn, secure recovery codes, audited recovery, enrollment/reset protections, and API/device bypass tests.

### P0 — Desktop local data encryption
- Legacy SQLite and local attachments are not proven comprehensively encrypted.
- Either exclude the legacy desktop client from production handling of sensitive data or implement managed encryption, key rotation, migration, and tested recovery. Never embed a fixed key in source.

### P0 — Backup and disaster recovery
- A second physical site, WAL archiving, replication/fencing, backup monitoring, and restore/failover drills are not evidenced as operational.
- Require an approved single RPO/RTO pair and successful restore/failover rehearsal before production.

### P0 — Distributed API rate limiting
- Process-local fallback is not an acceptable distributed control.
- Require a shared gateway/Valkey/Redis limiter with fail-closed behavior and multi-worker/replica, restart, outage, and spoofed-header tests. A single Valkey node is not HA.

### P0 — Offline custody boundary
- Current offline PWA scope does not establish safe offline dispatch/receipt custody handover.
- Define explicitly which operations are allowed offline. Do not confirm custody transfer offline until device-bound signing, replay protection, event ordering, conflict reconciliation, revocation/quarantine, and field tests are complete.

### P0 — Clinical and field acceptance
- PHC and NBS/DBS forms are drafts until formally approved by authorized Iraqi laboratory/public-health/clinical stakeholders.
- Printer, barcode scanner, device, network, power-loss, and field workflows require controlled pilot evidence.

### P1 — Tenant isolation and trusted ingress
- Verify every endpoint, report, attachment, export, background task, and object lookup is organization-scoped; test IDOR with cross-tenant negative cases.
- Trust forwarded client IP headers only from explicitly identified reverse proxies. Test spoofed X-Forwarded-For paths.
- Keep database and cache on a private internal data network inaccessible to the frontend container.

### P1 — Offline account revocation
- Offline cached identity cannot receive immediate server-side role/facility revocation. Define and approve the offline grace period, device binding, queue quarantine, and reconnection revocation behavior.

### P1 — Conflicting RTO values
- Existing documentation has conflicting RTO values (60 minutes and 2 hours). Select one measured, funded, and formally approved target; do not present either as an achieved result.

Full blocker record: https://github.com/samertts/Receipt-and-delivery/issues/24

## 5. CI status discipline / قواعد نتائج CI

- A queued run is not a pass.
- A cancelled run is not a pass or a code failure.
- A green run on an earlier commit does not validate a newer commit.
- Record exact PR head SHA, workflow run URL, final conclusion, and failed job/log evidence.
- Avoid unnecessary pushes that cancel active workflows. Batch related changes, then run one validation cycle per exact head.
- CI never proves real-site backup, DR, clinical approval, or field acceptance.

At the 2026-12-25 snapshot, several latest runs were queued and multiple earlier runs were cancelled while new commits were being pushed. No claim of full current-head green CI is made in this document.

## 6. Operating rules / قواعد العمل الدائمة

1. Protect `main`; develop through isolated branches and reviewed PRs.
2. Never force-push shared branches or rewrite history without explicit necessity and verified backup.
3. Never run destructive migrations or real-database migrations without a verified backup and rehearsal on a sanitized clone.
4. Do not use real patient data, personal identifiers, passwords, tokens, or production secrets in chat, issues, commits, CI, or test fixtures.
5. Use synthetic data in tests and demos.
6. Keep all security-sensitive operations fail-closed.
7. Use idempotency keys for specimen/custody commands; reject key reuse with a different payload.
8. Preserve append-only custody/audit history and enforce critical immutability at the database layer.
9. Use free GitHub Actions/security tools and OSS where appropriate, after license, provenance, vulnerability, maintenance, and compatibility review.
10. Document third-party component name, version, license, source, changes, and risk exceptions.
11. Keep Arabic and English documentation and user-facing workflows aligned.
12. Do not claim Android/iOS native clients are complete; current mobile distribution is PWA unless separately verified.
13. Do not claim production readiness from source-code completion or CI alone.
14. No production deployment until all release blockers are evidenced closed and the data owner authorizes cutover.

## 7. Immediate next actions / الإجراءات التالية

1. Reduce CI churn and capture the final outcome of the newest exact-head runs.
2. Review #23 diff, code, migrations, tests, and current workflow runs; maintain it as draft until all gates pass.
3. Reconcile stacked PR dependencies and stale bases; create a single dependency graph and merge plan.
4. Review P0 legacy credential exposure and publish a safe deprecation/containment plan for affected installers without deleting user data.
5. Close MFA, tenant-isolation, trusted-proxy, and audit immutability gaps.
6. Confirm database/network segmentation and distributed rate limiting.
7. Complete offline scope decision and clinical form approval.
8. Provision and test primary/secondary infrastructure, backup, restore, and DR.
9. Run a controlled synthetic-data pilot, then a formally approved limited field pilot.

## 8. Evidence log / سجل الأدلة

- Repository metadata and default branch checked on 2026-12-25.
- Open PR inventory fetched from GitHub on 2026-12-25; the 23 pre-existing PRs plus #58 were open drafts at the time of this update.
- Issue #24 fetched on 2026-12-25 and used as the detailed production blocker register.
- `README.md`, `SECURITY.md`, and `ARCHITECTURE.md` on `main` were inspected. The README still contained insecure legacy default-admin guidance at snapshot time.
- Recent GitHub Actions runs were inspected. Several were queued and earlier runs cancelled; no unverified pass is claimed.

**Maintainer note:** This document is a living control register, not a production certificate. Update the snapshot and evidence links after each material change.


## 9. Deep review addendum — 2026-12-25 / ملحق التدقيق المعمق

This addendum supersedes the earlier 23-open-PR snapshot for current status. A fresh GitHub query returned **25 open PRs** after PRs #58, #59, and #60 were opened. The original count of 23 remains historically accurate for the earlier 07:33 snapshot.

### PR #23 exact-head CI evidence
- Reviewed the latest PR #23 head: `a88247faad0b39824d10b6c120390ff9d6b38a81`.
- Workflow run [51748174272](https://github.com/samertts/Receipt-and-delivery/actions/runs/51748174272) executed the legacy/root test suite: **1,597 passed, 2 failed**.
- Both failures are stale expectations that the legacy desktop bootstrap helper creates a default password when `LAB_ADMIN_PASSWORD` is absent. The current implementation correctly fails closed.
- Lint, Bandit, pip-audit, frontend integration tests and frontend production build passed in that run. Backend PostgreSQL/Valkey integration steps had passed through the shared Valkey concurrency gate when inspected, but the workflow was later cancelled before a final all-jobs conclusion. Do not claim full PR #23 CI success.
- PR #59 adds test-only fixes: explicitly provide a test secret for the bootstrap test and assert that missing configuration raises `ValidationError`. It is draft and CI is pending.
- PR #23 contains persistent TOTP MFA, AES-GCM secret encryption, one-time hashed recovery codes, challenge expiry/replay protection and admin/supervisor enforcement in production/staging. This supersedes earlier statements that MFA had no implementation. However administrative reset/recovery, dedicated MFA rate limits, multi-worker PostgreSQL rehearsal, backup/restore and rollout acceptance remain incomplete. See ADR-004 and PR #49.

### Confirmed legacy sync data-scope bypass
- `/api/sync/pull` and `/api/v1/sync/pull` call `SyncRepository.find_since()`, which queries the global `sync_logs` table and filters only by optional device/branch strings.
- `SyncLog` has no organization or authenticated-user ownership columns. The API is admin-only, but the BLS authorization model deliberately gives infrastructure administrators an empty patient/specimen data scope. The generic sync API therefore bypasses the intended data-scope boundary if used in a shared deployment.
- PR #60 adds a fail-closed HTTP 410 gate for all generic legacy sync push/pull/status endpoints outside local development/test environments. It retains local compatibility and directs BLS specimen offline registration to its dedicated endpoint. PR #60 is draft and CI is pending.
- A future multi-tenant sync service must bind every queued command to an authenticated user, registered device, organization, authorized entity type, and scoped cursor. Legacy rows without ownership must not be exposed by default.

### Offline storage boundary
- The current PWA offline queue supports specimen creation only. Dispatch, receipt, form submission and custody transfer are not accepted as offline-confirmed operations.
- IndexedDB stores AES-GCM ciphertext and a non-extractable WebCrypto key. This reduces exposure from a database-only copy but is not a defense against same-origin script compromise, XSS, or an already-unlocked user session. Maintain strict CSP, dependency review, device OS locking, and queue ownership checks.
- The cached profile expires after 24 hours according to the client clock and is only a local UI convenience. It does not grant server access; the server revalidates authentication and organization scope when queued work is submitted. Offline revocation cannot be immediate until reconnection.

### UI modernization status
- PR #25 is still a draft stacked on PR #23. It adds bilingual BLS locale dictionaries and localization tests for the dashboard and operational pages, along with RTL/LTR and responsive layout work.
- Do not claim all pages are translated or fully tested until exact-head CI proves it. The UI branch must be rebased/validated on the accepted PR #23 head before integration.

### Updated open PR count
At the latest check on 2026-12-25 there were 25 open PRs. Newly added:
- #58 — canonical project control center (this document), draft against `main`.
- #59 — legacy bootstrap test alignment, draft against `feature/bls-track-specimen-v2`.
- #60 — disable unscoped legacy sync outside local environments, draft against `feature/bls-track-specimen-v2`.

### Updated immediate actions
1. Let one exact-head CI cycle complete for PR #59 and PR #60; avoid repeated pushes that cancel active runs.
2. Re-run PR #23 after the test fixes are incorporated; require final success for every required job.
3. Review PR #55 against PR #23 to ensure the bootstrap fail-closed fix is present in the eventual integration chain.
4. Keep generic legacy sync disabled in shared environments until tenant/device-scoped sync is implemented and tested.
5. Continue reviewing specimen, shipment, form, report, attachment and export endpoints for complete organization-scope enforcement.
6. Reconcile PR #25, #26 and the security/documentation stack only after the base specimen branch has a validated exact-head commit.
7. Refresh this document after each verified state change; the GitHub repository remains the source of truth.


### Follow-up correction — 2026-12-25 07:42 UTC
- PR #59 was closed as a duplicate after confirming that PR #55 already contains equivalent legacy desktop bootstrap test updates plus additional hardening and forced first-login password rotation. The PR #59 branch was not deleted.
- Current open PR count is therefore **24** (the previously observed 25 included the now-closed #59).
- PR #55 remains the preferred bootstrap fix stack. Its latest head is `23a4fccea9ae2305886f0e0b4f381a96a747dbcf`; its CI run was queued at the time of this check.
- PR #60 remains the separate draft for disabling unscoped legacy sync outside local development/test. Its CI was queued at the time of this check.


### Functional regression found — historical custody label printing
- In the specimen API, list/detail/barcode lookup use historical custody visibility, but the label PDF endpoint previously checked only origin/current organization. A facility that had handled the specimen earlier could read its custody history but could not print its label after a later handover.
- PR #61 changes the label endpoint to use the same historical-custody visibility predicate and adds a regression assertion to the existing multi-hop custody test.
- PR #61 is draft and CI is queued; no fix is considered verified until its exact-head CI completes.
- Current open PR count after PR #61 opened and duplicate PR #59 closed: **24** in the latest GitHub query (subject to fresh recheck).


### Bootstrap fix integrated into the BLS development branch — 2026-12-25
- PR #55 was closed as **superseded, not merged**. Its fail-closed bootstrap changes and regression tests were ported directly to the BLS integration branch.
- A fresh inspection of `feature/bls-track-specimen-v2` confirms `LAB_ADMIN_PASSWORD` is required by the legacy desktop bootstrap, the security test asserts missing configuration fails closed, the seed path requires explicit configuration, and first-admin password rotation is enforced.
- PR #23 has advanced to head SHA `18af718bea1a973c0dac1070223ff956076e7552`. A new CI run [51749228189](https://github.com/samertts/Receipt-and-delivery/actions/runs/51749228189) was queued for that exact head. This is the next authoritative validation run; the earlier two-failure result belongs to the previous head and must not be carried forward as the current result.
- PR #55 and PR #59 are closed without merge. Their branches remain as history. Current open PR count was rechecked as 24.


---

## Phase 1 — Foundation validation evidence / أدلة التحقق من المرحلة الأولى

**Validation snapshot:** 2026-12-25 16:30 Asia/Baghdad  
**Validated PR #23 head:** `9c058f31bc817c80f999cc909439f3c9a1db6cbb`  
**GitHub Actions run:** [51752783489](https://github.com/samertts/Receipt-and-delivery/actions/runs/51752783489)  
**Run conclusion:** SUCCESS — all six jobs completed successfully. PR #23 remains Draft and is not merged.

### Verified results / النتائج المثبتة

| Gate | Result | Evidence |
|---|---:|---|
| Legacy desktop/root tests | 1,602 passed, 0 failed | `test` job |
| Legacy/root coverage | 82.06% | `quality` job; threshold 75% |
| Backend tests | 162 passed, 0 failed | `backend` job |
| Backend coverage | 83.71% | `backend` job; configured threshold 40% |
| Backend Ruff | Passed | `backend` job |
| Root Ruff | Passed | `lint` and `quality` jobs |
| Frontend integration tests | Passed | `frontend` job |
| Frontend npm audit | 0 vulnerabilities reported | `frontend` job |
| Frontend production build/PWA | Passed | `frontend` job |
| PostgreSQL migrations from empty DB | Passed | `backend` job |
| Alembic drift check | No new upgrade operations detected | `backend` job |
| Runtime DB least privilege and append-only custody | Passed | `backend` job |
| Valkey atomic distributed rate-limit concurrency | Passed: 5 allowed / 20 limited | `backend` job |
| Docker image builds, Compose checks and Nginx config | Passed | `Container Build and Compose Validation` job |
| Bandit high/medium findings | 0 / 0 in backend; 0 / 0 in legacy root | backend and quality jobs |

These results apply only to the exact PR #23 head and CI run above. They do not establish production availability, live disaster recovery, clinical approval, or penetration-test completion.

### Earlier failure superseded / معالجة الفشل السابق

An earlier run against an older commit failed two legacy bootstrap tests because the tests still expected an implicit generated administrator password, while the implementation had correctly changed to require an operator-provided `LAB_ADMIN_PASSWORD`. The tests were aligned with fail-closed behavior in later commits. The latest exact-head run now passes all 1,602 root tests. Do not report the older failure as current, but retain it in historical evidence.

### Non-blocking warnings and follow-up / تحذيرات غير مانعة ومتابعة

1. Backend test warnings include deprecated `crypt` usage through Passlib, Starlette's deprecated `HTTP_422_UNPROCESSABLE_ENTITY` constant, and per-request cookie handling in tests. Schedule compatibility cleanup; do not perform broad dependency upgrades without regression testing.
2. Frontend CI reports Node.js 20 deprecation for `actions/setup-node@v4`, plus transitive `punycode` and `url.parse()` warnings. Review the dependency/action provenance and update in a controlled CI-only change after confirming supported action/runtime versions.
3. Bandit reports 23 LOW findings in the legacy desktop tree and 1 LOW finding in the backend; no HIGH or MEDIUM findings were reported. These LOW findings still require triage and documented disposition.
4. Dependency audit reported one ignored advisory, `CVE-2026-137940`, under a documented narrow exception. The exception is not equivalent to a clean audit. Track upstream fix availability and reassess the exception on every dependency refresh.
5. CI service logs include PostgreSQL local `trust` initialization and Valkey memory-overcommit warnings. These are CI container observations; production configuration must independently prove authenticated database access and host memory settings.
6. MyPy strict validation is not currently a required job in the inspected workflow. Do not claim strict type-checking completion. Introduce it only after a bounded baseline and staged error reduction plan; do not hide the historical debt by suppressing all errors.

### Phase 1 status / حالة المرحلة الأولى

**CI and code-quality baseline: PASS for the exact PR #23 head above.**  
**Phase 1 overall: NOT CLOSED.** Remaining gates include review/validation of outstanding security fixes, exact-head validation of PR #66 (historical specimen label access), review of PR #60 (unscoped legacy sync gate), installer containment, live operational backup/restore and DR evidence, and formal field/clinical acceptance. Green CI is necessary but insufficient for production.

### Phase 2 preparation only / التحضير للمرحلة الثانية فقط

PR #64, `docs/phase-2-security-readiness-plan`, already contains a documentation-only Phase 2 security readiness plan. It remains Draft and is based on `feature/bls-track-specimen-v2`. Its stated boundary prohibits runtime implementation, schema changes, secret rotation, infrastructure changes, or deployment before Phase 1 acceptance and explicit owner authorization.

The Phase 2 plan is preparation only. **No Phase 2 implementation is authorized or started by this update.** Before Phase 2 can begin, reconcile its plan with the Phase 1 evidence above, resolve dependency ordering, define measurable test cases, and obtain explicit authorization.

### Repository snapshot refresh / تحديث لقطة المستودع

At the latest check on 2026-12-25, 28 PRs were open. PR #23 remains Draft against `main`; PR #58 remains Draft against `main`; PR #64 is the Phase 2 planning-only draft against PR #23's feature branch; PR #66 is a Phase 1 historical label-scope fix draft against the same feature branch. Recheck live counts and head SHAs before any merge decision.


### Phase 1 execution update — 2026-12-25 16:40 Asia/Baghdad

- The previously validated PR #23 head `9c058f31bc817c80f999cc909439f3c9a1db6cbb` passed all six CI jobs (run #51752783489). The feature branch subsequently advanced to `b4de65b56f52b1cd6b4678e9be9cfb4a327854bd`; two CI runs for this newer exact head were in progress at the latest check. Do not transfer the older green result to the newer head.
- PR #64's Phase 2 planning-only document passed its exact-head CI (run #51792125032). Phase 2 remains NOT STARTED.
- PR #65's offline queue regression test branch passed CI (run #51792299702); the PR is now closed. This is test evidence, not authorization to add offline dispatch/receipt or custody transfer.
- PR #66's historical specimen-label access fix has test/backend/frontend/lint/container jobs green; its quality job was still running at the latest check. Do not merge until exact-head full CI is complete.
- PR #63's specimen catalogue governance branch likewise had core jobs green and quality still running at the latest check.
- The original PR #60 legacy-sync gate is stale against an older Phase 1 base and its older CI failed two legacy desktop bootstrap tests. Those failures were subsequently fixed in the Phase 1 branch. To avoid rebasing or rewriting a shared branch, a replacement PR #67 was created on a new branch from the current Phase 1 line. It disables unscoped legacy sync push/pull/status outside development/dev/test and adds environment-gate tests. PR #67 remains Draft with CI pending; PR #60 is retained as historical work until replacement validation succeeds.
- The canonical control-center document has been copied to PR #68, based on the current BLS integration branch. PR #58 remains a main-based draft whose current CI fails because that legacy base has high-severity npm audit findings and an Alembic database-not-up-to-date check. Do not treat PR #58's CI failure as a failure of the validated BLS feature branch; do not merge PR #58. PR #68 is the intended replacement after its exact-head CI passes.
- The repository had 29 open PRs at this snapshot. Always refresh the count and branch heads before integration.

**Current Phase 1 implementation status:** baseline CI evidence is positive on the previously validated exact head; current feature head and security/regression PRs still require exact-head CI completion and review. Phase 1 is not formally closed.

**Phase 2 boundary:** PR #64 is the existing preparation artifact only. No Phase 2 implementation, schema changes, secret rotation, infrastructure changes or deployment were started by this work.
