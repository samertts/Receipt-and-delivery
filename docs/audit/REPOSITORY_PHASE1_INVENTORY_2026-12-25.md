# BLS-Track Phase 1 Repository Inventory
**Snapshot:** 2026-12-25 16:16 Asia/Baghdad  
**Repository:** `samertts/Receipt-and-delivery`  
**Default branch:** `main`  
**Main SHA:** `235b99ede0d1c9c79e3ef8f9efd793f60daa8eb2`  
**Purpose:** Phase 1 audit and Phase 2 preparation only. No application code was changed by this audit. This report is stored on a separate audit branch and is not merged into `main`.

## Executive findings
- 59 branches existed at snapshot time; all returned `protected: false` in the GitHub branches API.
- 25 pull requests were open and Draft at snapshot time.
- `main` has four commits after `3d46311aa53c91509f596eaf9d1cbb80098000c2`; compare reported zero changed files. The four commits are two documentation additions followed by two reverts. The current tree is identical to the original baseline, but Git history retains the events.
- PR #23 targets `main` at stale base SHA `3d46311aa53c91509f596eaf9d1cbb80098000c2`; current main is `235b99ede0d1c9c79e3ef8f9efd793f60daa8eb2`. Compare: 424 commits ahead, 4 behind, 123 changed files, merge base `3d46311aa53c91509f596eaf9d1cbb80098000c2`. Do not merge or auto-update this branch.
- CI on current `main` fails in test, backend, lint and frontend jobs. Verified failures include low-hardware memory thresholds (~201 MB against <200 MB), Alembic target-not-up-to-date, 71 known Python vulnerabilities in 3 packages, and 25 frontend vulnerabilities including 2 critical.
- Classic branch protection flag is false for all branches. The dedicated branch-protection endpoint returned 403 to the connected GitHub integration; organization/repository rulesets could not be independently inspected. Do not assume no rulesets exist.
- No application code, dependencies, workflows, branch protection, production data or `main` content were changed during this audit.

## Open pull requests (25)
All were Draft/open at snapshot. `mergeable` is GitHub's mergeability estimate, not approval to merge.

| PR | Head branch @ SHA | Base branch @ SHA | Mergeable | Latest observed CI |
|---:|---|---|---|---|
| #23 | `feature/bls-track-specimen-v2` @ `9c058f31bc817c80f999cc909439f3c9a1db6cbb` | `main` @ `3d46311aa53c91509f596eaf9d1cbb80098000c2` | yes | CI success |
| #25 | `feature/bls-ui-modernization-2026` @ `4c8c047f056e085177eb1c109c0f5e5d9eb1b5a3` | `feature/bls-track-specimen-v2` @ `724a02ccee07b07626e9376a6163058d31d0e095` | no | CI success; Codex review stale |
| #26 | `feature/bls-receipts-staff-ai-2026` @ `6fe9c4e4bd636f66026953c05891b5a0b25387ca` | `feature/bls-track-specimen-v2` @ `18af718bea1a973c0dac1070223ff956076e7552` | yes | CI failed: duplicate proxy_pass in Nginx |
| #28 | `feature/bls-staff-lifecycle-2026` @ `596192a8f7dd8411e9606e1e19a29a2dea67ed06` | `feature/bls-receipts-staff-ai-2026` @ `6fe9c4e4bd636f66026953c05891b5a0b25387ca` | yes | CI failed: duplicate proxy_pass in Nginx |
| #29 | `feature/bls-admin-order-archive-2026` @ `667b733ef9860a40f307f004f6f954e25d7010cf` | `feature/bls-staff-lifecycle-2026` @ `596192a8f7dd8411e9606e1e19a29a2dea67ed06` | yes | CI success; ClamAV Integration failed: SQLAlchemy missing |
| #32 | `feature/bls-device-local-ocr-2026` @ `2c8727cde25065cfede7def56984f2b2012043c3` | `feature/bls-admin-order-archive-2026` @ `667b733ef9860a40f307f004f6f954e25d7010cf` | yes | CI success |
| #34 | `fix/bls-trusted-proxy-chain-v2-2026-12` @ `c19c44ba37d417a693309e38fa99537e68a71305` | `feature/bls-track-specimen-v2` @ `18af718bea1a973c0dac1070223ff956076e7552` | yes | CI success |
| #35 | `fix/bls-tenant-isolation-reports-attachments-v2-2026-12` @ `0730a138b20d2d0b4bfc6b9f725d3964fe2b6946` | `feature/bls-track-specimen-v2` @ `18af718bea1a973c0dac1070223ff956076e7552` | yes | CI success |
| #36 | `docs/bls-national-health-expansion-v2-2026-12` @ `7a20f2d7197c2f63475222537dd5b4e24bdf0cb2` | `feature/bls-track-specimen-v2` @ `18af718bea1a973c0dac1070223ff956076e7552` | yes | CI success |
| #37 | `docs/bls-dr-backup-security-runbook-2026-12` @ `6ecdd056417639f59e321d4df9adb5e17630be43` | `feature/bls-track-specimen-v2` @ `cc967e5fecb4bc8d59dae081791865d47df77459` | no | CI success |
| #39 | `experiment/sqlalchemy-2.1-compat-2026-12` @ `04bb45b53df21a69ccb6dbf5771fc1e0ad733b64` | `feature/bls-track-specimen-v2` @ `a88247faad0b39824d10b6c120390ff9d6b38a81` | yes | CI success; evaluation only |
| #40 | `chore/repository-governance-2026-12` @ `937553b15855508dded56e37668f6d01ea6398d5` | `feature/bls-track-specimen-v2` @ `012e122d1c93ac8e9b4b20a19878a071eca47d98` | yes | CI success |
| #41 | `chore/bls-github-automation-oss-2026` @ `f9907837fd537e956c64de44daa52e6cc4f51c80` | `feature/bls-device-local-ocr-2026` @ `2c8727cde25065cfede7def56984f2b2012043c3` | yes | CI + ClamAV success |
| #44 | `chore/github-free-security-automation-2026` @ `13e5d7ce0be2ce831db986f8b350a45ab2f93532` | `feature/bls-ui-modernization-2026` @ `fcb76ddabf75e3751ba708cc4d10c84d4bf982c8` | yes | CI + CodeQL success |
| #45 | `feature/bls-clamav-quarantine-2026` @ `916f5b802aa20ced7d7d7bf956e12568167a7d68` | `chore/bls-github-automation-oss-2026` @ `160aecb9cdcf91b0816ea26eaa2b8f70bcb9a5b6` | no | CI success; Dependency Review skipped |
| #46 | `integration/gula-lab-contract-2026-12` @ `a25fa59d1f6818575a1974a12acf05acbc1c3c1c` | `feature/bls-track-specimen-v2` @ `2171ae76f6efc5dcb3a45d228d2d84c60e6b77a9` | yes | CI success |
| #49 | `security/mfa-admin-recovery-2026-12` @ `b9ecc2b8788b67181651391537739a851e6fdeea` | `feature/bls-track-specimen-v2` @ `660fcfdb03225cb72dc2d96350d6c35e84bae0fe` | no | CI success |
| #50 | `architecture/repository-portfolio-governance-2026-12` @ `f0a2b2e529f5a2733f831da32425faae43b31f62` | `feature/bls-track-specimen-v2` @ `2171ae76f6efc5dcb3a45d228d2d84c60e6b77a9` | yes | CI success |
| #54 | `feature/bls-archive-secure-storage-2026` @ `48a617eb592b5db1601781295320d2be70a354b7` | `feature/bls-admin-order-archive-2026` @ `b92d359e4a1c4d894f6ba78fd81a36dcf6642ef8` | no | CI success; highly diverged |
| #56 | `security/auth-session-org-scope-2026` @ `a373c27efcfd1505c4f3afa47f9b541c78caede2` | `feature/bls-ui-modernization-2026` @ `fcb76ddabf75e3751ba708cc4d10c84d4bf982c8` | yes | CI success |
| #57 | `security/audit-log-immutability-2026` @ `333e8b0734fcbc110919ca7c5079380af9b29752` | `feature/bls-ui-modernization-2026` @ `4c8c047f056e085177eb1c109c0f5e5d9eb1b5a3` | yes | CI failed: Alembic model/migration drift |
| #58 | `docs/project-control-center-2026-12` @ `b66912bdf3dd4f933804a45ed3c8a2a0c8a7bca6` | `main` @ `235b99ede0d1c9c79e3ef8f9efd793f60daa8eb2` | yes | CI failed due to baseline failures already on main; docs-only diff |
| #60 | `security/disable-unscoped-legacy-sync-2026-12` @ `71f1c81707afdd5d8c503a579b64df329291c175` | `feature/bls-track-specimen-v2` @ `a88247faad0b39824d10b6c120390ff9d6b38a81` | yes | CI failed: tests; RAM checks among failures |
| #61 | `fix/historical-specimen-label-access-2026-12` @ `dfb3f3b48d59534c8fd74cac71e9c9fdc872fba8` | `feature/bls-track-specimen-v2` @ `18af718bea1a973c0dac1070223ff956076e7552` | yes | CI failed: tests require LAB_ADMIN_PASSWORD |
| #63 | `fix/bls-central-specimen-catalog-governance` @ `6ea190dae4bf8379c9ba16cad9a58e99b7b99ee4` | `feature/bls-track-specimen-v2` @ `9c058f31bc817c80f999cc909439f3c9a1db6cbb` | yes | CI in progress at snapshot |

Closed PRs relevant to the branch graph:
- PR #27 merged into `feature/bls-receipts-staff-ai-2026`, merge commit `8322ff92ff88aaff2a04f016ea85b848ce02e415`; not merged to `main`.
- PR #38 merged into `feature/bls-track-specimen-v2`, merge commit `660fcfdb03225cb72dc2d96350d6c35e84bae0fe`; not merged to `main`.
- PR #55 is closed and not merged; do not treat its branch as accepted.
- PR #58 is documentation-only relative to `main` (one changed file: `docs/PROJECT_CONTROL_CENTER.md`), but its CI failures are inherited from the current main baseline.

## Branch inventory (59)
The `protected` column is the GitHub branch object's classic protection flag at snapshot time.

| Branch | Head SHA | Protected |
|---|---|---|
| `architecture/repository-portfolio-governance-2026-12` | `f0a2b2e529f5a2733f831da32425faae43b31f62` | false |
| `chore/bls-github-automation-oss-2026` | `f9907837fd537e956c64de44daa52e6cc4f51c80` | false |
| `chore/github-free-security-automation-2026` | `13e5d7ce0be2ce831db986f8b350a45ab2f93532` | false |
| `chore/repository-governance-2026-12` | `937553b15855508dded56e37668f6d01ea6398d5` | false |
| `chore/repository-organization-2026-12` | `6121768e4419102a1cc3b7076c7461eb5121a6ff` | false |
| `codex/build-laboratory-transaction-management-system` | `ea115824c29603d3207752f07b848c860ebeac07` | false |
| `codex/build-laboratory-transaction-management-system-56dzhp` | `623416e98dd2e5bad925f47b8ad95a22bfd0e7bd` | false |
| `codex/build-laboratory-transaction-management-system-b65f1o` | `842353a7fc69eac52fadc6d41ee5d8d0a4f27dc9` | false |
| `codex/build-laboratory-transaction-management-system-d8dly0` | `b750990f2d902a36e0c33013269de999f83c1443` | false |
| `codex/build-laboratory-transaction-management-system-l2xf0c` | `4aeb251c27c0c7545c9731127b679e6dfd924b08` | false |
| `codex/build-laboratory-transaction-management-system-mv4uv9` | `9f078368ebb3294dafc6946f1a556a1738b7b9f9` | false |
| `codex/build-laboratory-transaction-management-system-rii0m6` | `23bcb855ed2cd5696b4d27048f489f7fd63b59e5` | false |
| `codex/build-laboratory-transaction-management-system-upys5p` | `e2b1b71876d46837a4fb6ab199ea1bc7c355a3a2` | false |
| `codex/build-laboratory-transaction-management-system-y70j24` | `09fcc4e855824228dda92624674d9d98a9c72f6a` | false |
| `codex/build-laboratory-transaction-management-system-yy3nmv` | `c21f2987437c64d3fd39f329e674b51d664989cb` | false |
| `codex/build-laboratory-transaction-management-system-yz37lz` | `6467bb0aa04cb4dc43df57dbf6880a1fb33d1dce` | false |
| `codex/implement-safe-application-upgrade-governance` | `c79fae9755b0f088b7341e5f6bb6de07bcc34c4c` | false |
| `codex/implement-safe-application-upgrade-governance-hvadqh` | `abbd666a1722dff5cf46b776574e2831f2471879` | false |
| `codex/implement-safe-application-upgrade-governance-sr8kac` | `9e2d74759dae4144b3c7c51244e504d2003fea45` | false |
| `codex/locate-bugs-and-vulnerabilities` | `9fa2bda52c98bf153737465f456d9a8c815da865` | false |
| `codex/locate-bugs-and-vulnerabilities-hvreih` | `8740050786d30921f613bdb1cf5b5171724eb3eb` | false |
| `docs/bls-dr-backup-security-runbook-2026-12` | `6ecdd056417639f59e321d4df9adb5e17630be43` | false |
| `docs/bls-national-health-expansion-2026` | `f65d7d1c0966e20e714416bdb405d3da19addf56` | false |
| `docs/bls-national-health-expansion-v2-2026-12` | `7a20f2d7197c2f63475222537dd5b4e24bdf0cb2` | false |
| `docs/phase-2-security-readiness-plan` | `4e81ad0a762a41a2ddff46aad33c0b8d562e9985` | false |
| `docs/project-control-center-2026-12` | `b66912bdf3dd4f933804a45ed3c8a2a0c8a7bca6` | false |
| `experiment/sqlalchemy-2.1-compat-2026-12` | `04bb45b53df21a69ccb6dbf5771fc1e0ad733b64` | false |
| `feature/bls-admin-order-archive-2026` | `667b733ef9860a40f307f004f6f954e25d7010cf` | false |
| `feature/bls-admin-order-malware-scan-2026` | `fa315cdaa2c5952c919b0071cfea4a9f27f19be2` | false |
| `feature/bls-archive-secure-storage-2026` | `48a617eb592b5db1601781295320d2be70a354b7` | false |
| `feature/bls-clamav-quarantine-2026` | `916f5b802aa20ced7d7d7bf956e12568167a7d68` | false |
| `feature/bls-device-local-ocr-2026` | `2c8727cde25065cfede7def56984f2b2012043c3` | false |
| `feature/bls-receipts-staff-ai-2026` | `6fe9c4e4bd636f66026953c05891b5a0b25387ca` | false |
| `feature/bls-staff-excel-hardening-2026` | `a10cf9b51b2021a9f85437aa285fdc5eab85541e` | false |
| `feature/bls-staff-lifecycle-2026` | `596192a8f7dd8411e9606e1e19a29a2dea67ed06` | false |
| `feature/bls-track-rehabilitation` | `3d46311aa53c91509f596eaf9d1cbb80098000c2` | false |
| `feature/bls-track-specimen-v2` | `9c058f31bc817c80f999cc909439f3c9a1db6cbb` | false |
| `feature/bls-ui-modernization-2026` | `4c8c047f056e085177eb1c109c0f5e5d9eb1b5a3` | false |
| `feature/gula-custody-contract` | `e85eb5c973b24f40d63b398d15d02b4782efdc94` | false |
| `feature/security-dependency-refresh-2026-12` | `4660a8696acb94a3efbaa48379ef8269d7db0712` | false |
| `feature/ui-modernization-ar` | `c6571518cf8eeff06fcfe5d6272af9c31e484323` | false |
| `feature/v1.2.0-dev` | `677e67f6d860e0e763375697f86d44911fe09bec` | false |
| `feature/v1.2.0-ui-modernization` | `97abb36aeda7c8ee33266c7b1b8dbe32b0fec1d3` | false |
| `feature/v1.2.0-ui-modernization-phase2` | `8e425275e48b46965a6b2242f2d5d4e126302014` | false |
| `fix/bls-central-specimen-catalog-governance` | `6ea190dae4bf8379c9ba16cad9a58e99b7b99ee4` | false |
| `fix/bls-tenant-isolation-reports-attachments-2026-12` | `d86224e4e610ace8b353a44c20d12c93b00ff155` | false |
| `fix/bls-tenant-isolation-reports-attachments-v2-2026-12` | `0730a138b20d2d0b4bfc6b9f725d3964fe2b6946` | false |
| `fix/bls-trusted-proxy-chain-2026-12` | `e96b3c259ee18292827ded43561b0625bed83a94` | false |
| `fix/bls-trusted-proxy-chain-v2-2026-12` | `c19c44ba37d417a693309e38fa99537e68a71305` | false |
| `fix/ci-concurrency-event-isolation-2026-12` | `235b99ede0d1c9c79e3ef8f9efd793f60daa8eb2` | false |
| `fix/historical-specimen-label-access-2026-12` | `dfb3f3b48d59534c8fd74cac71e9c9fdc872fba8` | false |
| `fix/legacy-bootstrap-tests-2026-12` | `e32d4560f5d743662d77df9b3d76554368e1d62e` | false |
| `integration/gula-lab-contract-2026-12` | `a25fa59d1f6818575a1974a12acf05acbc1c3c1c` | false |
| `main` | `235b99ede0d1c9c79e3ef8f9efd793f60daa8eb2` | false |
| `security/admin-bootstrap-secret-2026-12` | `d8d55c0c911a9f8d6d1fe646b316c828f81bcb5f` | false |
| `security/audit-log-immutability-2026` | `333e8b0734fcbc110919ca7c5079380af9b29752` | false |
| `security/auth-session-org-scope-2026` | `a373c27efcfd1505c4f3afa47f9b541c78caede2` | false |
| `security/disable-unscoped-legacy-sync-2026-12` | `71f1c81707afdd5d8c503a579b64df329291c175` | false |
| `security/mfa-admin-recovery-2026-12` | `b9ecc2b8788b67181651391537739a851e6fdeea` | false |

## CI and quality blockers verified from job logs
1. PR #26 and PR #28: Nginx configuration fails with duplicate `proxy_pass` directive at generated `default.conf:77`.
2. PR #29 ClamAV Integration: the job imports application DB models but does not install SQLAlchemy; fails with `ModuleNotFoundError: No module named 'sqlalchemy'`. The main PR #29 CI otherwise passed.
3. PR #57: Alembic drift test detects `audit_logs.chain_sequence` nullability mismatch and missing unique index `uq_audit_logs_chain_sequence`.
4. PR #58 and current main baseline: resource threshold test failures, Alembic target not up to date, Python dependency audit findings, and frontend audit findings. These are baseline issues, not proof that the docs-only PR introduced code defects.
5. PR #60: test job failed (five failures; at least two low-hardware memory checks report ~200.9 MB against <200 MB).
6. PR #61: tests fail because `LAB_ADMIN_PASSWORD` is not set in test environment. Production behavior must remain fail-closed while tests are configured explicitly.
7. PR #26 backend/frontend/lint/test jobs passed; container build/Compose validation failed at Nginx.
8. PR #23, #25, #32, #34, #35, #36, #37, #39, #40, #41, #44, #45, #46, #49, #50, #54 and #56 had successful CI runs for their recorded heads. PR #45 Dependency Review was skipped; PR #41 ClamAV Integration passed; PR #44 CodeQL passed. PR #63 CI was still running at snapshot.

## Review state
- PR #23: 6 inline threads, all resolved. Codex summary is stale (reviewed SHA `1b991a7...`, status failed with findings) versus current head `9c058f31...`.
- PR #25: 11 inline threads, all resolved. Latest Codex summary is stale versus current head and reports failed/unresolved findings.
- PR #26: 9 inline threads, all resolved. Latest Codex summary is stale versus current head and reports failed/unresolved findings.
- PR #29: 11 inline threads, all resolved. Latest Codex summary is stale versus current head and reports failed/unresolved findings.
- PR #32: 9 inline threads, all resolved. Latest Codex summary is stale versus current head and reports failed/unresolved findings.
- PR #34: no inline threads returned; latest Codex summary is stale versus current head.
- PR #35 and #37: no inline review threads returned; no fresh Codex review receipt found in the inspected discussion.
- Resolved inline threads do not prove that the current head has a clean review. Fresh reviews are required after branch reconciliation.

## Branch divergence / integration risks
- `main` → PR #23 branch: 424 ahead / 4 behind, 123 files in compare; merge base is the original main SHA.
- PR #23 → PR #25: diverged 136 ahead / 186 behind; 63 changed files. High-risk overlap includes API, reports, specimens, sync, transactions, RBAC, schemas, services and docs.
- PR #23 → PR #26: diverged 81 ahead / 1 behind; 21 changed files. Shared files include organizations, specimens, users, security, frontend API and staff pages.
- PR #23 → PR #34: diverged 3 ahead / 1 behind; 5 files.
- PR #23 → PR #35: diverged 3 ahead / 1 behind; 5 files.
- PR #23 → PR #37: diverged 10 ahead / 1 behind; 4 files.
- PR #23 → PR #39: diverged 7 ahead / 1 behind; requirements file only.
- PR #23 → PR #40: diverged 41 ahead / 1 behind; 14 documentation/governance files.
- PR #23 → PR #60: diverged 2 ahead / 6 behind; 2 files.
- PR #23 → PR #61: diverged 2 ahead / 2 behind; specimens API and tests.
- PR #23 → PR #49: diverged 66 ahead / 1 behind; 14 files, including auth, RBAC, MFA migration and recovery service.
- PR #23 → PR #46: diverged 19 ahead / 1 behind; contract documentation only.
- PR #23 → PR #50: diverged 41 ahead / 1 behind; governance documentation and policy.
- PR #25 → PR #56: diverged 15 ahead / 1 behind; auth, organization access and session revocation.
- PR #25 → PR #57: diverged 14 ahead / 1 behind; audit model, migration, audit service and tests.
- PR #29 → PR #54: diverged 32 ahead / 292 behind; 23 files. Do not merge or update automatically.
- PR #29 → PR #32: PR #32 is based directly on PR #29 head at snapshot.
- PR #26 → PR #28 → PR #29 is the staff lifecycle/archive dependency chain.
- PR #32 → PR #41 → PR #45 is the OCR/security automation/ClamAV dependency chain.
- PR #63 is a new governance change based directly on the current PR #23 head; CI was still in progress.

## Phase 2 preparation (not started)
Recommended execution order after explicit authorization:
1. Establish a reviewed integration baseline from the PR #23 line without changing `main`; reconcile the four harmless main-history commits only after proving exact tree equality.
2. Resolve the main CI baseline: Alembic drift, low-memory test measurement stability, Python dependency findings and frontend dependency findings. Upgrade only after compatibility and lockfile verification.
3. Fix shared Nginx upload locations once in the common integration base, then re-run PR #26/#28 container validation.
4. Repair ClamAV integration environment dependency installation; preserve fail-closed upload behavior.
5. Reconcile and validate migrations for audit immutability (PR #57) before accepting any DB upgrade path.
6. Fix test configuration for explicit admin bootstrap secret; do not add a default password or weaken production guard.
7. Fresh security/code review on current heads, then reconcile PR #25/#26 and remaining branches in dependency order using a dedicated integration branch.
8. No merge to `main`, no production deployment, and no real health data until all gates pass.

## Phase 1 completion criteria
- Branch names and exact head SHAs captured.
- Open PR heads/bases/status captured.
- Current CI results and verified failure causes captured.
- Branch divergence and review freshness risks captured.
- No application code, production data, or `main` content changed by this audit.
