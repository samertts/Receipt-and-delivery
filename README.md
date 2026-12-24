# BLS-Track | نظام بابل لتتبع العينات المختبرية

**Babylon Laboratory Specimen Tracking System**

> **حالة المشروع | Project status:** تطوير وتأهيل — غير معتمد للإنتاج.  
> Development and rehabilitation — not approved for production.

## العربية

### تعريف المشروع ونطاقه

BLS-Track نظام متخصص لتسجيل وتتبع **العينات المختبرية الفردية** وسلسلة حيازتها أثناء انتقالها بين المراكز الصحية والقطاعات والمختبرات المستلمة. يدير هوية العينة والشحنة والاستلام والتسليم والاستثناءات والنماذج المرتبطة وسجل التدقيق.

هذا المشروع **ليس LIMS**، ولا ينفذ التحاليل أو يعتمد النتائج أو يصدر تشخيصاً، ولا يستبدل نظام إدارة المختبر.

### الوظائف المستهدفة

- تسجيل كل عينة فعلية بمعرف فريد؛ لا تُنشأ عينات مصطنعة من إجماليات تاريخية.
- تجميع العينات في شحنات وتتبع الجهة المرسلة والمستلمة.
- توثيق سلسلة الحيازة بأحداث غير قابلة للتعديل أو الحذف من المسار الاعتيادي.
- دعم QR/Barcode دون تضمين اسم المريض أو رقمه الوطني أو هاتفه أو تشخيصه.
- إدارة المؤسسات ضمن هيكل تنظيمي وصلاحيات يفرضها الخادم.
- إدارة النماذج وإصداراتها، ومنها نماذج غربلة حديثي الولادة NBS/DBS ونماذج فحوص الرعاية الصحية الأولية؛ ولا تعد النماذج معتمدة سريرياً قبل موافقة الجهة المختصة.
- تقارير تشغيلية مجمعة وسجل تدقيق.

### حدود الاتصال

يدعم المسار الحالي تسجيل العينة محلياً في قائمة مشفرة ومزامنتها لاحقاً. لا يعني ذلك أن النظام يعمل دون إنترنت بالكامل. إرسال الشحنات وتأكيد التسليم والاستلام وإرسال النماذج تتطلب اتصالاً بالخادم في الإصدار الحالي. لا تصبح العملية المحلية مؤكدة مركزياً قبل إقرار الخادم.

### التقنية

| الطبقة | التقنية |
|---|---|
| الواجهة | Vue 3 / PWA |
| API | Python / FastAPI |
| قاعدة البيانات | PostgreSQL |
| المزامنة المحلية المحدودة | تخزين متصفح مشفر لتسجيل العينة فقط |
| التحقق والنشر | Docker / GitHub Actions |
| التعريف | QR / Barcode |

تطبيق PySide6/SQLite الموجود في المستودع تطبيق تاريخي منفصل، لا يحقق تكافؤ مسار BLS الفردي، وتشفير قاعدة بياناته ومرفقاته بالكامل غير مكتمل. لا يستخدم مع بيانات صحية حقيقية. ولا يعني وجود PWA توفر تطبيق Android أو iOS أصلي.

### الاستضافة والاستمرارية

الهدف خادم مركزي داخل بيئة صحية/حكومية عراقية معتمدة وخادم استعادة في موقع منفصل. هذا هدف معماري وليس إثباتاً على نشر النسخ الاحتياطي أو replication أو failover. يجب عدم كشف PostgreSQL على الإنترنت، ويجب قياس RPO/RTO واختبار الاستعادة قبل اعتمادها.

### ملاحظة حول تقارير الاعتماد التاريخية

يحتوي المستودع على تقارير قديمة تحمل عناوين مثل Certification وProduction Readiness وNational Platform. هذه التقارير لا تثبت جاهزية BLS-Track الحالي ولا تتقدم على بوابات الإصدار الواردة هنا؛ يجب ربط أي دليل اعتماد بالـcommit الحالي وبنطاق العينات المختبرية فقط.

### موانع الإنتاج

- MFA للحسابات الحساسة.
- اختبار عزل المؤسسات والصلاحيات وIDOR.
- ترحيلات PostgreSQL واختبارات التزامن ومنع التكرار.
- نشر النسخ الاحتياطية المشفرة واختبار الاستعادة وموقع DR.
- اعتماد أنواع العينات والنماذج ومسارات النقل.
- اختبار ميداني للملصقات والطابعات والماسحات.
- تجربة مضبوطة وموافقة خطية من الجهة الصحية المختصة.

لا تستخدم بيانات مرضى أو عينات حقيقية ولا تعلن الجاهزية الإنتاجية قبل إغلاق هذه الموانع بدليل موثق.

### الترخيص | License

الترخيص الموجود في [LICENSE](LICENSE) هو MIT. النص القانوني الأصلي محفوظ باللغة الإنجليزية لتجنب تغيير صياغته القانونية؛ راجع الملف نفسه قبل إعادة الاستخدام أو التوزيع.
The repository's [LICENSE](LICENSE) is MIT. The canonical legal text remains in English to avoid changing its legal wording; consult the file itself before reuse or redistribution.

### الوثائق الأساسية

- [فهرس الوثائق المرجعية | Documentation index](DOCUMENTATION_INDEX.md)

- [العمارة التقنية | Architecture](ARCHITECTURE.md)
- [سياسة الأمن | Security](SECURITY.md)
- [ضوابط التشغيل والإصدار | Operations](docs/BLS_TRACK_OPERATIONS.md)
- [خطة التأهيل | Rehabilitation plan](docs/BLS_TRACK_REHABILITATION_PLAN.md)
- [معيار الواجهة | UI standard](docs/BLS_TRACK_UI_MODERNIZATION.md)
- [دليل المستخدم | User guide](USER_GUIDE.md)
- [دليل مسؤول النظام | Administrator guide](ADMIN_GUIDE.md)
- [فهرس النماذج | Form catalogue](docs/BLS_TRACK_FORM_CATALOG.md)
- [المساهمة | Contributing](CONTRIBUTING.md)

## English

### Product definition and scope

BLS-Track is a focused system for registering and tracking **individual laboratory specimens** and their chain of custody as they move between health centres, sectors and receiving laboratories. It manages specimen identity, shipments, handover and receipt, exceptions, associated forms and audit evidence.

This project is **not a LIMS**. It does not perform laboratory tests, approve results, issue diagnoses or replace a laboratory information system.

### Intended capabilities

- Register each physical specimen with a unique identifier; never fabricate individual specimens from historical aggregate counts.
- Group specimens into shipments and track sending and receiving organizations.
- Record custody as append-only events; ordinary workflows must not edit or delete historical custody.
- Support QR/barcodes without patient names, national IDs, phone numbers or diagnoses in their payloads.
- Manage organizations in a hierarchy with server-enforced authorization scopes.
- Manage versioned forms, including newborn screening NBS/DBS and primary-health-care laboratory forms. Forms are not clinically approved until the responsible authority approves them.
- Provide aggregated operational reports and audit logs.

### Connectivity boundary

The current workflow supports local specimen-registration requests in an encrypted queue with later synchronization. This is not full offline operation. Shipment dispatch, delivery/receipt confirmation and form submission require server connectivity in the current release. A local request is not centrally confirmed until acknowledged by the server.

### Technology

| Layer | Technology |
|---|---|
| User interface | Vue 3 / PWA |
| API | Python / FastAPI |
| Database | PostgreSQL |
| Limited local synchronization | Encrypted browser storage for specimen registration only |
| Validation and delivery | Docker / GitHub Actions |
| Identification | QR / Barcode |

The repository also contains a legacy PySide6/SQLite application. It does not provide equivalent individual BLS specimen workflows, and full database/attachment encryption is incomplete. Do not use it with real health data. A PWA is not a native Android or iOS application.

### Hosting and continuity

The target is a central service in an approved Iraqi public-sector/health environment with a recovery server at a separate site. This is a target architecture, not proof that backups, replication or failover are deployed. PostgreSQL must never be exposed directly to the public Internet. RPO/RTO must be measured and recovery tested before approval.

### Historical certification reports

The repository contains older reports titled Certification, Production Readiness and National Platform. They do not establish current BLS-Track readiness and do not override the release gates in this README. Any approval evidence must be tied to the exact current commit and the individual-specimen scope.

### Production blockers

- MFA for privileged accounts.
- Organization-isolation, authorization and IDOR tests.
- PostgreSQL migrations, concurrency and idempotency tests.
- Deployed encrypted backups, verified restore and a DR site.
- Approval of specimen types, forms and transport routes.
- Field tests for labels, printers and scanners.
- A controlled pilot and written approval from the responsible health authority.

Do not use real patient/specimen data or claim production readiness until every blocker is closed with documented evidence.

### License

The repository uses the MIT License; see [LICENSE](LICENSE) for the canonical terms.

### Repository documentation

- [Documentation index | فهرس الوثائق المرجعية](DOCUMENTATION_INDEX.md)

See the links in the Arabic section above. The same documents contain the corresponding English requirements and instructions.
