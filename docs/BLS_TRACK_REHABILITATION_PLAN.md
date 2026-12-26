# BLS-Track — Rehabilitation and Delivery Plan

**Target:** Babylon Health Directorate pilot, designed for later Iraqi governorate expansion.  
**Repository:** `samertts/Receipt-and-delivery`  
**Development branch:** `feature/bls-track-specimen-v2`  
**Baseline branch:** `main` (must remain unchanged during rehabilitation).

## Operating decisions

- Online access through a central service.
- A separate disaster-recovery host/site, not a second writable primary.
- Facility-local operation when connectivity fails; use a sector edge node only where the facility count, local LAN or outage pattern justifies it.
- PWA for low-cost phones and browser access; retain the PySide6 desktop client for controlled local workflows where it remains useful.
- Vue 3, FastAPI, PostgreSQL and the current barcode/PWA dependencies are retained. No microservices or Kubernetes in the pilot.
- Patient identifiers are minimized. Specimen QR/barcode values must not contain patient names, national IDs, phone numbers or clinical results.

## Target workflow

1. Register one physical specimen with a stable server ID, an idempotency key and a privacy-safe barcode token.
2. Associate it with an approved specimen type, collection facility, collection time, test/order reference and optional approved program form.
3. Dispatch only when an active route exists for sender, receiver, specimen type and program.
4. Receive the expected shipment inventory by scanning individual labels or the shipment manifest.
5. Record each specimen as received, quarantined, rejected or missing; missing specimens retain the last confirmed location.
6. Require an authorized decision to accept or reject a received/quarantined specimen.
7. Append custody evidence and retain all history. Never silently overwrite, delete or merge a custody event.

## Data and security boundaries

- Organizations are hierarchical; user accounts are assigned to an organization. Non-admin BLS APIs fail closed for unassigned users.
- A user can operate only within their assigned organization and its descendants. Receiver-side acceptance requires a receiver-side account.
- Approved organization routes are explicit allow-lists. A sender cannot choose any arbitrary destination.
- A specimen is a distinct entity; a shipment is a movement batch; a form template is a versioned data contract; a form submission snapshots the version used.
- Custody events are append-only. PostgreSQL migration installs a mutation-rejecting trigger. Event hashes detect accidental/tamper-evident changes but are not a digital signature or a substitute for database access controls.
- Existing legacy transaction APIs remain for compatibility during migration, but new BLS workflows use specimen and shipment endpoints. Legacy transactions must not be treated as individual specimen custody records.

## Lightweight design

- Start as a modular monolith. Keep request handlers thin and move complex logic into domain/service modules as the BLS slice stabilizes.
- Paginate every list; cap page size and shipment batch size.
- Keep PWA initial bundle small; lazy-load barcode scanning, reports, and template administration.
- No mandatory Redis, OCR, AI, Kubernetes or external paid SaaS in the pilot.
- File storage is optional for specimen transport; avoid uploading documents or images unless the workflow specifically requires them.
- Add local database/queue only for the client workflows that must continue offline; do not cache patient payloads in a public service-worker cache.

## Online, LAN and offline modes

- **Online:** client uses the central API over TLS.
- **LAN/local:** facilities can access the central service over the directorate network even if the public internet uplink is down, provided the internal path remains available.
- **Facility offline:** a previously authenticated, registered device writes a local encrypted queue. Each command carries a UUID idempotency key, device identity and local timestamp. The central server records its own receipt timestamp.
- **Sector edge node:** optional later phase. It is a store-and-forward relay/temporary cache, not a separate authority for final global custody state.
- Events are replayed in order. Duplicate keys are idempotent; mismatched payload reuse is a conflict. Conflicts are quarantined for review; last-writer-wins is prohibited for custody.
- Do not let a device offline-confirm a global receiver acceptance before the receiver's offline device identity and local custody event are recorded. When disconnected, display "محلي — بانتظار المزامنة" rather than "استلام مركزي مؤكد".

## Disaster recovery

- Primary and DR hosts are in separate failure domains, with encrypted backups copied off-host.
- Only one writable primary. Promotion to DR requires a documented failover procedure, fencing of the old primary and validation of the database recovery point to avoid split-brain.
- Proposed initial targets, subject to infrastructure testing: RPO <= 15 minutes for PostgreSQL WAL/archive replication and RTO <= 4 hours for full site recovery. Offline facility queues remain a separate recovery mechanism.
- Nightly encrypted base backup, continuous WAL archiving, retention policy, monthly restore drill, quarterly failover exercise.
- Monitor database health, API latency, disk capacity, replication lag, failed sync queue, unresolved conflicts and backup age.

## Release gates

No production release until:
- migrations upgrade from empty and from the last supported schema;
- full backend/frontend/desktop CI is green;
- tenant/organization isolation and negative IDOR tests pass;
- idempotency, concurrent dispatch/receive and partial receipt tests pass;
- offline replay and conflict tests pass;
- PostgreSQL append-only trigger is tested;
- backup restore and DR failover are demonstrated;
- specimen types, transport windows and form templates are reviewed and approved by the relevant laboratory/public-health owners;
- pilot users are trained and a rollback plan is approved.

## Current implementation status

This branch adds the first BLS backend slice: specimen registry, shipment data, organization hierarchy fields, user organization assignment, workflow state rules, route allow-list model/API, versioned dynamic form templates/submissions, and an initial draft template catalogue. The offline queue, sector edge node, complete UI workflows, DR deployment automation, and production validation remain separate release gates; the presence of a design or model is not evidence that these functions are production-ready.
