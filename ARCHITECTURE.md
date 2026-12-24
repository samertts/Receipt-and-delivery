# BLS-Track — Architecture Overview

## 1. Product boundary

BLS-Track is a specimen receipt, handover and custody-tracking system for the movement of laboratory specimens and their associated forms between health centres, sectors and receiving laboratories.

It is **not a LIMS**. It does not perform laboratory analysis, validate clinical results, issue diagnoses or replace a laboratory information system.

The individual specimen is the primary traceable object. Shipments group specimens for transport; a shipment count is not a substitute for individual specimen identity.

## 2. Logical architecture

```text
Vue 3 PWA
   │ HTTPS / versioned API
   ▼
FastAPI application
   ├── Authentication and authorization
   ├── Organization-scoped access
   ├── Specimen and shipment workflows
   ├── Custody event recording
   ├── Form/catalog versioning
   ├── Audit and operational reporting
   ▼
PostgreSQL
   └── specimen, shipment, custody, organization,
       user, form/catalog and audit records
```

The PWA is the active client for the BLS individual-specimen workflow in this development branch. The repository also contains a legacy PySide6/SQLite receipt application; it has not been demonstrated to provide equivalent specimen lifecycle workflows and must not be treated as a production BLS client.

## 3. Core domain objects

- **Organization:** health centre, sector, laboratory or higher-level authority, arranged in an approved hierarchy.
- **User and role:** an authenticated person assigned to an organization and permitted actions within an authorized organizational scope.
- **Specimen:** one physical laboratory sample with a unique system identifier and controlled metadata.
- **Shipment:** a transport grouping with origin, destination, included specimens and dispatch/receipt state.
- **Custody event:** an append-only record of a handover, receipt, exception, loss or recovery.
- **Form definition/version:** a controlled form schema and its publication status. Clinical or operational forms require approval by the responsible authority before use.
- **Audit record:** evidence of sensitive actions and administrative changes.

## 4. Custody integrity

Custody history is append-only. A correction is represented by a new, attributable event with a reason; historical events are not edited or deleted through ordinary application workflows.

The server is authoritative for shipment dispatch and receipt. A locally queued specimen registration is not a centrally accepted specimen until the server validates and acknowledges synchronization.

## 5. Offline boundary

The current PWA supports a constrained offline workflow for specimen registration using encrypted browser storage and later synchronization. It does not currently support offline confirmation of shipment dispatch, shipment receipt or form submission.

The offline queue is device/browser-profile local and is subject to browser storage, device and account constraints. Server-side authorization and current organization/catalog rules must be revalidated when queued work is synchronized.

Do not describe the system as fully offline-first or claim that every workflow works without a network connection.

## 6. Deployment topology

The approved target is a centrally hosted application and PostgreSQL database in an authorized Iraqi public-sector environment, with a recovery server at a geographically separate site. Facility connectivity may use approved government/private networks; public Internet access is not a prerequisite for facilities connected to the private network.

This topology is a target architecture, not a statement that replication, backup automation, failover or a secondary site is currently deployed. PostgreSQL must remain on a private network and must never be exposed directly to the public Internet.

Final RPO/RTO values require owner approval and measured recovery exercises.

## 7. Security boundaries

- Enforce authentication, role permissions and organization scope on the server for every protected operation.
- Fail closed when identity, permission or organizational scope cannot be established.
- Keep patient-identifying information out of QR and barcode payloads.
- Keep secrets out of source control, logs, sample data and CI output.
- Use separate least-privilege database identities for runtime and migrations.
- Preserve custody and audit evidence.
- Require MFA for privileged accounts before production approval.
- Encrypt backups and validate recovery through isolated restore exercises.

See [SECURITY.md](SECURITY.md) and [docs/BLS_TRACK_OPERATIONS.md](docs/BLS_TRACK_OPERATIONS.md) for implementation details and release blockers.

## 8. Integration boundary

BLS-Track remains a distinct application. Any future integration with another laboratory or health platform must use explicit, versioned APIs or event contracts, documented authorization, data minimization and auditability. It must not share another application's database or bypass BLS custody rules.

## 9. Production readiness

A successful build or passing unit tests do not establish production readiness. Production approval requires, at minimum:

1. CI and security tests passing on the exact release commit.
2. MFA and organization-scope authorization tests.
3. Approved specimen catalog and form versions.
4. Verified encrypted backups and a successful isolated restore.
5. A tested secondary-site recovery/failover procedure.
6. Field validation of labels, scanners, printers and actual handover workflows.
7. A controlled pilot with synthetic/test data followed by written authorization to use real data.

Until these gates are evidenced and approved, this branch remains development/pre-production.
