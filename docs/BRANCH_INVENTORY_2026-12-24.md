# Branch and pull request inventory — 2026-12-25

Point-in-time inventory from the GitHub API. Re-query before any branch deletion, retargeting or merge.

## Repository snapshot

- Default branch: `main`
- Active BLS integration lane: `feature/bls-track-specimen-v2`
- Branches observed: **50**
- Open pull requests observed: **19**
- Branches without an open PR head, excluding `main`: **30**
- The security/dependency refresh PR #38 was merged into the BLS integration lane on 2026-12-25. Its source branch remains in GitHub.
- Ruleset / branch protection status: not confirmed as enabled. A repository owner must configure this in GitHub settings.
- Historical root reports remain in place. They are catalogued in [the archive index](archive/README.md); no historical file was moved or deleted.

## Open PR inventory

| PR | Head | Base | Workstream | Current handling |
|---:|---|---|---|---|
| #23 | `feature/bls-track-specimen-v2` | `main` | BLS specimen core | Main integration lane; latest exact-head CI is still running. Keep Draft and do not merge until all release blockers are evidenced. |
| #25 | `feature/bls-ui-modernization-2026` | BLS integration | UI modernization | 180 commits behind / 136 ahead and 63 changed files; split frontend-only work from backend/security/docs before any rebase. Earlier CI is stale. |
| #26 | `feature/bls-receipts-staff-ai-2026` | BLS integration | Receipts, staff and Excel assistant | Stacked follow-on work; reconcile against current core before acceptance. |
| #28 | `feature/bls-staff-lifecycle-2026` | PR #26 | Staff lifecycle | Stacked on #26; do not retarget independently. |
| #29 | `feature/bls-admin-order-archive-2026` | PR #28 | Administrative order archive | Stacked; attachment malware scanning and quarantine remain required. |
| #32 | `feature/bls-device-local-ocr-2026` | PR #29 | Device-local OCR | Stacked; offline language assets and real-device validation remain required. |
| #34 | `fix/bls-trusted-proxy-chain-v2-2026-12` | BLS integration | Trusted proxy chain | Static CI is not live ingress proof; subnet collision and spoofed-header tests remain deployment gates. |
| #35 | `fix/bls-tenant-isolation-reports-attachments-v2-2026-12` | BLS integration | Tenant isolation | Continue full API/export/attachment/background-job IDOR review. |
| #36 | `docs/bls-national-health-expansion-v2-2026-12` | BLS integration | National expansion documentation | Documentation only; does not provision Cloudflare or national infrastructure. |
| #37 | `docs/bls-dr-backup-security-runbook-2026-12` | BLS integration | Backup and disaster recovery | Documentation only; backup agent, WAL archive, secondary replica and restore drill are not proven. |
| #39 | `experiment/sqlalchemy-2.1-compat-2026-12` | BLS integration | SQLAlchemy 2.1 experiment | Dependency-only experiment is synced to current BLS base; exact-head CI is queued. Keep isolated and do not replace SQLAlchemy 2.0.59 without explicit compatibility review. |
| #40 | `chore/repository-governance-2026-12` | BLS integration | Repository organization | Synced to current integration; exact-head CI is queued. No branch/report deletion performed. |
| #41 | `chore/bls-github-automation-oss-2026` | PR #32 | GitHub automation and OSS provenance | Stacked on OCR; review workflow permissions and provenance evidence. |
| #44 | `chore/github-free-security-automation-2026` | PR #25 | Security automation | Stacked on UI modernization; reconcile after #25 and review token scopes. |
| #45 | `feature/bls-clamav-quarantine-2026` | PR #41 | ClamAV quarantine | Parent PR #41 has advanced; this branch is stale and not mergeable. Reconcile the overlapping scanner, workflow and security docs before acceptance. |
| #46 | `integration/gula-lab-contract-2026-12` | BLS integration | GULA LIS integration contract | Separate integration lane; preserve BLS specimen-custody boundary and contract versioning. |
| #49 | `security/mfa-admin-recovery-2026-12` | BLS integration | Two-person MFA recovery | Stacked; verify API/migration, dual approval, replay prevention, expiry and audit tests. |
| #50 | `architecture/repository-portfolio-governance-2026-12` | BLS integration | Repository portfolio governance | Separate policy PR; no repository consolidation or code movement implied. |
| #54 | `feature/bls-archive-secure-storage-2026` | PR #29 | Secure archive storage | Backend/frontend/tests/lint passed on its last run; container validation is running after the duplicate Nginx fix. Still based on an old #29 snapshot and overlaps nine files; do not merge before reconciliation. |


## Dependency graph

```text
main
├── PR #23: BLS specimen core
│   ├── PR #25: UI modernization
│   │   └── PR #44: security automation
│   ├── PR #26: receipts and staff
│   │   └── PR #28: staff lifecycle
│   │       └── PR #29: admin order archive
│   │           ├── PR #32: device-local OCR
│   │           │   └── PR #41: GitHub automation / OSS provenance
│   │           │       └── PR #45: ClamAV quarantine
│   │           └── PR #54: secure archive storage
│   ├── PR #34: trusted proxy
│   ├── PR #35: tenant isolation
│   ├── PR #36: national expansion docs
│   ├── PR #37: backup / DR docs
│   ├── PR #38: security refresh (merged 2026-12-25)
│   ├── PR #39: SQLAlchemy 2.1 experiment (isolated dependency-only branch)
│   └── PR #49: two-person MFA recovery
│   └── PR #40: repository governance
├── PR #46: GULA integration contract (now based on BLS integration)
├── PR #50: repository portfolio governance (now based on BLS integration)

```

The graph describes current PR base relationships, not a recommendation to merge all branches. PR #38 is already merged into the BLS integration lane; its source branch remains as historical lineage for stacked PRs.

## Closed / superseded PRs

| PR | Head branch | Outcome |
|---:|---|---|
| #55 | `security/admin-bootstrap-secret-2026-12` | Closed as superseded on 2026-12-25. Fail-closed bootstrap code, `.env.example`, README/SECURITY guidance and regression tests are present in the BLS integration tree; exact blob hashes were compared. The branch is retained, not deleted. |

## Base-branch normalization

PRs #39, #46, #49 and #50 were moved from `main` or the retired security-refresh parent to the active BLS integration lane after their changes were preserved on top of the current integration tree. PR #40 is also synchronized to that lane. This reduces drift and ensures these workstreams validate against the same current product baseline. The PRs remain Draft.

PR #54 remains stacked on PR #29 and has a dependency fix for `cryptography`; however, its archive implementation overlaps with newer changes in PR #29. Do not merge either archive branch until the two implementations are reconciled and one canonical design is selected.

PR #41 and PR #44 both modify GitHub security automation and provenance controls (including Dependabot/CodeQL/SECURITY-related files). PR #41 is stacked on the OCR chain and has a current parent; PR #44 is stacked on stale PR #25. Reconcile overlapping workflow definitions and security documentation before merging either set twice; PR #44 must first be separated from the stale UI branch.

## Branches without an open PR

There are 29 branches without an open PR head (excluding `main`). This inventory does not classify them as deletable. They include legacy Codex-generated branches, older feature branches, superseded v1.2 branches, prior security-fix branches, and the merged PR #38 source branch.

Before deletion, each branch must be compared against the integration lane and any replacement PR. Confirm:
1. All unique commits are either merged or intentionally abandoned.
2. No migrations, workflows, assets, documentation or release artifacts exist only on that branch.
3. No open/closed PR or external automation references it.
4. A maintainer explicitly approves deletion.

No branch was deleted, force-pushed or retargeted during this inventory refresh.

## Repository hygiene and release controls

- New maintained documentation belongs under `docs/`; root historical report migration remains separate until inbound links are audited.
- The archive index records historical reports but does not certify them as current BLS-Track evidence.
- Repository governance adds PR/issue templates and documentation-link regression tests.
- GitHub rulesets were not confirmed as active. Configure required reviews, dismiss stale approvals, exact-head required checks, and restrictions on force-push/deletion for `main`.
- Do not enable auto-merge for security-sensitive or stacked PRs.
- Keep all release and production-readiness claims tied to exact commit, environment, reproducible tests, approver and field evidence.
