# ADR-005: Governance of the global specimen type catalogue
# قرار معماري 005: حوكمة دليل أنواع العينات المركزي

- **Status:** Proposed for review
- **Date:** 2026-12-25
- **Scope:** BLS-Track specimen type catalogue
- **Decision owner:** Iraqi Ministry/Directorate laboratory authority (operational ownership to be formally assigned)

## Context

BLS-Track currently stores specimen types in one shared catalogue. Entries define specimen matrices, containers, transport temperature/time constraints, handling instructions and acceptance-rule references. A write by any supervisor therefore changes reference data used by multiple institutions, not only the supervisor's facility subtree.

Organization-scoped route and form management is not equivalent to a global catalogue. Allowing a facility supervisor to create or deactivate a shared specimen type creates a platform-wide integrity and governance risk.

## Decision

Until a formally delegated central catalogue authority and its scoped publishing workflow are implemented:

1. Read access to active and inactive specimen type definitions remains available to authorized operational roles.
2. Create and status-change operations on the global specimen type catalogue are restricted to the platform administrator role.
3. Platform administration permission does not grant access to operational specimen or patient-level data. The existing data-access boundary remains unchanged.
4. Catalogue creation and activation/deactivation changes are recorded in the append-only audit chain with the acting administrator and before/after status. Audit failure aborts the catalogue change.
5. Deactivation is preferred to deletion so historical specimens and custody records retain their reference semantics.
6. This decision is an interim control. It does not establish that platform administrators are the permanent clinical approvers of specimen rules.

## Future extension

A later governed catalogue service may support:
- A national baseline catalogue owned by the Ministry laboratory authority.
- Directorate-specific extensions that cannot override national safety constraints.
- Versioned effective dates and explicit supersession.
- Independent clinical approval separate from technical publication.
- Change-impact reports for existing specimen types, routes and active workflows.

This future model requires a separate ADR, approval matrix and migration plan. It is not implemented by this change.

## Consequences

- Facility supervisors can read the shared catalogue but cannot change it.
- Catalogue writes are centralized and easier to audit.
- A small number of named platform administrators must process catalogue change requests until delegation is designed.
- No database migration is required because the existing catalogue is already global.
- Existing specimen records and historical references are preserved.

## Validation

Regression tests must prove:
- Supervisor create is denied.
- Supervisor activation/deactivation is denied.
- Administrator create and status changes remain available and are written to the append-only audit chain.
- Audit persistence failure rolls back the associated catalogue mutation.
- Supervisor read access remains available.
- The administrator role still has no operational specimen-data read scope.
