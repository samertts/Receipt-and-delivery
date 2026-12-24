# AGENTS.md — BLS-Track Repository Instructions

## Product scope

This repository is being rehabilitated as **BLS-Track**, a focused system for tracking individual laboratory specimens and their associated forms as they move between health centres, sectors and receiving laboratories.

Do not expand the product scope into a general LIMS, clinical information system, laboratory analytics platform or national health platform without a separately approved project decision. BLS-Track does not perform tests, validate results or issue diagnoses.

## Required context before changes

1. Read the relevant sections of [docs/BLS_TRACK_OPERATIONS.md](docs/BLS_TRACK_OPERATIONS.md), [ARCHITECTURE.md](ARCHITECTURE.md) and [SECURITY.md](SECURITY.md).
2. Review the current branch, working tree, migration state and relevant tests before editing.
3. Treat the latest approved project decisions as authoritative; do not revive obsolete requirements from historical reports.
4. Preserve the original data and legacy transaction records. Never fabricate individual specimens from aggregate counts.

## Branch and data protection

- Never develop directly on `main`.
- Work on an explicitly named feature branch.
- Do not force-push, rewrite history, delete branches or alter production tags.
- Do not run destructive migrations, database resets, fixture loads or bulk imports against original or production data.
- Before any data migration, require a verified backup, a reversible migration plan and a restore test on a sanitized copy.
- Do not merge or deploy without review and explicit release approval.

## Engineering rules

- Keep the domain boundary focused on specimen identity, shipment movement, custody, forms, organizations, users and audit.
- Enforce authorization and organization scope in backend services/API routes; frontend visibility controls are not security controls.
- Keep custody history append-only. Correct mistakes with compensating events and an explicit reason.
- Make synchronization idempotent; retries must not create duplicate specimens or custody events.
- Do not treat locally queued work as server-confirmed.
- Do not claim offline support for shipment dispatch/receipt or form submission until implemented and tested.
- Keep external integrations behind versioned API/event contracts. Never share another product's database.

## Security and privacy

- Never commit credentials, tokens, private keys, real patient data, specimen identifiers or production exports.
- Use synthetic data in tests, screenshots, demos and CI.
- Keep patient identifiers and clinical details out of QR/barcode payloads and application logs.
- Fail closed when authentication, permission or organization scope is uncertain.
- Do not claim MFA, encrypted backups, high availability, failover or production security controls are complete without implementation evidence and tests.
- The legacy PySide6/SQLite client is not approved for real patient/specimen data while full at-rest encryption and BLS workflow parity remain unresolved.

## Verification

For each change:

1. Add or update focused unit/integration tests.
2. Add regression tests for defects and security tests for security fixes.
3. Run the relevant backend/frontend test suites and lint/type checks.
4. Validate migrations against a disposable PostgreSQL database.
5. Inspect the diff for secrets, personal data, unrelated changes and accidental legacy behavior.
6. Report exact commands, results, known failures and untested areas. Never claim a check passed unless it was run successfully.

## Release gates

No release or production deployment until the release commit has evidence for:

- Authentication, MFA and organization-scope authorization.
- Append-only custody and idempotent synchronization.
- Approved specimen catalog and form versions.
- Encrypted backup, isolated restore and secondary-site recovery.
- Field validation of barcode/QR labels, scanners, printers and handover workflows.
- Security review with no unresolved critical/high findings unless a formally authorized risk exception exists.
- Written approval by the responsible health/laboratory authority.

A green CI run is necessary but not sufficient for production readiness.
