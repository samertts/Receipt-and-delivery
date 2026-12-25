# Repository governance and engineering workflow
# حوكمة المستودع وسير العمل الهندسي

**Status:** Adopted repository working policy  
**Scope:** BLS-Track specimen receipt, transfer, delivery and chain-of-custody system  
**Snapshot date:** 2026-12-24

## 1. Product boundary

The active product is BLS-Track: a specimen tracking and custody workflow across primary health centres, sectors and public-health laboratories.

It is not a LIMS, laboratory analyser system, clinical record, diagnostic system or national patient record. The legacy PySide6/SQLite application remains a separate compatibility track until a formal retirement or migration decision is approved.

Do not mix legacy desktop changes with BLS-Track API/PWA changes in one pull request unless a documented cross-product contract requires it.

## 2. Canonical repository layout

| Path | Responsibility | Rule |
|---|---|---|
| backend/app/ | FastAPI application, domain and API modules | Keep business rules out of route handlers |
| backend/alembic/ | PostgreSQL schema migrations | Forward-only for data-bearing production migrations |
| backend/tests/ | Backend, API, authorization and integration tests | Regression tests required for defects |
| frontend/src/ | Vue PWA, views, components and client state | No authorization decisions trusted from client |
| frontend/tests/ | Frontend unit and integration tests | Include accessibility and RTL coverage where relevant |
| lab_system/ | Legacy PySide6 desktop client | Treat as a separate product track |
| tests/ | Legacy desktop test suite | Do not conflate with backend test coverage |
| deploy/, docker-compose*.yml | Deployment and infrastructure definitions | No production secrets in repository |
| scripts/ | Maintainer and migration utilities | Destructive tools must default to dry-run |
| docs/ | Maintained architecture, security, operations, product and ADR documents | Group new documents by topic |
| docs/archive/ | Historical reports and superseded artifacts | Never present archived reports as current certification |
| .github/workflows/ | CI, dependency automation and repository automation | Pin and review action/runtime upgrades |
| .github/ISSUE_TEMPLATE/ | Structured issue intake | Use reproducible, privacy-safe reports |
| .github/PULL_REQUEST_TEMPLATE.md | Pull request acceptance checklist | Required for every code/documentation change |

### Root directory policy

The root is reserved for README.md, CONTRIBUTING.md, SECURITY.md, LICENSE, CHANGELOG.md, VERSION, and core entry-point references commonly expected at root, such as API.md, ARCHITECTURE.md, AGENTS.md and CONSTITUTION.md.

New audit reports, certification claims, benchmarks, release evidence and implementation notes must not be added to the root. They belong in a dated, scoped subdirectory under docs/.

Existing root-level historical reports are not bulk-moved by this policy change because internal Markdown links and external references have not yet been exhaustively audited. They are historical artifacts, not current product status. Move them only in a dedicated migration PR that preserves links or adds compatibility stubs.

## 3. Branch model

### Stable and integration lanes

- main: stable, reviewed, releasable history only. No direct development commits.
- feature/bls-track-specimen-v2: current BLS integration lane while PR #23 is still open. It is not a production branch.
- feature/*, fix/*, security/*, docs/*, chore/*: one bounded workstream each.
- experiment/*: time-boxed compatibility experiments; never a dependency of release unless accepted through a separate PR.
- release/*: release candidate branches only after all release gates are met.

### Current stacked work

The current PR graph is a planning snapshot. Re-check live PR base/head SHAs and exact-head CI before changing a base or merging.

Core integration:
- PR #23: feature/bls-track-specimen-v2 -> main.
- PRs #34, #35, #36, #37 and #38 target the BLS integration lane.
- PR #39 is a SQLAlchemy 2.1 experiment based on the security refresh; it must not block that refresh.

Separate feature stack:
- PR #25 UI modernization targets the BLS integration lane; PR #44 security automation is stacked on PR #25.
- PR #26 staff/receipts targets the BLS integration lane.
- PR #28 staff lifecycle is stacked on PR #26.
- PR #29 administrative order archive is stacked on PR #28.
- PR #32 device-local OCR is stacked on PR #29; PR #41 GitHub automation is stacked on PR #32; PR #45 ClamAV quarantine is stacked on PR #41.
- PR #46 GULA integration contract is an independent main-based workstream.
- PR #49 two-person MFA recovery is stacked on PR #38.
- PR #40 repository governance targets the BLS integration lane.

The #25/#26 feature branches contain overlapping backend files with the latest core changes. They require deliberate file-by-file reconciliation; do not force a blind rebase. PRs #34–#38 and #40 have been synchronized to the current BLS core; PR #39 and #49 have been synchronized to the current PR #38 head. Exact-head CI remains required.

This graph does not imply that every PR should merge. Each branch must pass its own tests and review.

### Branch naming

Use lowercase kebab-case:
- feature/<short-domain>-<scope>
- fix/<short-defect>
- security/<short-control> or fix/security-<short-control>
- docs/<short-topic>
- chore/<short-maintenance>
- integration/<short-contract> for cross-system integration contracts
- architecture/<short-decision> for architecture and portfolio proposals
- experiment/<technology>-<compatibility>
- release/<semver>

Avoid dates unless parallel work requires a unique name.

### Branch lifecycle

1. Every active branch must map to an open PR, a documented issue, or an explicitly time-boxed experiment.
2. Do not delete a branch merely because it has no open PR. First compare it with the integration lane, inspect unique commits and verify whether it contains unmerged work.
3. Close superseded PRs only after confirming the replacement contains all intended changes.
4. Delete merged/obsolete branches only after merge SHA and retained commit history are verified.
5. Never force-push a shared branch. Use a new branch for a rewrite.
6. Avoid parallel writes to the same file. Split work by bounded files or coordinate a single owner.

## 4. Pull request rules

Every PR must:
- Have one clear purpose and a bounded file scope.
- Declare its base branch and, if stacked, its parent PR.
- Include tests for bug fixes and security controls.
- State migrations, data compatibility, offline implications and rollback steps.
- Identify changes affecting tenant scope, attachments, audit, custody or authentication.
- Stay Draft while CI, security review or operational evidence is incomplete.
- Pass CI on the exact current head SHA; an earlier green run does not count.
- Receive human maintainer review before merge.

Never merge solely because GitHub reports mergeable=true. Check all required jobs and review the actual diff.

## 5. Test and release evidence

Minimum automated gates:
- Backend tests and coverage.
- Frontend tests, build and npm audit.
- Ruff, Bandit and pip-audit.
- Alembic fresh install and drift check.
- PostgreSQL least-privilege and append-only custody tests.
- Valkey rate-limit integration tests.
- Docker Compose configuration and container build.
- Trusted proxy tests where proxy configuration changes.
- Cross-organization negative tests for every affected API, report, attachment, background job and sync surface.

Production gates are separate from CI:
- Approved PHC/NBS/DBS form versions.
- Verified backup and isolated restore at the secondary site.
- Live proxy spoofing and network segmentation validation.
- Device loss/revocation and offline recovery drills.
- Signed field acceptance from the Directorate and laboratory owners.
- Measured load and recovery targets.
- Incident response, support ownership and rollback rehearsal.

Do not claim production readiness until all applicable gates have evidence.

## 6. Security and data handling

- Use synthetic data in development, CI and screenshots.
- Never commit patient data, credentials, private keys, database dumps or real attachment files.
- Do not put patient identifiers or clinical content in logs, issue descriptions or PR comments.
- Keep authorization server-side. Client-supplied organization/facility IDs never expand access.
- Keep custody and audit history append-only; corrections are new attributable events.
- Treat OCR, file parsing and barcode input as untrusted input.
- Keep secrets out of frontend bundles and build logs.
- Maintain least-privilege database roles and private data-network boundaries.

## 7. Documentation and decision records

- docs/README.md is the navigation index.
- ADRs live in docs/adr/ or an established root ADR path where compatibility requires it.
- New operational runbooks live in docs/operations/.
- Security threat models, access plans and exceptions live in docs/security/.
- Deployment procedures live in docs/deployment/.
- Performance baselines live in docs/performance/.
- Historical reports live in docs/archive/ after link-preserving migration.
- Every evidence report includes date, branch, commit SHA, test/environment, measured result, scope, limitations, owner and approval status.

## 8. Repository cleanup plan

The repository snapshot contains 48 branches, 18 open PRs and 121 top-level Markdown files, including historical reports. Of the 29 branches not represented by an open PR head, 23 have no unique commits against the BLS integration lane and are cleanup candidates; six retain unique commits and require owner review. No branch was deleted. Cleanup is staged to avoid destroying parallel work:

1. Establish this governance and documentation index.
2. Map all open PRs to the branch graph and verify exact-head CI.
3. Identify branches with no open PR; compare commits and classify as active, merged, superseded, abandoned or needs-owner-review.
4. Archive root-level historical reports in a dedicated migration with link preservation.
5. Consolidate duplicate docs only after content comparison and inbound-link audit.
6. Enable GitHub branch protection/rulesets for main and required CI checks through repository settings.
7. Remove obsolete branches only after a verified archive/merge record.

GitHub rulesets were not configured in the repository snapshot. The repository owner must enable protection in GitHub settings; documentation cannot enforce it.

## 9. Change control

This document is the working repository policy for BLS-Track. Changes to product scope, stable branch policy, data classification or release gates require a reviewed PR and an ADR when the decision has lasting architectural impact.
