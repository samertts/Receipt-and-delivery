# ميثاق المشروع | BLS-Track Project Charter

## 1. السلطة والنطاق | Authority and scope

هذا الميثاق يحكم مستودع `samertts/Receipt-and-delivery` ومشروع BLS-Track فقط. يحل محل أي توجيهات عامة قديمة في هذا المستودع تتعامل معه كمنصة وطنية موحدة أو نظام متعدد القطاعات.

This charter governs only the `samertts/Receipt-and-delivery` repository and BLS-Track. It supersedes older repository instructions that treated this codebase as a unified national platform or a multi-domain system.

**المنتج:** نظام بابل لتتبع العينات المختبرية — Babylon Laboratory Specimen Tracking System.

## 2. الغرض | Purpose

تسجيل وتتبع العينة المختبرية الفردية وسلسلة حيازتها أثناء انتقالها بين المركز الصحي والقطاع والمختبر المستلم، وإدارة الشحنات والاستثناءات والنماذج المصاحبة وسجل التدقيق.
Register and track each individual laboratory specimen and its chain of custody as it moves between health centres, sectors and receiving laboratories, including shipments, exceptions, associated forms and audit evidence.

## 3. حدود المنتج | Product boundary

- العينة الفردية هي وحدة التتبع الأساسية. / The individual specimen is the primary tracking unit.
- الشحنة وسيلة تجميع ونقل ولا تحل محل هوية العينة. / A shipment groups specimens for transport and does not replace specimen identity.
- المشروع ليس LIMS ولا ينفذ التحاليل أو يعتمد النتائج أو يصدر تشخيصات. / This is not a LIMS and does not perform tests, approve results or issue diagnoses.
- لا توسع النطاق إلى إدارة موارد أو مخزون أو موظفين أو ترصد شامل أو منصة وطنية دون قرار مستقل. / Do not expand into workforce, inventory, surveillance or national-platform domains without a separate decision.

## 4. قواعد البيانات والحيازة | Data and custody rules

1. لا تولد عينات فردية من إجماليات تاريخية. / Never fabricate individual specimens from historical aggregates.
2. سجل الحيازة append-only؛ التصحيح حدث جديد مع السبب والمنفذ. / Custody history is append-only; corrections are new events with reason and actor.
3. QR/Barcode لا يحتوي معرفات المريض أو التشخيص. / QR/barcodes must not contain patient identifiers or diagnoses.
4. لا تستخدم بيانات حقيقية قبل الموافقة وإغلاق بوابات الإنتاج. / No real data before authorization and production-gate closure.
5. أقل صلاحية وعزل مؤسسي مفروضان في الخادم، لا الواجهة فقط. / Least privilege and organization isolation are enforced server-side, not only in the UI.

## 5. اللغات | Language parity

كل واجهة مستخدم ووثيقة تشغيلية أو فنية يجب أن تكون بالعربية والإنجليزية بتكافؤ معلوماتي. العربية RTL والإنجليزية LTR، ويجب اختبار الاتجاهين على الأجهزة المستهدفة.
Every user interface and operational/technical document must provide equivalent Arabic and English content. Arabic is RTL, English is LTR, and both directions must be tested on target devices.

## 6. التقنية | Technology

الأساس الحالي: Vue 3 PWA وFastAPI وPostgreSQL. يبدأ التطوير كتطبيق modular monolith. لا تضف بنية microservices أو خدمات خارجية مدفوعة دون حاجة مثبتة.
Current foundation: Vue 3 PWA, FastAPI and PostgreSQL. Development starts as a modular monolith. Do not add microservices or paid external services without a validated need.

## 7. التشغيل دون اتصال | Offline operation

يدعم الإصدار الحالي تسجيل العينة محلياً في قائمة مشفرة ومزامنتها لاحقاً فقط. إرسال الشحنة وتأكيد الاستلام وإرسال النماذج تتطلب اتصالاً بالخادم. لا تعرض العمليات المحلية على أنها تأكيد مركزي.
The current release supports only local specimen-registration queuing with later synchronization. Shipment dispatch, receipt confirmation and form submission require server connectivity. Never present local actions as central confirmation.

## 8. الاستضافة والتعافي | Hosting and recovery

الهدف خادم مركزي وموقع استعادة منفصل داخل الحوكمة العراقية المعتمدة. النسخ الاحتياطي وreplication وfailover لا تعد منفذة حتى نشرها واختبار الاستعادة والتحويل فعلياً.
The target is a central server and separate recovery site under approved Iraqi governance. Backups, replication and failover are not considered implemented until deployed and verified through actual restore and failover exercises.

## 9. الفروع والتغيير | Branch and change control

- لا تطوير مباشر على `main`. / No direct development on `main`.
- كل تغيير في فرع تطوير أو فرع مهمة معتمد. / Changes belong on an approved development/task branch.
- اقرأ SHA الحالي قبل تحديث الملف واستخدم optimistic concurrency. / Read the current SHA before editing and use optimistic concurrency.
- لا force-push ولا حذف تاريخ أو بيانات. / No force-push or destructive history/data changes.
- لا دمج أو نشر دون CI ناجح ومراجعة وموافقة صريحة. / No merge or deployment without passing CI, review and explicit approval.
- حماية الفرع الرئيسي يجب تفعيلها في إعدادات GitHub؛ حالة الحماية الحالية غير مفعلة ولا يجوز افتراضها. / Main-branch protection must be enabled in GitHub settings; current protection is not enabled and must not be assumed.

## 10. بوابات الإنتاج | Production gates

MFA للحسابات الحساسة، عزل المؤسسات وIDOR، اختبارات التزامن والمزامنة، سجل حيازة append-only، نسخ مشفرة واستعادة معزولة، موقع DR، اعتماد النماذج وأنواع العينات، اختبار ميداني، وموافقة خطية.
Privileged-account MFA, organization isolation and IDOR, concurrency/synchronization tests, append-only custody, encrypted backups and isolated restore, DR site, form/specimen approval, field validation and written authorization.

## 11. صلاحية الوثائق | Documentation authority

الوثائق المرجعية هي README وARCHITECTURE وAPI وSECURITY وDEPLOYMENT وBLS_TRACK_OPERATIONS وخطة التأهيل والأدلة المشار إليها في فهرس الوثائق. الملفات القديمة الخاصة بالإيصالات أو الإصدارات التاريخية لا تتغلب على هذه الوثائق.
Authoritative documents are README, ARCHITECTURE, API, SECURITY, DEPLOYMENT, BLS_TRACK_OPERATIONS, the rehabilitation plan and guides listed in the documentation index. Legacy receipt and historical release files do not override them.

