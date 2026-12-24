# Branch and pull request inventory — 2026-12-24

This is a point-in-time inventory. Re-query GitHub before any branch deletion, retargeting or merge. Counts below were refreshed after the repository work on 2026-12-24.

## Repository snapshot

- Default branch: `main`
- Active BLS integration lane: `feature/bls-track-specimen-v2`
- Branch count observed: **48**
- Open PRs observed: **18**
- Branches not represented by an open PR head (excluding `main`): **29**
- Repository rulesets observed: none
- Main branch protection: not confirmed/enabled in the observed ruleset snapshot
- Historical root Markdown files: 121; 102 report/history files are catalogued in [the archive index](archive/README.md) and remain at their original paths for link compatibility.

## Open PR graph

| PR | Head | Base | Workstream | Current handling |
|---:|---|---|---|---|
| #23 | `feature/bls-track-specimen-v2` | `main` | BLS core | Integration lane; Draft. Latest recorded CI was green on an earlier head; current head must pass all release gates. |
| #25 | `feature/bls-ui-modernization-2026` | BLS integration | UI modernization | Latest recorded CI passed on its recorded head, but base is stale and overlaps current specimen/RBAC/security files. Requires manual reconciliation; do not blind-rebase. |
| #26 | `feature/bls-receipts-staff-ai-2026` | BLS integration | Receipts/staff AI | Stale base with overlapping specimen, RBAC, organization and user files; reconcile before retesting. |
| #28 | `feature/bls-staff-lifecycle-2026` | PR #26 | Staff lifecycle | Stacked; update only after #26 is reconciled. |
| #29 | `feature/bls-admin-order-archive-2026` | PR #28 | Administrative order archive | Stacked; malware scanning/quarantine acceptance remains required. |
| #32 | `feature/bls-device-local-ocr-2026` | PR #29 | Device-local OCR | Stacked; offline language assets, device validation and parent sync remain required. |
| #34 | `fix/bls-trusted-proxy-chain-v2-2026-12` | BLS integration | Trusted proxy | Synced to latest core; exact-head CI required, plus live ingress spoofing and subnet validation. |
| #35 | `fix/bls-tenant-isolation-reports-attachments-v2-2026-12` | BLS integration | Tenant isolation | Synced to latest core; exact-head CI and API-wide IDOR review required. |
| #36 | `docs/bls-national-health-expansion-v2-2026-12` | BLS integration | National expansion docs | Synced to latest core; documentation only, not release evidence. |
| #37 | `docs/bls-dr-backup-security-runbook-2026-12` | BLS integration | Backup/DR docs | Synced to latest core; no production backup/restore evidence yet. |
| #38 | `feature/security-dependency-refresh-2026-12` | BLS integration | Dependencies and MFA key rotation | Synced to latest core; exact-head CI and human security review required. |
| #39 | `experiment/sqlalchemy-2.1-compat-2026-12` | PR #38 | SQLAlchemy 2.1 experiment | Synced to current PR #38; isolated experiment must not block the 2.0 security refresh. |
| #40 | `chore/repository-governance-2026-12` | BLS integration | Repository organization | Synced to latest core; documentation link tests and exact-head CI required. |
| #41 | `chore/bls-github-automation-oss-2026` | PR #32 | GitHub automation | Stacked; review permissions, workflow token scopes and parent sync before acceptance. |
| #44 | `chore/github-free-security-automation-2026` | PR #25 | Security automation | Stacked on the UI branch; review workflow scopes and reconcile after #25. |
| #45 | `feature/bls-clamav-quarantine-2026` | PR #41 | Malware scanning/quarantine | Stacked; verify quarantine isolation, fail-closed behavior and malware test corpus. |
| #46 | `integration/gula-lab-contract-2026-12` | `main` | GULA integration contract | Separate integration lane; preserve separation from BLS specimen workflow. |
| #49 | `security/mfa-admin-recovery-2026-12` | PR #38 | Two-person MFA recovery | Stacked on #38; exact-head CI pending, manual notification only, distributed per-endpoint rate limits and operational drill remain gates. |

## Non-PR branch classification

### No unique commits against the current BLS integration lane — 23 cleanup candidates

The following branches were compared against the current integration head and showed no unique commits (they are behind/contained by the integration history):

- `chore/repository-organization-2026-12`
- `codex/build-laboratory-transaction-management-system`
- `codex/build-laboratory-transaction-management-system-56dzhp`
- `codex/build-laboratory-transaction-management-system-b65f1o`
- `codex/build-laboratory-transaction-management-system-d8dly0`
- `codex/build-laboratory-transaction-management-system-l2xf0c`
- `codex/build-laboratory-transaction-management-system-mv4uv9`
- `codex/build-laboratory-transaction-management-system-rii0m6`
- `codex/build-laboratory-transaction-management-system-upys5p`
- `codex/build-laboratory-transaction-management-system-y70j24`
- `codex/build-laboratory-transaction-management-system-yy3nmv`
- `codex/build-laboratory-transaction-management-system-yz37lz`
- `codex/implement-safe-application-upgrade-governance`
- `codex/implement-safe-application-upgrade-governance-hvadqh`
- `codex/implement-safe-application-upgrade-governance-sr8kac`
- `codex/locate-bugs-and-vulnerabilities`
- `codex/locate-bugs-and-vulnerabilities-hvreih`
- `feature/bls-track-rehabilitation`
- `feature/gula-custody-contract`
- `feature/ui-modernization-ar`
- `feature/v1.2.0-dev`
- `feature/v1.2.0-ui-modernization`
- `feature/v1.2.0-ui-modernization-phase2`

These are safe candidates for cleanup from a commit-reachability perspective, but no branch was deleted. Deletion is deferred for maintainer approval and a final check for external references.

### Unique commits — preserve and classify before any cleanup

- `docs/bls-national-health-expansion-2026`: 2 unique commits; superseded by PR #36, verify before deletion.
- `feature/bls-admin-order-malware-scan-2026`: substantial unique work; overlaps the administrative-order archive and malware-scanning workstreams.
- `feature/bls-archive-secure-storage-2026`: substantial unique work; diverges from the malware-scan branch (35 commits ahead / 11 behind in the observed comparison). Do not merge without a deliberate feature reconciliation.
- `feature/bls-staff-excel-hardening-2026`: unique staff-import hardening work; compare with PR #26 before deciding whether to port or retire.
- `fix/bls-tenant-isolation-reports-attachments-2026-12`: 7 unique commits; superseded by PR #35 v2.
- `fix/bls-trusted-proxy-chain-2026-12`: 5 unique commits; superseded by PR #34 v2.

Before classifying any unique branch:
1. Compare its merge base and unique commits against the current integration branch and its replacement PR.
2. Search open and closed PRs for its head SHA.
3. Inspect unique code, migrations, assets, workflow permissions and documentation.
4. Port only changes that are not already present in the replacement branch.
5. Delete only after the owner approves and all useful changes are safely retained.

## Immediate repository hygiene findings

- New maintained documentation has a canonical home under `docs/`; root-level report migration is deferred until inbound links are audited.
- The archive index catalogues the historical root reports without moving or deleting them.
- A Markdown link validator and repository-level regression test were added; the exact-head CI result is still required.
- GitHub rulesets were not configured in the observed repository settings. The owner should enable protection for `main`, require PR reviews, dismiss stale approvals on new commits, require exact-head CI checks, and block force pushes/deletions.
- Do not enable auto-merge for security-sensitive PRs until human review and operational gates are complete.
- No branch deletion or production deployment was performed during this inventory refresh.

## Reconciliation rule

Update this inventory only with live GitHub data. Never infer branch deletion safety from age, naming, lack of a PR or an old CI run.
