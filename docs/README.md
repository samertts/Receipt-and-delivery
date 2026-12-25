# BLS-Track documentation index
# فهرس توثيق BLS-Track

This directory is the canonical home for maintained product, architecture, security, deployment and operational documentation.

## Start here

| Audience | Document | Purpose |
|---|---|---|
| Everyone | [Repository governance](REPOSITORY_GOVERNANCE.md) | Repository structure, branch policy, PR lifecycle and release evidence |
| Maintainers | [Branch and PR inventory](BRANCH_INVENTORY_2026-12-24.md) | Live snapshot of branch stacks, open PRs and cleanup safeguards |
| Product and operations | [Current release status](BLS_TRACK_CURRENT_RELEASE_STATUS.md) | What is implemented, what is not, and current release blockers |
| Operations | [BLS operations](BLS_TRACK_OPERATIONS.md) | Hosting, offline limits, recovery, security and pilot sequence |
| Laboratory owners | [Form catalog](BLS_TRACK_FORM_CATALOG.md) | Form ownership, versioning and approval status |
| Institutional onboarding | [Institutional onboarding](BLS_TRACK_INSTITUTIONAL_ONBOARDING.md) | Organization hierarchy and onboarding requirements |
| Technical team | [Architecture](../ARCHITECTURE.md) | System architecture and boundaries |
| API consumers | [API reference](../API.md) | HTTP API contract |
| Contributors | [Contributing](../CONTRIBUTING.md) | Local development and contribution workflow |
| Maintainers | [Branch inventory](BRANCH_INVENTORY_2026-12-24.md) | Live PR graph, branch disposition and cleanup candidates |

## Security and privacy

| Document | Purpose |
|---|---|
| [Threat model](security/THREAT_MODEL.md) | Assets, trust boundaries, threats and controls |
| [Access matrix and IDOR plan](security/ACCESS_MATRIX_AND_IDOR_TEST_PLAN.md) | Role and tenant isolation test requirements |
| [Dependency risk acceptance](security/DEPENDENCY_RISK_ACCEPTANCE.md) | Temporary dependency exceptions and compensating controls |
| [Security exception register](security-exceptions.md) | Explicit, time-bounded accepted risks |
| [MFA TOTP ADR](ADR-004-MFA-TOTP.md) | MFA design decisions |
| [Security audit](SECURITY_AUDIT.md) | Security review process and evidence |

A documented control is not proof that it is deployed or field-tested. The current release status remains the source of truth for implementation and acceptance.

## Deployment and resilience

- [BLS operations](BLS_TRACK_OPERATIONS.md)
- [Backup and recovery guide](../BACKUP_AND_RECOVERY_GUIDE.md)
- [Windows build](WINDOWS_BUILD.md)
- [Auto updater](AUTO_UPDATER.md)
- [Deployment guide](../DEPLOYMENT_GUIDE.md)
- [Rollback checklist](../rollback_checklist.md)

## Product and integration

- [Device integration](../DEVICE_INTEGRATION.md)
- [GULA sample custody contract](integration/GULA_SAMPLE_CUSTODY_CONTRACT.md)
- [Feature research](feature-research.md)
- [UI/UX implementation](ui-ux/UI_UX_IMPLEMENTATION.md)
- [UI audit](ui-audit/UI_AUDIT_FINAL.md)

## Architecture decision records

- [ADR-001 Tenant isolation](adr/ADR-001-tenant-isolation.md)
- [ADR-002 Backend migrations](adr/ADR-002-backend-migrations.md)
- [ADR-003 Local data encryption](adr/ADR-003-local-data-encryption.md)
- [ADR-004 MFA TOTP](ADR-004-MFA-TOTP.md)

ADRs are immutable decision records. Create a superseding ADR for a changed decision and link both records.

## Historical reports

The repository contains historical certification, benchmark, CI and readiness reports from earlier desktop and platform iterations. They are retained as historical evidence and must not be treated as current BLS-Track certification.

See [Historical report policy](archive/README.md).

## Documentation rules

1. New maintained documentation belongs under docs/, grouped by topic.
2. Keep only entry-point documents and contributor essentials at repository root.
3. Every status report must include date, exact branch/commit SHA, scope, evidence and limitations.
4. Do not claim certification, production readiness or completion without reproducible evidence and an identified approver.
5. Keep Arabic operational guidance where it benefits Iraqi public-sector users; retain precise technical identifiers and commands.
6. Update this index whenever a maintained document is added, renamed or retired.
7. Run `python scripts/check_docs_links.py` and `python -m pytest tests/test_docs_links.py -q` before submitting documentation changes.
