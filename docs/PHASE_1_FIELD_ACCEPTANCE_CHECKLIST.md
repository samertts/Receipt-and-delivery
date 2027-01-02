# BLS-Track Phase 1 Field and Clinical Acceptance Checklist
# قائمة القبول الميداني والسريري للمرحلة الأولى

**Status:** Acceptance template only — NOT signed, NOT field-tested, NOT production approval.  
**Scope:** BLS-Track PWA specimen workflows across PHC, sector laboratory and Public Health Laboratory.  
**Data rule:** Use synthetic or formally approved de-identified test data. Never use real patient identifiers in development or CI.

## 1. Required institutional approvals

- [ ] Directorate of Health appoints the operational owner and escalation contacts.
- [ ] Authorized laboratory/public-health authority approves each specimen type, acceptance/rejection criteria, handling instructions, transport temperature/time limits and responsible laboratory.
- [ ] Authorized clinical/public-health owner approves PHC and NBS/DBS form versions, required fields, terminology, and retention.
- [ ] Each pilot facility, sector center and public-health laboratory confirms its organization record, authorized users, role matrix and custody responsibilities.
- [ ] Data controller approves patient-reference generation, data minimization, retention, access, export and incident reporting.
- [ ] Pilot scope, duration, success criteria, rollback authority and stop conditions are signed before field use.

## 2. Workflow acceptance

For each workflow below, record the test ID, synthetic specimen ID, facility, operator role, expected result, actual result, evidence link and reviewer.

- [ ] Register a specimen at a PHC with a unique opaque reference and idempotency key.
- [ ] Print and scan the barcode/QR label; verify human-readable specimen number and lookup.
- [ ] Dispatch a shipment from PHC to sector center with sender, receiver, operator, seal and timestamp.
- [ ] Receive the shipment at sector center and record per-specimen condition and temperature.
- [ ] Dispatch from sector center to Public Health Laboratory and receive it there.
- [ ] Accept, reject or quarantine a specimen with a reason and immutable custody event.
- [ ] Recover a missing specimen through an audited recovery flow without rewriting prior events.
- [ ] Re-submit an identical request with the same idempotency key; verify no duplicate specimen/event.
- [ ] Re-use an idempotency key with a different payload; verify conflict rejection.
- [ ] Verify each organization sees only specimens in its authorized current or historical custody scope.
- [ ] Verify an unrelated organization receives no specimen metadata, label or export.
- [ ] Verify central catalogue changes are restricted to the authorized central role and produce audit evidence.
- [ ] Verify PHC/NBS/DBS forms match the signed versions and reject invalid or incomplete submissions.

## 3. Device, network and power tests

- [ ] Test every approved client device model and supported browser version.
- [ ] Test label printer, paper/label stock, barcode scanner and QR camera at actual workstations.
- [ ] Test Arabic RTL and English LTR, font rendering, printed labels and A5/smaller receipts where applicable.
- [ ] Test normal LAN/WAN, high latency, packet loss, intermittent internet and complete disconnection.
- [ ] Confirm offline mode permits only approved specimen registration; it must not claim shipment receipt, dispatch or custody transfer while disconnected.
- [ ] Test browser refresh, tab close, device restart, storage quota exhaustion and IndexedDB failure.
- [ ] Test sudden power loss during registration, synchronization and printing; reconcile without duplicate or lost custody events.
- [ ] Test expired/revoked accounts and organization changes after reconnect; quarantine queued work that is no longer authorized.
- [ ] Confirm no patient names, national IDs, phone numbers or secrets appear in logs, browser storage in plaintext, screenshots or exported diagnostics.

## 4. Acceptance metrics

The service owner and clinical owner must approve numerical thresholds before pilot start. Do not invent targets after testing.

| Metric | Required evidence |
|---|---|
| Specimen registration success | Successful/attempted count, duplicate rate, error causes |
| Handover integrity | Sender/receiver event reconciliation; zero unexplained custody gaps |
| Label accuracy | Correct specimen identity and readable scan rate |
| Offline reconciliation | Queue replay, idempotency, conflict and quarantine outcomes |
| Authorization | Positive and cross-organization negative test results |
| Availability and latency | Measured at pilot sites under actual connectivity |
| Data integrity | Database/audit verification and reconciliation report |
| Operator usability | Structured feedback from PHC, sector and public-health staff |

## 5. Stop conditions

Stop the pilot and preserve evidence if any of the following occurs:
- A specimen is visible to an unrelated organization.
- A custody event is missing, duplicated with a different payload, mutable or out of order.
- A label can be printed for an unauthorized specimen.
- Offline operation confirms dispatch, receipt or custody transfer without server reconciliation.
- Patient identifiers or secrets leak into logs, local plaintext storage or unauthorized exports.
- Database integrity, backup recovery or audit verification fails.
- A clinical form, acceptance rule or transport limit differs from the signed approved version.

## 6. Formal sign-off

The pilot is not accepted until each role signs with date and evidence reference.

| Role | Name / title | Decision | Date | Evidence / signature reference |
|---|---|---|---|---|
| Directorate operational owner | TBD | Pending | TBD | TBD |
| Laboratory/public-health authority | TBD | Pending | TBD | TBD |
| Clinical/NBS/DBS owner | TBD | Pending | TBD | TBD |
| PHC pilot representative | TBD | Pending | TBD | TBD |
| Sector laboratory representative | TBD | Pending | TBD | TBD |
| Public Health Laboratory representative | TBD | Pending | TBD | TBD |
| IT/security owner | TBD | Pending | TBD | TBD |

**Acceptance status:** OPEN. This checklist is a preparation artifact and does not substitute for actual approval, witnessed field evidence or a production authorization.
