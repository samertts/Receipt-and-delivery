# Branch and pull request inventory — 2026-12-24

This is a point-in-time inventory, not a permanent list. Re-query GitHub before any branch deletion, retargeting or merge.

## Repository snapshot

- Default branch: main
- Active BLS integration lane: feature/bls-track-specimen-v2
- Branch count observed: 43
- Open PRs observed: 13
- Repository rulesets observed: none
- Main branch protection: not confirmed/enabled in the observed ruleset snapshot

## Open PR graph

| PR | Head | Base | Workstream | Current handling |
|---:|---|---|---|---|
| #23 | feature/bls-track-specimen-v2 | main | BLS core | Integration lane; keep Draft until all core gates pass |
| #34 | fix/bls-trusted-proxy-chain-v2-2026-12 | BLS integration | Trusted proxy | Requires live ingress spoofing and subnet validation |
| #35 | fix/bls-tenant-isolation-reports-attachments-v2-2026-12 | BLS integration | Tenant isolation | Continue API-wide IDOR review |
| #36 | docs/bls-national-health-expansion-v2-2026-12 | BLS integration | National expansion docs | Documentation only; separate from release evidence |
| #37 | docs/bls-dr-backup-security-runbook-2026-12 | BLS integration | Backup/DR docs | No production backup/restore evidence yet |
| #38 | feature/security-dependency-refresh-2026-12 | BLS integration | Dependencies and MFA key rotation | Exact-head full CI and dependency exception review |
| #39 | experiment/sqlalchemy-2.1-compat-2026-12 | PR #38 head | SQLAlchemy 2.1 experiment | Isolated; must not block security refresh |
| #40 | chore/repository-governance-2026-12 | BLS integration | Repository organization | Documentation, templates and repository hygiene; Draft pending exact-head CI |
| #25 | feature/bls-ui-modernization-2026 | BLS integration | UI modernization | Backend CI failures must be resolved before review |
| #26 | feature/bls-receipts-staff-ai-2026 | BLS integration | Receipts/staff | Parent of stacked PR chain |
| #28 | feature/bls-staff-lifecycle-2026 | PR #26 head | Staff lifecycle | Stacked; review after parent |
| #29 | feature/bls-admin-order-archive-2026 | PR #28 head | Administrative order archive | Malware scanning/quarantine gap remains |
| #32 | feature/bls-device-local-ocr-2026 | PR #29 head | Device-local OCR | Stacked; offline language assets and device validation remain |

## Non-PR branches

Other branches were present, including legacy Codex-generated branches, older UI/release branches, previous security-fix branches and GULA custody work. The 29 branches not represented by an open PR head require individual commit comparison and owner classification; they were not deleted or force-updated. The scratch branch chore/repository-organization-2026-12 has no open PR and must be checked for unique commits before removal.

Before classifying any such branch:
1. Compare its merge base and unique commits against the current BLS integration branch.
2. Search open and closed PRs for its head SHA.
3. Check whether its commits are ancestors of a merged commit or duplicated in a replacement branch.
4. Inspect unique code, migrations, assets and docs.
5. Mark it active, superseded, merged, abandoned or needs-owner-review.
6. Delete only after the owner approves and the relevant changes are safely retained.

## Immediate repository hygiene findings

- The integration snapshot has 121 top-level Markdown files, including historical reports.
- New maintained docs have a canonical home under docs/.
- Root-level report migration is deferred until inbound links are audited.
- GitHub rulesets were not configured in the observed repository settings. The owner should enable protection for main, require PR reviews, dismiss stale approvals on new commits, require exact-head CI checks and block force pushes/deletions.
- Do not enable auto-merge for security-sensitive PRs until human review and operational gates are complete.

## Reconciliation rule

Update this inventory only with live GitHub data. Never infer branch deletion safety from age, naming, lack of a PR or an old CI run.
