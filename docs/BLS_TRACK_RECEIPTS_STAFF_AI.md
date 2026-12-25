# BLS-Track — Official Receipts, Staff Import and Lightweight Data Assistant

Status: implementation in progress on `feature/bls-receipts-staff-ai-2026`.
Arabic companion: [BLS_TRACK_RECEIPTS_STAFF_AI.ar.md](BLS_TRACK_RECEIPTS_STAFF_AI.ar.md). Keep both versions synchronized.
This document separates shipped code in this branch from the staff onboarding design that still requires a database migration and explicit verification rules.

## 1. Institutional branding

The organization table already had a `logo_path` field. This change makes it usable through a controlled upload endpoint instead of accepting arbitrary paths from the browser.

- Authorized roles: system administrators and supervisors with `manage_organizations`; supervisors remain restricted to their organization subtree by the existing organization access service.
- Allowed source formats: PNG, JPEG and WEBP. The server decodes and re-encodes the image as PNG, rejects animation, limits the uploaded file to 2 MiB and the image to 2048 × 2048 pixels.
- Files are stored beneath the configured private `storage_root/organization-logos` directory using generated names. The database contains a relative storage key, never a browser-supplied filesystem path.
- Retrieval is authenticated and checks organization scope. Logo paths are resolved and checked against the private logo directory before a file is returned.
- The organization list exposes an upload/replace control and displays a locally fetched preview.

The logo is an institutional identity mark. It is not treated as a digital signature and is not used as a staff stamp.

## 2. Shipment receipt

A receipt is generated from the authoritative shipment and custody data already stored by BLS-Track. It does not create a new shipment, receipt event, acceptance decision or custody transition.

Endpoint:

`GET /api/bls/shipments/{shipment_id}/receipt.pdf?paper_size=a5`

Supported paper sizes:
- `a5`: default official receipt, portrait, recommended for day-to-day government use.
- `a6`: compact receipt; use only when the item list and notes fit legibly. Long lists may continue to additional pages.
- `thermal80`: narrow 80 mm printer page; intended for compact output, not as the primary official paper record.

The PDF includes:
- Receipt/shipment reference number and current recorded status.
- Sender and receiver organization names and available organization logos.
- Dispatch and receipt dates/times in Iraq time.
- Recorded sender and receiver account names, where the event exists.
- Courier, transport method, container seal, dispatch/receipt temperatures and notes where recorded.
- A table of specimen number, specimen type and recorded receipt status, plus the actual receiving employee, item-level receipt time, recorded temperature and condition/exception notes, plus totals by state.
- Separate signature and physical-stamp areas for the sender and receiver.
- A QR code containing only the shipment reference, not patient information.
- A clear note that the generated document is not itself an electronic signature.

The system never prints a receiver as having signed or accepted a shipment when no receipt event has been recorded. The receiving person remains marked as “not recorded” and the signature/stamp spaces remain blank. Physical stamps must be applied by the institution; no fabricated stamp graphic is inserted.

### Device saving and printing

The web client provides explicit **Download PDF** and **Open for printing** controls. A user-initiated download is saved by the browser to its configured download destination (or the platform's file/save sheet on mobile). The browser security model does not permit a normal website to write silently to an arbitrary folder on a phone or computer without user permission. Therefore the product must not promise silent, unrestricted filesystem writes. A future optional device archive can use a permissioned File System Access API where supported, with the standard download fallback everywhere else.

## 3. Staff roster Excel import

### Current implementation in this branch

`backend/app/services/staff_excel_assistant.py` is a deterministic, CPU-only spreadsheet assistant executed inside the BLS application server. The XLSX file is uploaded to the authorized BLS API over the institution's protected connection for in-memory analysis; it is not processed solely in the browser. The service is exposed through `POST /api/users/import/analysis` and the Users page preview panel. It:
- Normalizes common Arabic and English column headings.
- Suggests mappings for full name, employee code, job designation, laboratory specialty, organization code and username.
- Uses exact synonym matching and fuzzy string similarity with conservative confidence thresholds.
- Flags ambiguous duplicate columns and sensitive headers such as national ID, personal phone and date of birth.
- Reads workbooks in read-only/data-only mode, detects a likely header row and enforces file, ZIP-entry, compression-ratio, worksheet, column, cell and row limits. It rejects hidden/unknown selected sheets, malformed packages, duplicate ZIP paths, external links, embedded/active content and encrypted ZIP entries.
- Returns workbook structure and mapping suggestions only. It does not return staff rows, create accounts or grant permissions.

There is no large language model, GPU requirement, paid API or third-party AI call. The file is transmitted only to the BLS application server for this authorized request; no external AI provider receives workbook bytes. Processing is CPU-only and uses the existing `openpyxl` dependency plus Python's standard library. The analysis response omits staff rows and the original filename; the application does not persist the uploaded workbook. Human confirmation remains mandatory.

### Recommended account lifecycle

Excel import must not create immediately usable accounts. The recommended flow is:

1. A manager uploads an XLSX roster and sees a preview, column mapping, duplicates, missing required values and invalid organization codes.
2. The manager confirms the mapping and imports valid records into an invitation/roster state. All new staff default to the least-privileged laboratory operator role. Spreadsheet role values and password fields are ignored.
3. The system creates a high-entropy, one-time activation token for each imported staff record. Store only a cryptographic hash of the token. Expire tokens, consume them once and never log or re-display them.
4. The employee opens the activation link or scans/enters the invitation code, confirms the employee code and chooses a private password. This moves the request to `pending_supervisor_approval`, not to active access.
5. The employee's assigned supervisor (or an administrator) verifies the employee against the official staff record and approves or rejects the activation. The approval is restricted to the supervisor's organization subtree and is written to the immutable audit trail.
6. The account remains inactive until approval. Rejected, expired, duplicate and withdrawn requests remain visible in the audit/administrative history without deleting the original import evidence.

A free, network-independent option is a printed invitation containing a one-time QR/token delivered through an official internal channel. This avoids paid SMS. It does not eliminate the need for the supervisor to verify the employee's identity: a code alone proves possession of the invitation, not employment.

### Required schema/API work before enabling account creation

The current `User` entity has no employee code, activation request state, one-time invitation record or supervisor approval actor/time. The workflow therefore requires a reviewed Alembic migration and API changes. Suggested structures:

- `staff_roster_entries`: employee code (unique within organization), full name, designation, specialty, organization ID, source batch, import state and timestamps.
- `staff_import_batches`: organization scope, source-file SHA-256, uploader, counts, batch state and audit metadata.
- `staff_activation_invites`: roster entry, token hash, expiry, consumed timestamp, request state, approving user, approval time and rejection reason.
- An explicit link from an approved roster entry to its user account.

The import endpoint must be idempotent by batch/file hash and employee key; duplicates must be surfaced, not silently overwritten. The database must enforce uniqueness, token single-use, scoped supervisor approval and inactive-by-default accounts. This migration and lifecycle are not enabled in this branch yet; only the safe offline mapping/analysis component is implemented.

Decision record: [ADR-005 — Local deterministic staff spreadsheet analysis](ADR-005-STAFF-SPREADSHEET-ANALYSIS.md).

## 4. Lightweight intelligence inside BLS-Track

The first level is deliberately deterministic:
- Column mapping and Arabic/English header normalization.
- Duplicate and missing-field detection.
- Organization-code validation against the institution directory during a future preview flow.
- Simple descriptive operational indicators (pending sync, incomplete roster, shipment exceptions and delayed handoff), based only on authorized system data.

No AI component may decide specimen acceptance/rejection, clinical suitability, staff identity, account role, or final approval. Those remain explicit human decisions enforced by server-side permission checks.

A future optional online helper may be enabled only by an administrator and only for non-identifying metadata such as column headings. It must not upload raw employee data, specimen records, credentials or patient information to external AI services. Offline/local processing remains the default.

## 5. Acceptance criteria

### Branding and receipt
- A supervisor cannot upload or retrieve logos outside their allowed organization subtree.
- Malformed images, oversized files, animation and path traversal are rejected.
- Replacing a logo does not delete the new file or leave the database pointing at a failed upload.
- A5 is the default and has a readable Arabic header, item table, count summary and two separate signature/stamp areas.
- A6 and thermal80 are optional outputs; long lists split without dropping specimen rows.
- Sender/receiver names and timestamps match server records. Unrecorded receipt fields stay visibly unrecorded.
- The PDF contains no patient name, national number, telephone or patient-level metadata.
- The shipment receipt endpoint does not mutate custody state or shipment status.

### Staff import
- XLSX analysis rejects unsupported, malformed, externally linked, active-content and oversized workbooks; it enforces row/column/cell/sheet limits and detects ambiguous mappings.
- A spreadsheet cannot set passwords, roles, active status or supervisor approval.
- No imported account can log in before one-time employee activation and supervisor approval.
- Activation tokens are random, hashed at rest, expiring, single-use and never logged.
- Approval is organization-scoped, role-limited and audited.
- Retried imports cannot create duplicate staff identities or users.

## 6. Rollout sequence

1. Validate the logo upload and receipt PDF with CI and actual RTL print-preview checks on A5 and A6.
2. Review the document with the Directorate's laboratory workflow owner; confirm required receipt wording, fields and official stamp positions.
3. Add the staff roster/invitation schema migration and backend approval lifecycle.
4. Add an Excel preview/import UI with row-level validation and downloadable error report.
5. Pilot in one directorate/sector, verify invitation delivery, activation and supervisor approval, then expand.
6. Keep every stage reversible and preserve existing user accounts, shipment data, custody events and the stable branch.

Do not merge this branch into the stable branch or deploy it to production until CI, security tests, RTL print checks and operational sign-off pass.

## 7. Staff lifecycle and organization responsibility

The isolated follow-up branch `feature/bls-staff-lifecycle-2026` adds the first implementation slice for continuous staff movement and management turnover.

### Employee profile fields

The user record now includes:
- `employee_code`: employee/service number; non-empty values are protected by a partial unique database index, while legacy empty values remain valid.
- `job_title`: administrative/professional job title. This is not an application permission.
- `grade`: civil-service grade/step text. The field is intentionally text because Iraqi institutions may provide different grade/step notations and the system must not invent a universal numeric mapping.
- `employment_status`: `active`, `transferred`, `seconded`, `leave`, `retired` or `terminated`.

The account's login `status` and application `role` remain separate. Retirement or termination automatically disables login unless an explicit status is already supplied in the same update. A job title such as “مسؤول مختبر” does not grant supervisor or administrator permissions.

### Transfers and responsibility handover

- User records can be moved to another organization through the existing user update API and Users screen.
- Each profile change records old/new values in the existing hash-chained audit log, including organization names for transfers.
- Each organization has an optional `responsible_user_id`. The Organizations screen can assign, replace or clear the responsible person.
- Only active staff whose employment status is active and whose current organization matches the institution can be selected as its responsible person.
- The API provides a scoped staff-options endpoint; it returns only eligible staff from the requested organization, with a bounded result size.
- A current responsible person cannot be transferred, deactivated or marked as non-active employment until a replacement is assigned. This prevents an organization from silently losing its recorded responsible person.
- Replacing a responsible person records old/new IDs and names in the audit chain. The previous employee account and historical custody records are retained.

### Migration and rollout

Migration `a9b8c7d6e5f4` adds employee profile columns and the nullable organization-to-responsible-user reference. Existing staff are backfilled with safe defaults (blank employee code/title/grade and active employment status); no existing login roles or custody records are rewritten.

This implementation slice does not yet provide a full dated appointment/transfer document workflow, bulk roster activation, employee self-service, or supervisor approval. Those remain separate features. The audit log provides traceability of edits, but HR should still retain the signed administrative order/document reference when recording a formal transfer or grade/title change.


### Migration safety decision

The staff lifecycle migration is forward-only. Administrative employee profile and responsibility data must not be removed by a routine downgrade after they have been entered. Corrections and future schema changes must be delivered as new forward migrations. CI explicitly verifies this behavior.


### Official administrative order linkage

Changes to an employee's organization, job title, grade/step or employment status now require the administrative order number, order date and issuing authority. The effective date and a document/reference note are optional. These values are stored alongside the before/after values in the existing hash-chained audit details; the same requirement applies when assigning, replacing or clearing an organization's responsible person. The browser UI presents a dedicated confirmation form rather than silently applying inline HR changes.

The order metadata is a reference to the official document, not a substitute for retaining the signed order in the institution's records. The current implementation does not upload or archive scanned orders.
