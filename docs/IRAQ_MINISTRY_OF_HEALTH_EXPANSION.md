# BLS-Track — Iraqi Ministry of Health Expansion Architecture
# معمارية توسع BLS-Track لخدمة وزارة الصحة العراقية

**Status / الحالة:** Architecture proposal — not a production authorization / مقترح معماري وليس موافقة تشغيل إنتاجي  
**Baseline / الأساس:** BLS-Track specimen and chain-of-custody core  
**Branch / الفرع:** `docs/bls-national-health-expansion-2026`  
**Date / التاريخ:** 2026-12-24

---

## 1. Purpose / الغرض

BLS-Track is currently a focused system for registering, tracking, handing over and receiving physical laboratory specimens and their associated approved forms. Its first operational target is a controlled pilot connecting primary health centres, health sectors and the Public Health Laboratory.

The long-term direction is to make the platform extensible across the Iraqi Ministry of Health and its institutions at federal, governorate, district, sector and facility levels. This is an evolution path, not a claim that all Ministry workflows are implemented today.

يختص BLS-Track حالياً بتسجيل العينات المختبرية المادية وتتبعها وتسليمها واستلامها وربطها بالنماذج المعتمدة. هدفه التشغيلي الأول تجربة محدودة تربط المراكز الصحية والقطاعات ومختبر الصحة العامة.

أما الاتجاه الاستراتيجي فهو بناء منصة قابلة للتوسع لخدمة وزارة الصحة العراقية ومؤسساتها على المستويات الاتحادية والمحافظات والأقضية والقطاعات والمنشآت. هذا مسار تطوير مستقبلي، ولا يعني أن جميع وظائف الوزارة منفذة حالياً.

### Non-negotiable principles / المبادئ الملزمة

1. Stabilize and certify the specimen workflow before broad rollout.
2. Preserve existing records, identifiers, audit history and supported legacy interfaces.
3. Expand through bounded modules and versioned contracts; do not turn the pilot into a big-bang rewrite.
4. Do not introduce patient clinical records, diagnostic interpretation or LIMS functionality into the BLS core.
5. Keep Iraqi public-sector data ownership, access control, residency and recovery requirements explicit.
6. Support Arabic-first UX with complete English parity and RTL/LTR testing.
7. Prefer open-source and self-hostable components; paid services require a documented need and cost justification.
8. Cloud edge services must never become the sole system of record or a dependency for local LAN operation.

## 2. Institutional hierarchy / التسلسل المؤسسي

The organization model must be configurable, versioned and effective-dated. Do not hard-code a fixed number of levels or assume every directorate follows the same structure.

الهيكل المؤسسي يجب أن يكون قابلاً للتهيئة ومؤرخاً زمنياً، ولا يجوز تثبيت عدد المستويات داخل الشيفرة أو افتراض تطابق جميع تشكيلات الوزارة.

Illustrative hierarchy:

- Federal Ministry / الوزارة الاتحادية
  - Minister's Office and authorized central directorates / مكتب الوزير والدوائر المركزية المخولة
  - General directorates and national centres / الدوائر العامة والمراكز الوطنية
  - Governorate health directorates / دوائر الصحة في المحافظات
    - Hospitals and specialist institutions / المستشفيات والمؤسسات التخصصية
    - Health sectors / القطاعات الصحية
      - Primary health care centres / مراكز الرعاية الصحية الأولية
      - Sub-centres and other approved facilities / المراكز الفرعية والمنشآت المعتمدة
    - Public health laboratories and other laboratory networks / مختبرات الصحة العامة وشبكات المختبرات
  - Other Ministry-owned or Ministry-supervised entities, only where their legal mandate and data-sharing authority are documented / الجهات التابعة أو الخاضعة لإشراف الوزارة عند توثيق الاختصاص والصلاحية القانونية لتبادل البيانات.

A facility may have operational relationships with more than one organizational unit (for example, a referral route or shared laboratory service). Model these as explicit, time-bounded relationships; do not duplicate the facility or infer authority from a display name.

قد ترتبط المنشأة تشغيلياً بأكثر من جهة (مثل مسار إحالة أو خدمة مختبرية مشتركة). تمثل هذه العلاقات بصورة صريحة ومحددة المدة، ولا تُنشأ نسخ مكررة من المنشأة ولا تُستنتج الصلاحيات من الاسم الظاهر.

## 3. Platform boundaries / حدود المنصة

### 3.1 Shared platform foundation / الأساس المشترك

- Organization registry with stable IDs, parent-child relationships, facility types, status and effective dates.
- Identity, authentication, MFA, device identity and scoped authorization.
- Role-based permissions combined with organization scope and resource-level policies (RBAC + ABAC).
- Append-only audit trail for sensitive actions and custody events.
- Versioned API contracts, idempotency, correlation IDs and structured error responses.
- Notification and task routing with delivery status.
- Document metadata, private object storage, integrity checks, retention and legal hold.
- Reporting with explicit aggregation scope and export audit.
- Observability: metrics, logs, traces, health checks and operational alerts.
- Offline synchronization primitives with explicit pending, acknowledged and conflict states.

### 3.2 BLS core / نواة الاستلام والتسليم

The BLS bounded context remains responsible for:

- Specimen identity and privacy-safe QR/barcode tokens.
- Approved specimen types and collection metadata.
- Shipment manifests and dispatch/receipt workflows.
- Custody events, partial receipts, quarantine, rejection, missing specimens and incident handling.
- Versioned forms and submissions linked to the specimen or approved program.
- Transport routes, service-level timestamps and exception escalation.

BLS does not become a laboratory information management system. Test execution, analytical instruments, result validation, clinical diagnosis and patient longitudinal records belong to separately governed systems with explicit integration contracts.

لا تتحول نواة BLS إلى نظام LIMS. تنفيذ الفحوصات والأجهزة التحليلية واعتماد النتائج والتشخيص والسجل الصحي الطولي للمريض تقع ضمن أنظمة مستقلة ذات عقود تكامل وحوكمة واضحة.

### 3.3 Future modules — separate bounded contexts / وحدات مستقبلية مستقلة

Potential modules may be evaluated in phases after the BLS pilot is stable:

- **Institutional correspondence and document circulation / المراسلات وتداول الوثائق:** incoming/outgoing correspondence, routing, acknowledgements, deadlines and immutable document references.
- **Medical and laboratory logistics / اللوجستيات الطبية والمختبرية:** requests, dispatch, receipt, inventory movements and traceability for approved supplies.
- **Equipment and maintenance / الأجهزة والصيانة:** asset register, service requests, preventive maintenance, calibration schedules and handover records.
- **Administrative requests / الطلبات الإدارية:** controlled workflows for maintenance, procurement requests, approvals and inter-facility service requests.
- **Public-health program operations / برامج الصحة العامة:** approved program forms, referrals, specimen workflows, aggregate indicators and exception follow-up.
- **Quality and compliance / الجودة والامتثال:** controlled procedures, corrective actions, inspections and evidence records.
- **Workforce and training integrations / تكاملات الموارد البشرية والتدريب:** organizational assignment and training status through approved interfaces; the BLS database is not the HR master system.
- **Interoperability / التشغيل البيني:** API and event adapters for authorized Ministry systems, national registries and external partners.

Each module requires its own owner, legal basis, data classification, workflow map, threat model, acceptance criteria and release gate. Modules must not share unrestricted database tables.

كل وحدة تحتاج مالكاً وظيفياً وسنداً قانونياً وتصنيفاً للبيانات وخريطة إجراءات وتحليلاً للتهديدات ومعايير قبول وبوابة إصدار. لا يجوز مشاركة جداول قواعد البيانات بين الوحدات دون حدود وصول واضحة.

## 4. Multi-level tenancy and authorization / تعدد المؤسسات والصلاحيات

Use one logical platform with explicit organizational scopes. Do not equate an organizational hierarchy with unrestricted parent access.

- Every user is attached to one or more approved organizational scopes with effective dates.
- A parent organization does not automatically gain access to every sensitive record of descendants.
- Central oversight reports must use separately granted aggregate permissions; row-level operational access remains purpose-limited.
- Resource authorization must check the acting user, action, resource, organization, workflow state and declared purpose.
- Cross-governorate access is denied by default and enabled only by an approved route, delegation or central mandate.
- Administrative impersonation is prohibited unless a separately audited break-glass process is formally approved.
- Deactivation, transfer and temporary delegation must preserve historical authorship and custody attribution.

يُمنح المستخدم نطاقاً مؤسسياً محدداً، ولا تعني تبعية المؤسسة لجهة أعلى أن الجهة الأعلى تستطيع الاطلاع تلقائياً على كل سجل حساس. تقارير الإشراف المركزي تكون بصلاحيات تجميع منفصلة ومقيدة بالغرض.

## 5. Data and integration architecture / البيانات والتكامل

- Keep the current modular-monolith deployment for the pilot; do not introduce microservices or Kubernetes without measured operational need.
- Keep bounded contexts separated in code and database schemas, with explicit service interfaces.
- Use PostgreSQL as the authoritative central record store for the current web platform.
- Treat local SQLite/IndexedDB queues as temporary, encrypted operational stores; local writes are not central acknowledgements.
- Use an outbox or equivalent reliable event-publication pattern for integration events.
- Version all public APIs and event schemas; define compatibility and deprecation windows.
- Use stable UUID identifiers; never use names, national IDs or patient identifiers in specimen barcodes.
- Integrations with national identity, HR, LIMS, hospital systems, inventory or finance require written authority, data minimization and contract tests.
- Do not send identifiable health data to external AI services. Any future AI feature must be opt-in, locally governed where feasible, auditable and independently evaluated.

## 6. Deployment topology / بنية النشر

### Pilot

- One primary application/database environment in an approved Iraqi public-sector facility.
- A separate recovery site with encrypted backups and PostgreSQL WAL/replication after rehearsal.
- Directorate LAN access independent of the public Internet uplink.
- PWA as the low-cost browser/mobile client.
- PySide6 desktop client remains excluded from handling sensitive production data until its local database and attachments are fully encrypted and key lifecycle is tested.

### Governorate and national expansion

Scale by measured capacity, not by premature infrastructure complexity:

1. Start with one directorate and a controlled number of facilities.
2. Measure concurrent users, specimen throughput, attachment volume, sync backlog, API latency and WAN outage patterns.
3. Add read replicas, queue workers or a sector edge relay only when the metrics justify them.
4. Keep a single authoritative write leader for custody state unless a formally designed consensus/reconciliation model is independently tested.
5. Use sector edge nodes only as store-and-forward relays or approved local service caches; they must not create conflicting final custody authorities.
6. Plan capacity and recovery per failure domain and governorate network quality.

## 7. Cloudflare positioning / دور Cloudflare

Cloudflare may provide DNS, TLS termination, DDoS mitigation, static asset delivery and Tunnel connectivity where approved. It is an edge/security layer, not the database, identity authority or disaster-recovery system.

- Never cache authenticated API responses, specimen data, patient identifiers, documents or session-bearing responses.
- Keep API and web origins same-site where practical; configure strict CORS, secure cookies and CSRF protection.
- Restrict Tunnel ingress to the required origin services; do not publish PostgreSQL, Valkey or administrative ports.
- Maintain a direct private-LAN route so internal operations continue if Cloudflare or the public Internet is unavailable.
- Confirm service terms, data processing, telemetry, jurisdiction and public-sector approvals before routing any sensitive metadata through a third-party edge.
- Free-plan limits and service availability are not an availability guarantee. A free Cloudflare account must not be the sole dependency for emergency operations.

## 8. Governance and release gates / الحوكمة وبوابات الإصدار

No module or deployment is production-ready merely because it exists in the repository or passes CI.

Required evidence:

1. Named business owner and formally approved workflow.
2. Data classification, legal basis, retention and access matrix.
3. Threat model and security review.
4. Unit, integration, migration, authorization-negative and load tests.
5. Backup restore and disaster-recovery exercise.
6. Offline synchronization and conflict-recovery tests where applicable.
7. Accessibility, Arabic/English and RTL/LTR acceptance.
8. Field testing using synthetic data before any authorized limited live pilot.
9. Training, support ownership, incident escalation and rollback plan.
10. Signed acceptance record by the responsible Ministry/Directorate authority.

## 9. Phased roadmap / خارطة الطريق المرحلية

| Phase | Scope | Exit condition |
|---|---|---|
| 0 | BLS core hardening | Security, CI, migrations and core workflows verified |
| 1 | Babylon controlled pilot | Written approval, field acceptance, restore and DR evidence |
| 2 | Governorate rollout | Capacity, support and network readiness proven |
| 3 | Multi-governorate governance | Organization registry, delegated authority and reporting tested |
| 4 | Shared Ministry platform services | Identity, audit, documents, notifications and integration contracts stable |
| 5 | Additional bounded modules | Each module independently approved and certified |
| 6 | National interoperability | Cross-system contracts, national operations and DR validated |

The phases are gates, not calendar promises. Do not begin a broad rollout while critical blockers remain open.

## 10. Immediate implementation decisions / قرارات التنفيذ الحالية

For the current BLS production-readiness stream:

- Keep the specimen and custody scope focused.
- Treat organization hierarchy and authorization as foundational platform capabilities, not as permission to add unrelated Ministry workflows now.
- Add future-module extension points only where they do not increase current release risk.
- Do not merge stacked PRs or deploy production until the exact final commit passes CI and all security, backup, recovery, clinical and field gates are evidenced.
- Keep the national expansion proposal separate from the current release certification.

**Current status:** architecture proposal only. No claim is made that Ministry-wide workflows, Cloudflare production configuration, second-site replication, or national integrations have been deployed or certified.

**الحالة الحالية:** مقترح معماري فقط. لا ندعي أن إجراءات الوزارة كافة أو إعداد Cloudflare الإنتاجي أو النسخ المتماثل في الموقع الثاني أو التكاملات الوطنية قد نُشرت أو اعتُمدت.
