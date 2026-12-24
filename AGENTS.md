# تعليمات المساهمين والوكلاء | AGENTS.md — BLS-Track

## 1. نطاق المنتج | Product scope

هذا المستودع مخصص لـ**BLS-Track**: نظام تتبع العينات المختبرية الفردية والنماذج المصاحبة لها أثناء انتقالها بين المراكز الصحية والقطاعات والمختبرات المستلمة.
This repository is dedicated to **BLS-Track**: tracking individual laboratory specimens and associated forms as they move between health centres, sectors and receiving laboratories.

لا توسع النطاق إلى LIMS أو نظام معلومات سريري أو منصة تحليلات مختبرية أو منصة صحية وطنية دون قرار مشروع مستقل. لا ينفذ BLS-Track التحاليل ولا يعتمد النتائج ولا يصدر تشخيصات.
Do not expand the scope into a LIMS, clinical information system, laboratory analytics platform or national health platform without a separate project decision. BLS-Track does not perform tests, approve results or issue diagnoses.

## 2. السياق المطلوب قبل التغيير | Required context before changes

1. اقرأ الأقسام ذات الصلة من [ميثاق المشروع](CONSTITUTION.md) و[العمارة](ARCHITECTURE.md) و[الأمن](SECURITY.md) و[ضوابط التشغيل](docs/BLS_TRACK_OPERATIONS.md).
   Read the relevant sections of the [project charter](CONSTITUTION.md), [architecture](ARCHITECTURE.md), [security policy](SECURITY.md) and [operations controls](docs/BLS_TRACK_OPERATIONS.md).
2. راجع الفرع الحالي وحالة الملفات والترحيلات والاختبارات المرتبطة قبل التعديل.
   Review the current branch, working tree, migrations and relevant tests before editing.
3. اعتبر أحدث القرارات المعتمدة مرجعاً؛ لا تعد إحياء متطلبات قديمة من تقارير تاريخية.
   Treat the latest approved decisions as authoritative; do not revive obsolete requirements from historical reports.
4. حافظ على البيانات الأصلية وسجلات المعاملات القديمة. لا تولد عينات فردية من إجماليات مجمعة.
   Preserve original data and legacy transaction records. Never fabricate individual specimens from aggregate counts.

## 3. الفروع وحماية البيانات | Branch and data protection

- لا تطور مباشرة على `main`. / Never develop directly on `main`.
- استخدم فرع تطوير أو مهمة مسمى بوضوح. / Work on an explicitly named development/task branch.
- لا force-push ولا تعيد كتابة التاريخ ولا تحذف الفروع أو tags الإنتاج. / Do not force-push, rewrite history or delete branches/production tags.
- لا تشغل migrations مدمرة أو reset أو تحميل بيانات جماعي على قاعدة أصلية أو إنتاجية. / Never run destructive migrations, resets or bulk imports against original/production data.
- قبل ترحيل البيانات، اشترط نسخة موثقة وخطة قابلة للتراجع واختبار استعادة على نسخة منزوعة البيانات الحساسة. / Before data migration, require a verified backup, reversible plan and restore test on a sanitized copy.
- لا تدمج أو تنشر دون مراجعة وموافقة إصدار صريحة. / Do not merge or deploy without review and explicit release approval.

## 4. قواعد الهندسة | Engineering rules

- احصر المجال في هوية العينة والشحنة والحيازة والنماذج والمؤسسات والمستخدمين والتدقيق. / Keep the domain focused on specimen identity, shipments, custody, forms, organizations, users and audit.
- فرض الصلاحيات ونطاق المؤسسة في خدمات ومسارات Backend؛ إخفاء زر بالواجهة ليس حماية. / Enforce permissions and organization scope in backend services/routes; hiding a frontend button is not security.
- سجل الحيازة append-only؛ صحح الأخطاء بأحداث تعويضية وسبب واضح. / Custody history is append-only; correct errors with compensating events and explicit reasons.
- اجعل المزامنة idempotent؛ لا تنشئ المحاولات المكررة عينات أو أحداثاً مكررة. / Make synchronization idempotent; retries must not create duplicate specimens or events.
- لا تعتبر العمل المحلي المؤجل مؤكداً من الخادم. / Never treat locally queued work as server-confirmed.
- لا تدعِ دعم offline لإرسال الشحنات أو استلامها أو النماذج قبل التنفيذ والاختبار. / Do not claim offline shipment dispatch/receipt or form submission before implementation and testing.
- ضع التكاملات الخارجية خلف عقود API/event موثقة ومحددة الإصدار. لا تشارك قاعدة بيانات منتج آخر. / Put integrations behind documented versioned API/event contracts; never share another product's database.

## 5. اللغة | Language parity

كل تغيير ظاهر للمستخدم وكل وثيقة فنية أو تشغيلية يجب أن تكون بالعربية والإنجليزية بتكافؤ المعنى. اختبر RTL للعربية وLTR للإنجليزية.
Every user-facing change and every technical/operational document must provide equivalent Arabic and English content. Test Arabic RTL and English LTR.

لا تترك رسائل الخطأ أو الأزرار أو حالات الفراغ أو التلميحات بلغة واحدة.
Do not leave error messages, buttons, empty states or hints in only one language.

## 6. الأمن والخصوصية | Security and privacy

- لا تودع بيانات اعتماد أو tokens أو مفاتيح خاصة أو بيانات مرضى أو معرفات عينات أو exports إنتاجية. / Never commit credentials, tokens, private keys, patient data, specimen identifiers or production exports.
- استخدم بيانات اصطناعية في الاختبارات والصور والعروض وCI. / Use synthetic data in tests, screenshots, demos and CI.
- لا تضع معرفات المرضى أو التفاصيل السريرية في QR/Barcode أو سجلات التطبيق. / Keep patient identifiers and clinical details out of QR/barcodes and application logs.
- افشل مغلقاً عندما تكون المصادقة أو الصلاحية أو نطاق المؤسسة غير مؤكد. / Fail closed when authentication, permission or organization scope is uncertain.
- لا تدعِ اكتمال MFA أو النسخ المشفرة أو HA أو failover أو الأمن الإنتاجي دون دليل تنفيذ واختبار. / Do not claim MFA, encrypted backups, HA, failover or production security are complete without implementation and test evidence.
- عميل PySide6/SQLite القديم غير معتمد لبيانات المرضى/العينات ما دام التشفير الكامل وتكافؤ مسار BLS غير مكتملين. / The legacy PySide6/SQLite client is not approved for patient/specimen data while full encryption and BLS workflow parity remain unresolved.

## 7. التحقق | Verification

لكل تغيير:
For every change:

1. أضف أو حدث اختبارات وحدة/تكامل محددة. / Add or update focused unit/integration tests.
2. أضف اختبارات انحدار للعيوب واختبارات أمنية للإصلاحات الأمنية. / Add regression tests for defects and security tests for security fixes.
3. شغل مجموعات الاختبار المناسبة للواجهة والخادم وفحوص lint/type. / Run relevant frontend/backend tests and lint/type checks.
4. اختبر migrations على PostgreSQL مؤقتة قابلة للإتلاف. / Validate migrations against a disposable PostgreSQL database.
5. راجع diff بحثاً عن الأسرار والبيانات الشخصية والتغييرات غير المرتبطة وسلوك legacy غير مقصود. / Inspect the diff for secrets, personal data, unrelated changes and accidental legacy behavior.
6. أبلغ بالأوامر والنتائج الفعلية والفشل المعروف والمناطق غير المختبرة. لا تدعِ نجاح فحص لم ينفذ. / Report exact commands, results, known failures and untested areas. Never claim an unrun check passed.

## 8. بوابات الإصدار | Release gates

لا إصدار ولا نشر إنتاجي قبل وجود دليل على:
No release or production deployment until evidence exists for:

- المصادقة وMFA وصلاحيات نطاق المؤسسة. / Authentication, MFA and organization-scope authorization.
- سجل حيازة append-only ومزامنة idempotent. / Append-only custody and idempotent synchronization.
- اعتماد فهرس العينات وإصدارات النماذج. / Approved specimen catalogue and form versions.
- نسخ احتياطية مشفرة واستعادة معزولة وموقع استعادة ثانوي. / Encrypted backup, isolated restore and secondary recovery site.
- تحقق ميداني من QR/Barcode والماسحات والطابعات ومسارات التسليم. / Field validation of QR/barcodes, scanners, printers and handover workflows.
- مراجعة أمنية دون ثغرات حرجة/عالية مفتوحة إلا باستثناء مخاطر رسمي. / Security review with no unresolved critical/high findings unless formally risk-accepted.
- موافقة خطية من الجهة الصحية/المختبرية المختصة. / Written approval by the responsible health/laboratory authority.

نجاح CI شرط لازم لكنه غير كافٍ للجاهزية الإنتاجية.
A green CI run is necessary but not sufficient for production readiness.
