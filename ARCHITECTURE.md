# العمارة التقنية | Architecture — BLS-Track

## 1. حدود المنتج | Product boundary

**العربية:** BLS-Track نظام تتبع لاستلام وتسليم العينات المختبرية الفردية والشحنات وسلسلة حيازتها والنماذج المصاحبة لها بين المراكز الصحية والقطاعات والمختبرات المستلمة. ليس LIMS ولا ينفذ التحاليل أو يعتمد النتائج أو يصدر تشخيصات.

**English:** BLS-Track tracks individual laboratory specimen receipt, shipment movement, chain of custody and associated forms between health centres, sectors and receiving laboratories. It is not a LIMS and does not perform tests, approve results or issue diagnoses.

العينة الفردية هي وحدة التتبع الأساسية. الشحنة مجموعة نقل ولا يحل عددها محل هوية كل عينة.
The individual specimen is the primary traceable object. A shipment is a transport grouping; its count never replaces individual specimen identity.

## 2. البنية المنطقية | Logical architecture

```text
Vue 3 PWA
   │ HTTPS / versioned API
   ▼
FastAPI application
   ├── Authentication and authorization
   ├── Organization-scoped access
   ├── Specimen and shipment workflows
   ├── Append-only custody events
   ├── Form/catalog versioning
   ├── Audit and operational reporting
   ▼
PostgreSQL
```

**العربية:** واجهة PWA هي العميل النشط لمسار العينة الفردية في فرع التطوير. تطبيق PySide6/SQLite القديم لا يملك إثبات تكافؤ دورة حياة العينة، ولا يعد عميلاً إنتاجياً لـBLS.

**English:** The PWA is the active client for individual-specimen workflows in this development branch. The legacy PySide6/SQLite application has not demonstrated specimen-lifecycle parity and is not an approved production BLS client.

## 3. الكيانات الأساسية | Core domain objects

| العربية | English |
|---|---|
| المؤسسة: مركز صحي أو قطاع أو مختبر أو جهة أعلى ضمن هيكل معتمد. | Organization: health centre, sector, laboratory or higher authority in an approved hierarchy. |
| المستخدم والدور: حساب فردي وصلاحيات ضمن نطاق المؤسسة. | User and role: an individual account authorized within an organization scope. |
| العينة: مادة مختبرية فعلية ذات معرف فريد وبيانات مضبوطة. | Specimen: a physical laboratory sample with a unique identifier and controlled metadata. |
| الشحنة: مجموعة نقل ذات مرسل ومستلم وعينات وحالة إرسال/استلام. | Shipment: a transport group with sender, receiver, specimens and dispatch/receipt state. |
| حدث الحيازة: تسليم أو استلام أو استثناء أو فقد أو استرداد. | Custody event: handover, receipt, exception, loss or recovery. |
| تعريف/إصدار النموذج: مخطط مضبوط وحالة نشر وموافقة. | Form definition/version: a controlled schema with publication and approval status. |
| سجل التدقيق: أثر موثق للإجراءات الحساسة والتغييرات الإدارية. | Audit record: evidence of sensitive actions and administrative changes. |

## 4. سلامة الحيازة | Custody integrity

**العربية:** سجل الحيازة append-only. التصحيح حدث جديد منسوب إلى منفذه ويتضمن السبب؛ لا تعدل الأحداث التاريخية أو تحذف عبر المسارات الاعتيادية. الخادم هو المرجع النهائي لتأكيد إرسال الشحنة واستلامها.

**English:** Custody history is append-only. A correction is a new attributable event with a reason; ordinary workflows must not edit or delete historical events. The server is authoritative for shipment dispatch and receipt.

التسجيل المحلي المعلق ليس عينة مقبولة مركزياً حتى يتحقق الخادم منه ويقر بالمزامنة.
A locally queued registration is not centrally accepted until the server validates and acknowledges synchronization.

## 5. حدود العمل دون اتصال | Offline boundary

المتاح حالياً هو قائمة محلية مشفرة لتسجيل العينات ومزامنتها لاحقاً. لا يدعم الإصدار الحالي تأكيد إرسال الشحنة أو استلامها أو إرسال النماذج دون اتصال. تعتمد القائمة على الجهاز وملف المتصفح وقد تفقد عند حذف البيانات أو فقد الجهاز.
The current implementation provides an encrypted local queue for specimen registration and later synchronization. It does not support offline shipment dispatch, receipt confirmation or form submission. The queue is device/browser-profile local and may be lost if browser data is cleared or the device is lost.

عند المزامنة يجب إعادة التحقق من الصلاحيات والجهة ونوع العينة وقواعد الإصدار. يجب أن تكون إعادة المحاولة idempotent.
Synchronization must revalidate permissions, organization, specimen type and current rules. Retries must be idempotent.

## 6. الاستضافة | Deployment topology

الهدف خادم تطبيق وقاعدة PostgreSQL مركزيان داخل بيئة عراقية صحية/حكومية معتمدة، مع موقع استعادة منفصل جغرافياً. يمكن للمؤسسات المتصلة بالشبكة الخاصة الوصول للخادم حتى عند انقطاع الإنترنت العام.
The target is a central application and PostgreSQL service in an approved Iraqi public-sector/health environment, with a geographically separate recovery site. Facilities connected to the private network may continue to reach the central service during public-Internet outages.

هذا هدف وليس إثباتاً على تشغيل النسخ الاحتياطي أو التكرار أو failover. يجب إبقاء PostgreSQL على شبكة خاصة وعدم كشفه للإنترنت.
This is a target, not evidence that backup automation, replication or failover is operational. PostgreSQL must remain on a private network and must never be exposed to the Internet.

## 7. الأمن والخصوصية | Security and privacy

- فرض المصادقة والدور ونطاق المؤسسة في الخادم لكل عملية محمية. / Enforce authentication, role and organization scope on the server for every protected operation.
- الإغلاق الآمن عند تعذر تحديد الهوية أو الصلاحية. / Fail closed when identity or authorization is uncertain.
- منع بيانات تعريف المريض من QR/Barcode والسجلات. / Keep patient identifiers out of QR/barcodes and logs.
- فصل هويات الترحيل والتشغيل بأقل صلاحية. / Separate migration and runtime database identities with least privilege.
- MFA للحسابات الحساسة شرط إنتاجي غير مكتمل حالياً. / Privileged-account MFA is a production requirement and is currently incomplete.
- تشفير النسخ واختبار الاستعادة شرط إنتاجي. / Encrypted backups and verified restore are production requirements.

## 8. التكامل | Integration boundary

يبقى BLS-Track تطبيقاً مستقلاً. أي تكامل مستقبلي يجب أن يستخدم API أو event contract بإصدار موثق، مع تفويض وتقليل بيانات وسجل تدقيق، ولا يشارك قاعدة بيانات منتج آخر.
BLS-Track remains a distinct application. Future integrations must use documented versioned APIs or event contracts with authorization, data minimization and auditability; they must not share another product's database.

## 9. بوابات الإنتاج | Production readiness

لا تكفي عملية build ناجحة أو اختبارات وحدات وحدها. يلزم:
A successful build or unit tests alone are insufficient. Required evidence includes:

1. نجاح CI والأمن على commit الإصدار نفسه. / CI and security checks pass on the exact release commit.
2. MFA وعزل المؤسسات واختبارات IDOR. / MFA, organization isolation and IDOR tests.
3. اعتماد أنواع العينات والنماذج ومسارات النقل. / Approval of specimen types, forms and transport routes.
4. نسخ مشفرة واستعادة معزولة ناجحة. / Encrypted backups and successful isolated restore.
5. اختبار موقع الاستعادة والتحويل ومنع split-brain. / Recovery-site failover and split-brain prevention tests.
6. اختبار ميداني للملصقات والماسحات والطابعات. / Field validation of labels, scanners and printers.
7. تجربة مضبوطة وموافقة خطية قبل استخدام بيانات حقيقية. / Controlled pilot and written authorization before real data use.

حتى اكتمال هذه الأدلة، يظل الفرع في مرحلة التطوير وما قبل الإنتاج.
Until this evidence is complete, the branch remains in development/pre-production.
