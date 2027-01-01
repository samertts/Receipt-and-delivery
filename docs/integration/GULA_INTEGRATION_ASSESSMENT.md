# تقييم تكامل BLS-Track مع GULA Platform
# BLS-Track ↔ GULA Integration Assessment

**الحالة / Status:** Architecture proposal — not approved for production integration  
**التاريخ / Date:** 2027-01-01  
**النطاق / Scope:** Repository-level review of the current default branches and documented implementation evidence. No clinical data was accessed or transferred.

## 1. القرار التنفيذي / Executive decision
## قرار توقيت الدمج / Integration timing decision

**قرار مالك المشروع المؤكد بتاريخ 2027-01-01:** يبقى BLS-Track وGULA مشروعين مستقلين أثناء البناء والاختبار والتأهيل. لا يبدأ دمج الشيفرة أو البيانات أو قواعد البيانات أو واجهات التشغيل بينهما الآن. لا تبدأ مرحلة التكامل إلا بعد اكتمال المشروعين بصورة مستقلة، واجتياز كل منهما اختبارات القبول والأمن والاستعادة، وتحقيق استقرار تشغيلي مثبت. عندها تبدأ دراسة تكامل نهائية، ثم تنفيذ الربط تدريجياً ببوابات موافقة جديدة.

**Confirmed owner decision (2027-01-01):** BLS-Track and GULA remain independent projects throughout development, verification and qualification. No code, data, database or runtime integration starts now. Integration is deferred until both projects are independently complete, pass acceptance, security and recovery gates, and demonstrate operational stability. Only then will a final integration design and a separately approved, phased implementation begin.

This document is an advance architecture assessment only. It is not permission or a work order to start integration implementation. Current engineering priority remains completion and stabilization of BLS-Track.


**يوصى بالتكامل الوظيفي المنضبط، لا بدمج المستودعين أو نسخ أحد النظامين داخل الآخر.**

Adopt GULA as the canonical laboratory information system (LIS/LIMS) and clinical specimen/order authority. Retain BLS-Track as a focused specimen logistics, inter-facility transfer, manifest, receipt/delivery and custody workflow. Integrate through versioned, authenticated APIs and a documented event contract.

This is a conditional architecture recommendation, not a claim that the integration is currently implemented or production-ready.

### Why

- GULA already contains a LIMS bounded context: `backend/app/lims/`, specimen lifecycle services, specimen and transportation models, barcode handling, and FHIR R4 mappers.
- GULA's current specimen lifecycle includes collection, transport, receipt, acceptance/rejection, processing, verification and release.
- GULA's current `Specimen` model is tied to a laboratory order and `lab_id`; its `Transportation` model records a transport relationship but is not, by itself, evidence of a complete append-only multi-party custody ledger.
- BLS is intentionally narrower: it focuses on transfers between primary health centres, sector centres and public health laboratories. Its own audit documentation explicitly lists the full specimen/manifest domain, server-side device registry/revocation, manifest signing and split/merge shipment as unfinished.
- Therefore, copying BLS's current implementation into GULA would import unfinished assumptions; replacing BLS with GULA's current transport model would lose required logistics and custody controls.

## 2. Responsibility boundaries / حدود المسؤولية

| Capability | System of record | Rule |
|---|---|---|
| Patient identity and clinical record | GULA | BLS must not become a second patient registry. |
| Clinical order and requested tests | GULA | BLS may reference an opaque order identifier when one exists. |
| Canonical clinical specimen and laboratory result | GULA | No duplicate clinical result or parallel clinical lifecycle in BLS. |
| Collection/transport batch and manifest | BLS logistics context, integrated with GULA | BLS owns manifest membership and dispatch workflow. |
| Physical custody hand-offs | BLS custody context, published to GULA | Append-only events; corrections are compensating events. |
| Final laboratory receipt/acceptance and processing | GULA | GULA is authoritative for laboratory acceptance and downstream analysis. |
| Institution/facility identity and authorization | GULA identity/organization context, with BLS local mapping | Never trust client-supplied organization or facility IDs. |
| Audit | Both, with correlated identifiers | Each system keeps its own audit record and correlation ID; no mutable shared audit table. |

### Important exception: samples arriving before a GULA order

Some PHC referral or public-health workflows may begin as a transport record before a canonical GULA order/specimen exists. BLS must represent this as a **logistics-only external specimen reference**, not invent a GULA clinical specimen or patient. When GULA later registers/accessions it, a controlled reconciliation links the BLS external reference to the GULA specimen ID. The link must be unique, audited, authorized and reversible only through a recorded correction process.

## 3. Proposed target architecture / البنية المقترحة

```mermaid
flowchart LR
  PHC[PHC / Health Centre] --> BLS[BLS-Track Logistics]
  SEC[Sector Centre] <--> BLS
  PHL[Public Health Laboratory] <--> BLS
  BLS -->|Signed API / events| GW[GULA Integration Gateway]
  GW --> AUTH[GULA Identity + Organization Policy]
  GW --> LIMS[GULA LIMS / Specimen]
  LIMS --> FHIR[FHIR R4 Exchange]
  LIMS --> OUTBOX[Transactional Outbox]
  OUTBOX --> GW
  BLS --> AUDIT1[BLS Append-only Custody Audit]
  LIMS --> AUDIT2[GULA Clinical Audit]
```

**Deployment shape:** begin with a modular integration inside the existing GULA backend and BLS as an independently deployable client/service. Do not introduce a new microservice or broker cluster until load, team ownership and operational need justify it. A future separate logistics service is possible behind the same API contract.

## 4. Integration contract / عقد التكامل

### 4.1 Identifiers

- `bls_external_specimen_ref`: opaque BLS-issued identifier; not a patient identifier.
- `gula_specimen_id`: canonical GULA specimen identifier, nullable until reconciled.
- `gula_order_id`: optional reference; required only when GULA clinical order exists.
- `manifest_id`, `custody_event_id`, `facility_id`, `organization_id`: globally unique, immutable identifiers.
- Never use barcode alone as a cross-system primary key. Enforce uniqueness in the appropriate tenant/facility scope and preserve source-system identity.

### 4.2 Minimum event envelope

Every event should contain:
- `event_id` (UUID/ULID), `event_type`, `schema_version`
- `source_system`, `source_record_id`, `correlation_id`, `idempotency_key`
- `organization_id`, `facility_id` resolved from authenticated service identity
- `actor_id`, `device_id` (where applicable)
- `occurred_at` and `recorded_at` as timezone-aware UTC timestamps
- `sequence` or aggregate version, previous-event hash, payload hash
- minimal operational payload; no national ID, patient name, diagnosis or test results in QR/barcode or transport event payload.

### 4.3 Initial event vocabulary

- `specimen.logistics.registered`
- `manifest.created`
- `manifest.dispatched`
- `custody.transferred`
- `manifest.received`
- `specimen.receipt.accepted`
- `specimen.receipt.rejected`
- `specimen.reference.reconciled`
- `custody.correction.recorded`

Events are notifications of committed facts, not remote commands. A receiver must be idempotent and must not apply an event twice.

### 4.4 API sequence

1. BLS authenticates using a dedicated service identity and short-lived credential; no shared administrator token.
2. GULA validates service identity, allowed organization/facility scope, audience, expiry, replay protection and permission for the exact operation.
3. BLS submits a manifest and opaque specimen references using an idempotency key.
4. GULA validates references and returns an acknowledgement with correlation ID; a missing clinical specimen is not silently created.
5. Custody events are submitted in sequence. Out-of-order or conflicting events are quarantined for review.
6. At final laboratory intake, GULA performs its own receipt/acceptance decision and returns the canonical specimen mapping.
7. GULA emits committed lifecycle events through its transactional outbox; BLS consumes them idempotently.

## 5. Standards and interoperability / المعايير

- Use FHIR R4 (4.0.1) for clinical resources already supported by GULA: `Specimen`, `ServiceRequest`, `Organization`, `Task`, `DocumentReference` and `Bundle`, where the implemented profile and endpoint support them.
- Use a versioned BLS logistics event contract for manifest and custody details that do not map cleanly to a single FHIR resource. Map to FHIR `Task` and `Specimen` extensions only after profile design and validation.
- Do not claim that existing GULA FHIR export endpoints support inbound writes. The inspected GULA capability route advertises export endpoints; a dedicated inbound integration API and its authorization policy must be designed and tested.
- Keep transport conditions, rejection reasons and timestamps structured and coded. Preserve original local-language notes only as restricted supplemental text.

## 6. Security and privacy gates / بوابات الأمن والخصوصية

1. **Tenant isolation:** derive organization/facility scope from the authenticated server-side principal; reject client scope mismatch.
2. **Service-to-service authentication:** short-lived OAuth2 client credentials or mTLS workload identity; key rotation and revocation required. Select one after reviewing GULA's existing identity stack.
3. **Least privilege:** separate permissions for manifest submit, custody event submit, receipt acknowledgement, reconciliation and read-only status.
4. **Replay/idempotency:** unique event ID and idempotency key; same key + same payload returns the previous acknowledgement; same key + different payload is rejected and audited.
5. **Append-only custody:** no update/delete of accepted custody events; correction events refer to the original event and include reason, actor and approval.
6. **Data minimization:** BLS QR/barcode contains opaque identifier only. No PHI in URLs, logs, metrics, tracing attributes or notification messages.
7. **Transport and storage:** TLS in transit; encryption at rest and managed key lifecycle for databases, backups and device-local data.
8. **Audit correlation:** immutable local audit entries on both sides with shared correlation ID, not a shared mutable database.
9. **Offline:** BLS may queue local registration drafts and sync them later; dispatch/receipt acknowledgement is not final until server acknowledgement. Conflicts go to quarantine.
10. **No external AI processing:** no patient/staff rows or identifiers sent to third-party AI services.

## 7. Gaps discovered / الفجوات المكتشفة

### GULA gaps for this integration

- Existing LIMS `Specimen` is scoped by `lab_id` and requires `order_id`; PHC logistics-only records cannot be forced into this model without a deliberate intake/reconciliation design.
- Existing `Transportation` stores from/to location strings and should not be treated as a complete, cryptographically verifiable custody ledger.
- The inspected `SpecimenService.transition()` mutates current specimen status and writes an audit action, but the inspected path does not itself demonstrate a dedicated append-only custody-event aggregate with event sequence/hash.
- GULA has a transactional outbox service, but its existence does not prove that every specimen/transport mutation currently emits the required event. Each integration-relevant mutation must be audited and tested.
- Existing FHIR capability is primarily documented/export-oriented. Inbound writes and BLS service authorization are not yet established by the inspected evidence.

### BLS gaps before production integration

- Full specimen/manifest domain and durable event replay are not complete.
- Server-side device registration/revocation and signed manifest verification are not complete.
- Cross-facility tenant/facility ownership requires end-to-end enforcement, not just branch scoping.
- Conflict quarantine, sequence enforcement, reconciliation workflow and integration contract tests must be completed.
- Existing offline desktop/local database encryption and key lifecycle are not yet proven complete.

## 8. Phased implementation plan / مراحل التنفيذ

| Phase | Deliverable | Exit criteria |
|---|---|---|
| 0 — Contract | Shared OpenAPI/event schemas and identifier mapping | Reviewed, versioned, no PHI, schema compatibility tests |
| 1 — Read-only pilot | BLS reads GULA specimen/order status | Service auth, tenant denial tests, audit correlation, rate limits |
| 2 — Logistics write | Submit manifest and custody events | Idempotency, ordering, replay, quarantine and failure recovery tests |
| 3 — Reconciliation | Link external BLS reference to GULA specimen | Authorized two-sided confirmation, unique mapping, correction trail |
| 4 — Operational pilot | PHC → sector → public lab | Synthetic data first; measured latency, throughput, recovery and usability |
| 5 — Controlled production | Formal approval and monitored rollout | DR restore test, security review, incident runbook, training and sign-off |

## 9. Acceptance metrics / مؤشرات القبول

These are proposed engineering gates, not current measured results:
- 100% of custody mutations have actor, facility, UTC timestamp, event ID and audit correlation.
- 0 duplicate state changes under repeated delivery of the same event.
- 0 cross-tenant reads/writes in automated negative authorization tests.
- 100% of conflicting/out-of-order events are quarantined; no silent last-write-wins.
- 100% of accepted manifests can be reconstructed from immutable events.
- Recovery test demonstrates no acknowledged event loss within the agreed RPO/RTO.
- Integration API p95 latency target: <= 500 ms for a single event under the agreed pilot load; batch-manifest target must be benchmarked separately.
- Availability and throughput targets must be approved after pilot traffic measurements; no unsupported 99%/99.9% claim.

## 10. Non-goals / ما لن نفعله

- No wholesale repository merge, history rewrite, or direct copy of GULA's LIMS models into BLS.
- No second patient registry or duplicate clinical order/result workflow in BLS.
- No automatic creation of a GULA specimen from an unverified BLS transport row.
- No direct database sharing between BLS and GULA.
- No production patient data during development or acceptance testing.
- No production launch until tenant isolation, service authentication, event integrity, backup/restore and institutional approval are demonstrated.

## 11. Repository evidence reviewed / الأدلة

### GULA Platform
- `backend/app/lims/models.py`: `Specimen` and `Transportation` models; current specimen is tied to `lab_id` and `order_id`.
- `backend/app/lims/services.py`: `SpecimenService.register/transition/record_transportation`.
- `backend/app/lims/routes.py`: `/lims` API, lab-scoped auth helpers and advertised FHIR export capabilities.
- `backend/app/services/outbox_service.py`: transactional outbox writer and worker.
- `docs/START_HERE.md`: production runtime path is the FastAPI monolith under `backend/app/`; other service paths are future decomposition, not the current production replacement.
- `docs/architecture/ADR-011-fhir-strategy.md` and `docs/FHIR_R4_NATIONAL_EXPANSION_AR.md`: FHIR R4 strategy and resource mapping.

### BLS-Track
- `docs/security/THREAT_MODEL.md`: trust boundaries, custody and tenant risks.
- `docs/audit/COMPREHENSIVE_AUDIT.md`: known unfinished specimen/manifest, device, signing, encryption and load/chaos work.
- `docs/hardening/ATTACHMENT_IMPLEMENTATION_MATRIX.md`: partial implementation status and outstanding operational gaps.
- `docs/adr/ADR-001-tenant-isolation.md`: BLS tenant-isolation design direction.

**Final status:** Integration is architecturally feasible and strategically aligned, but must be implemented as a controlled logistics bounded context around GULA's canonical LIMS specimen. The next safe engineering step is to agree and test the API/event contract, then implement a read-only pilot. No integration code or clinical data migration is authorized by this assessment alone.
