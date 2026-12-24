# خطة التأهيل والتنفيذ | BLS-Track Rehabilitation and Delivery Plan

**المستودع | Repository:** `samertts/Receipt-and-delivery`  
**فرع العمل الحالي | Current working branch:** `feature/bls-ui-modernization-2026`  
**الأساس الوظيفي | BLS functional base:** `feature/bls-track-specimen-v2`  
**الفرع الرئيسي | Main:** يجب أن يبقى دون تطوير مباشر أو دمج غير معتمد. / No direct development or unapproved merge.

## 1. القرارات التشغيلية | Operating decisions

- خادم مركزي مع موقع احتياطي منفصل جغرافياً؛ ليس خادماً ثانياً قابلاً للكتابة بالتوازي. / Central service with a geographically separate recovery site; never a second writable primary.
- استخدام الشبكة الداخلية المعتمدة للوصول المحلي عند انقطاع الإنترنت العام. / Use the approved private network for local access during public-Internet outages.
- PWA هو العميل الحالي لمسار العينة الفردية. / The PWA is the current client for individual specimen workflows.
- تطبيق PySide6/SQLite تاريخي وغير معتمد لبيانات صحية حقيقية حتى اكتمال التشفير وتكافؤ الوظائف والمراجعة الأمنية. / The legacy PySide6/SQLite client is not approved for real health data until encryption, workflow parity and security review are complete.
- لا microservices ولا Kubernetes في المرحلة التجريبية ما لم تظهر حاجة مقاسة ومبررة. / No microservices or Kubernetes in the pilot without a measured and justified need.
- QR/Barcode لا يحتوي بيانات تعريف المريض أو التشخيص. / QR/barcodes must not contain patient identifiers or diagnoses.

## 2. مسار العمل المستهدف | Target workflow

1. تسجيل عينة مادية واحدة بمعرف فريد ومفتاح idempotency ورمز آمن للخصوصية. / Register one physical specimen with a unique ID, idempotency key and privacy-safe token.
2. ربطها بنوع عينة معتمد ومؤسسة الجمع والوقت ومرجع الطلب ونموذج اختياري معتمد. / Associate an approved specimen type, collection organization/time, order reference and optional approved form.
3. السماح بالإرسال فقط عبر مسار نشط ومصرح به للمرسل والمستلم ونوع العينة والبرنامج. / Dispatch only on an active authorized route for sender, receiver, specimen type and programme.
4. مطابقة الشحنة عند الاستلام بمسح كل عينة. / Reconcile the shipment at receipt by scanning each specimen.
5. تسجيل المقبول أو المحجور أو المرفوض أو المفقود مع حفظ آخر موقع مؤكد. / Record accepted, quarantined, rejected or missing states while preserving the last confirmed location.
6. توثيق الحيازة كأحداث append-only وعدم محو التاريخ. / Record custody as append-only events and never erase history.

## 3. الحدود الحالية للعمل دون اتصال | Current offline boundary

المتوفر: تسجيل عينة محلياً في قائمة مشفرة مع مزامنة لاحقة. لا يعتبر التسجيل مؤكداً مركزياً قبل إقرار الخادم.
Available: local specimen registration in an encrypted queue with later synchronization. It is not centrally confirmed until acknowledged by the server.

غير المتوفر في الإصدار الحالي: إرسال الشحنة وتأكيد استلامها وإرسال النماذج دون اتصال، وكذلك خادم قطاع محلي/edge node. لا تكتب وثائق أو واجهات توحي بأنها منفذة.
Not available in the current release: offline shipment dispatch, receipt confirmation, form submission, or a sector-local edge node. Do not document or present these as implemented.

أي تطوير لاحق لأحداث الحيازة دون اتصال يتطلب أحداثاً موقعة append-only ومعرفات فريدة ومراجعة التعارضات واختبارات المصالحة.
Any future offline custody-event workflow requires signed append-only events, unique IDs, conflict review and reconciliation tests.

## 4. الأمن والبيانات | Security and data

- هرم مؤسسات وصلاحيات enforced في الخادم. / Organization hierarchy and permissions enforced by the backend.
- مستخدم ضمن مؤسسة ونطاق معتمد، مع رفض افتراضي عند غموض الصلاحية. / Users operate within approved organization scopes; fail closed on ambiguity.
- مسارات الإرسال قوائم سماح صريحة. / Dispatch routes are explicit allow-lists.
- أحداث الحيازة لا تقبل UPDATE/DELETE/TRUNCATE من دور التشغيل. / Runtime role cannot UPDATE/DELETE/TRUNCATE custody events.
- لا تستخدم بيانات حقيقية في التطوير والاختبار. / No real data in development or tests.
- بصمة الملف أو hash لا تعني تشفير المحتوى. / A file hash does not encrypt its contents.

## 5. الأداء والتوسع | Performance and scaling

ابدأ كتطبيق modular monolith. استخدم pagination وحدوداً لحجم الصفحة والشحنة. حمّل ماسح الباركود والتقارير وإدارة النماذج عند الحاجة. لا تضف خدمات إلزامية أو OCR أو AI أو SaaS مدفوعاً دون حالة استخدام مثبتة.
Start as a modular monolith. Paginate lists and cap page and shipment sizes. Lazy-load barcode scanning, reports and form administration. Do not add mandatory services, OCR, AI or paid SaaS without a validated use case.

## 6. التعافي من الكوارث | Disaster recovery

- نسخة احتياطية كاملة مشفرة يومياً وأرشفة WAL مستمرة إلى الموقع المنفصل هدف مطلوب، وليست حالة منفذة مثبتة. / Daily encrypted full backups and continuous WAL archiving to the separate site are required targets, not proven deployed capabilities.
- RPO <= 5 دقائق وRTO <= 60 دقيقة أهداف أولية في وثيقة التشغيل، غير مقاسة وغير معتمدة بعد. / RPO <= 5 minutes and RTO <= 60 minutes are provisional targets in the operations document; they are not measured or approved.
- توجد قيمة RTO مختلفة في وثائق النشر القديمة؛ يجب حسم التعارض واعتماد هدف واحد قبل الإنتاج. / Legacy deployment documentation contains a different RTO; resolve and approve one target before production.
- لا failover تلقائي دون fencing واختبار منع split-brain. / No automatic failover without fencing and split-brain prevention tests.
- اختبار استعادة معزول شهري وتمرين DR ربع سنوي بعد نشر البنية. / Monthly isolated restore and quarterly DR exercise after infrastructure deployment.

## 7. بوابات الإصدار | Release gates

- [ ] migrations تعمل من قاعدة فارغة ومن آخر إصدار مدعوم. / Migrations work from empty and last supported schemas.
- [ ] CI الخلفي والأمامي واختبارات الواجهة والعميل القديم المتأثر خضراء. / Backend/frontend CI and affected client tests pass.
- [ ] tenant/org isolation وIDOR واختبارات الصلاحيات ناجحة. / Organization isolation, IDOR and authorization tests pass.
- [ ] idempotency والتزامن والاستلام الجزئي وإعادة المحاولة مختبرة. / Idempotency, concurrency, partial receipt and retry tested.
- [ ] قائمة offline والتعارضات وفقد الجهاز مختبرة. / Offline queue, conflicts and device-loss scenarios tested.
- [ ] append-only trigger وصلاحيات قاعدة البيانات مختبرة. / Append-only trigger and database privileges tested.
- [ ] النسخ الاحتياطي والاستعادة وDR موثقة ومقاسة. / Backup, restore and DR demonstrated and measured.
- [ ] أنواع العينات والنماذج والمسارات معتمدة من المختبر/الصحة العامة. / Specimen types, forms and routes approved by laboratory/public-health owners.
- [ ] اختبار الطباعة والباركود والماسحات ميدانياً. / Printing, barcode and scanner field tests complete.
- [ ] خطة تدريب وتراجع وموافقة تجربة محدودة معتمدة. / Training, rollback and controlled-pilot plans approved.

## 8. الحالة الحالية | Current status

تم تأهيل وثائق النطاق والعمارة والأمن، وتطوير أساس واجهة PWA ومسارات العينة والشحنة والنماذج. هذه التغييرات لا تثبت الجاهزية الإنتاجية. توجد فجوات مفتوحة في MFA والنسخ الاحتياطي وDR والتحقق الشامل والاعتماد الميداني.
Scope, architecture and security documentation have been rehabilitated, and the PWA foundation plus specimen, shipment and form workflows are under development. These changes do not establish production readiness. MFA, backups, DR, full verification and field approval remain open gaps.
