# خارطة مراحل التنفيذ | BLS-Track Phase Execution Plan

## الحالة العامة | Overall status

**الحالة: تطوير وتأهيل — غير معتمد للإنتاج.** لا تعتبر أي مرحلة مكتملة دون دليل commit واختبار ومراجعة. لا تستخدم بيانات صحية حقيقية في أي مرحلة.
**Status: Development and rehabilitation — not production-approved.** No phase is complete without commit evidence, tests and review. Do not use real health data at any stage.

## المرحلة 0 — ضبط النطاق والحوكمة | Scope and governance

**الحالة: منفذة جزئياً / Partially complete**

- تثبيت اسم BLS-Track وحدود المنتج. / Fix product name and scope.
- فصل BLS عن التطبيق القديم وعن فكرة المنصة الوطنية. / Separate BLS from the legacy app and national-platform concepts.
- توحيد اللغة العربية والإنجليزية في الوثائق والواجهات. / Establish Arabic/English parity across docs and UI.
- حماية `main` ومراجعة إعدادات المستودع. / Protect `main` and review repository settings.

**المتبقي:** تفعيل branch protection من إعدادات GitHub؛ الفرع الرئيسي غير محمي في آخر فحص.
**Remaining:** Enable branch protection in GitHub settings; main was unprotected at the last inspection.

## المرحلة 1 — أساس المجال والبيانات | Domain and data foundation

**الحالة: أساس موجود ويحتاج تحقق شامل / Foundation exists; comprehensive validation required**

- عينة فردية، شحنة، مؤسسة، نوع عينة، نموذج، سجل حيازة وتدقيق.
- Individual specimen, shipment, organization, specimen type, form, custody and audit records.
- تحقق من القيود والفهارس والترحيلات وسلامة العلاقات.
- Validate constraints, indexes, migrations and relational integrity.

## المرحلة 2 — المصادقة وعزل المؤسسات | Authentication and organization isolation

**الحالة: جزئية / Partial**

- مصادقة حساب فردي وصلاحيات خادم.
- Individual-account authentication and backend permissions.
- اختبارات IDOR ومنع الوصول بين المؤسسات.
- IDOR and cross-organization denial tests.
- MFA للحسابات الحساسة.
- Privileged-account MFA.

**مانع:** MFA غير منفذ حالياً؛ لا اعتماد إنتاجي.
**Blocker:** MFA is not implemented; production approval is blocked.

## المرحلة 3 — دورة العينة والشحنة | Specimen and shipment lifecycle

**الحالة: أساس UI/API موجود، يلزم اختبار شامل / UI/API foundation exists; full testing required**

- تسجيل العينة وQR/Barcode.
- Specimen registration and QR/barcode.
- إنشاء الشحنة والإرسال والاستلام الجزئي والاستثناءات والفقد والاسترداد.
- Shipment creation, dispatch, partial receipt, exceptions, missing and recovery.
- التحقق من كل انتقال وصلاحية وتزامن.
- Validate every transition, permission and concurrency path.

## المرحلة 4 — النماذج | Forms

**الحالة: منشئ وإصدارات ومسودات موجودة / Builder, versioning and drafts exist**

- نماذج NBS/DBS وPHC كبداية.
- NBS/DBS and PHC starter forms.
- اعتماد مختبري/سريري مستقل قبل النشر التشغيلي.
- Separate laboratory/clinical approval before operational publication.

## المرحلة 5 — PWA واللغات | PWA and localization

**الحالة: جزئية / Partial**

- إكمال العربية والإنجليزية في كل صفحة ورسالة وحالة.
- Complete Arabic/English parity on every page, message and state.
- اختبار RTL/LTR على الهاتف والكمبيوتر.
- RTL/LTR testing on mobile and desktop.
- تحسين إمكانية الوصول وحالات الخطأ والتحميل والفراغ.
- Accessibility, error, loading and empty-state improvements.

## المرحلة 6 — العمل دون اتصال | Offline workflow

**الحالة: محدودة / Limited**

- الموجود: قائمة مشفرة لتسجيل العينات فقط.
- Implemented: encrypted queue for specimen registration only.
- المتبقي: اختبارات فقد الجهاز والتعارض وإعادة المحاولة والمزامنة.
- Remaining: device-loss, conflict, retry and synchronization tests.
- إرسال الشحنات والاستلام والنماذج تبقى online-only.
- Shipment dispatch/receipt and forms remain online-only.

## المرحلة 7 — الأجهزة والطباعة | Devices and printing

**الحالة: تكامل متصفح أولي / Initial browser integration**

- اختبار QR وCode 128 والملصقات والطابعات والماسحات الفعلية.
- Field-test QR, Code 128, labels, printers and scanners.
- منع تضمين معرفات المرضى.
- Prevent patient identifiers in labels.

## المرحلة 8 — التقارير والتدقيق | Reporting and audit

**الحالة: جزئية / Partial**

- تقارير مجمعة دون معرفات المرضى.
- Aggregated reports without patient identifiers.
- اختبار دقة التوقيت ونطاق المؤسسة وسجل التدقيق.
- Validate timezone, organization scope and audit history.

## المرحلة 9 — الاستمرارية والتعافي | Continuity and disaster recovery

**الحالة: تصميم فقط؛ غير منشور / Design only; not deployed**

- نشر نسخ احتياطية مشفرة وأرشفة WAL.
- Deploy encrypted backups and WAL archiving.
- موقع ثانوي وreplication وfencing وfailover.
- Secondary site, replication, fencing and failover.
- اختبارات استعادة وقياس RPO/RTO.
- Restore drills and measured RPO/RTO.

## المرحلة 10 — التجربة الميدانية | Controlled field pilot

**الحالة: لم تبدأ / Not started**

- اختيار مركز صحي وقطاع ومختبر واحد.
- Select one health centre, sector and receiving laboratory.
- بيانات اصطناعية أولاً، تدريب، قياس، خطة تراجع.
- Synthetic data first, training, measurement and rollback plan.
- موافقة خطية قبل أي بيانات حقيقية.
- Written approval before any real data.

## معايير إغلاق المشروع | Project exit criteria

- جميع اختبارات CI ناجحة على commit الإصدار. / All CI checks pass on the release commit.
- لا ثغرات حرجة/عالية مفتوحة دون قبول مخاطر رسمي. / No unresolved critical/high findings without formal risk acceptance.
- MFA وعزل مؤسسي وسجل حيازة غير قابل للتعديل مثبتة. / MFA, organization isolation and immutable custody are proven.
- النسخ والاستعادة وDR مجربة. / Backup, restore and DR are exercised.
- النماذج وأنواع العينات ومسارات النقل معتمدة. / Forms, specimen types and routes are approved.
- نجاح تجربة ميدانية وموافقة الجهة الصحية. / Successful field pilot and health-authority approval.

