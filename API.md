# مرجع API | BLS-Track API Reference

## 1. الحالة والنطاق | Status and scope

**العربية:** هذا المرجع يصف واجهات API الخاصة بتتبع العينات الفردية. المصدر النهائي للعقود والحقول والتحقق هو OpenAPI المنشور من نفس إصدار الخادم قيد التشغيل. لا تستخدم واجهات المعاملات القديمة لتسجيل عينات BLS أو إنشاء سجل حيازة.

**English:** This reference describes the individual-specimen tracking API. The authoritative source for request/response schemas and validation is the OpenAPI document served by the exact running backend version. Do not use legacy transaction endpoints to register BLS specimens or create custody records.

- Base path: `/api`
- OpenAPI: `/api/openapi.json`
- Swagger UI: `/api/docs`
- ReDoc: `/api/redoc`

لا يعني وجود المسار أن المستخدم مخول باستدعائه؛ كل عملية محمية تتحقق من الدور ونطاق المؤسسة في الخادم.
The existence of an endpoint does not grant access; every protected operation enforces role and organization scope on the server.

## 2. المصادقة والجلسات | Authentication and sessions

- `POST /api/auth/login`: مصادقة حساب فردي مهيأ مسبقاً. لا يوجد حساب افتراضي مشترك. / Authenticate an individually provisioned account; no shared default account exists.
- `GET /api/auth/me`: ملف المستخدم الحالي والصلاحيات الفعلية. / Current user profile and effective permissions.
- `POST /api/auth/refresh`: تجديد الجلسة باستخدام refresh cookie محمية وCSRF حيث يلزم. / Refresh the session using the protected refresh cookie and CSRF controls where required.
- `POST /api/auth/logout`: إبطال الجلسة ومسح cookies. / Revoke the session and clear cookies.
- `POST /api/auth/change-password`: تغيير كلمة مرور الحساب الحالي. / Change the current account password.

عملاء المتصفح يستلمون cookies من نوع Secure/HttpOnly ولا يجب أن يقرأ JavaScript قيم JWT أو يخزنها. العملاء غير المتصفحية يستخدمون آلية الرمز الموثقة في OpenAPI ويخزنون الرمز في مخزن اعتماديات آمن.
Browser clients receive Secure/HttpOnly cookies; JavaScript must never read or store JWT values. Non-browser clients use the token mechanism documented by the live OpenAPI schema and protect tokens in a secure credential store.

ينشأ أول مدير مرة واحدة عبر إجراء bootstrap المحمي في الخادم. لا تضع بيانات الاعتماد الفعلية في الوثائق أو Git أو السجلات.
The first administrator is provisioned once through the backend's protected bootstrap procedure. Never put real credentials in documentation, Git or logs.

## 3. واجهات BLS للعينات | BLS specimen endpoints

جميع المسارات التالية ضمن `/api/bls`. التفاصيل الدقيقة للحقول والقيود في OpenAPI:
All paths below are mounted under `/api/bls`. Exact fields and constraints are defined by OpenAPI:

| Method | Path | العربية | English |
|---|---|---|---|
| GET | `/specimen-types` | قائمة أنواع العينات | List specimen types |
| POST | `/specimen-types` | إنشاء نوع عينة | Create a specimen type |
| PATCH | `/specimen-types/{type_id}/status` | تغيير حالة نوع عينة | Change specimen-type status |
| POST | `/specimens` | تسجيل عينة فردية | Register an individual specimen |
| GET | `/specimens` | البحث وعرض العينات ضمن النطاق المصرح | Search/list specimens within authorized scope |
| GET | `/specimens/by-barcode/{barcode_value}` | البحث بالباركود | Resolve by barcode |
| GET | `/specimens/{specimen_id}` | تفاصيل العينة وسجل الحيازة | Specimen details and custody history |
| GET | `/specimens/{specimen_id}/label.pdf` | إنشاء ملصق PDF | Generate specimen label PDF |
| GET | `/routes` | عرض مسارات النقل | List transport routes |
| POST | `/routes` | إنشاء مسار مصرح | Create an authorized route |
| POST | `/routes/{route_id}/deactivate` | تعطيل مسار | Deactivate a route |
| POST | `/shipments` | إنشاء شحنة وفق مسار مسموح | Create a shipment on an allowed route |
| GET | `/shipments` | عرض الشحنات ضمن النطاق | List shipments within scope |
| POST | `/shipments/{shipment_id}/receive` | تسجيل استلام الشحنة | Record shipment receipt |
| POST | `/specimens/{specimen_id}/decision` | قرار مختبري مخول | Record an authorized laboratory decision |
| POST | `/specimens/{specimen_id}/recover` | تسجيل استرداد عينة مفقودة | Record recovery of a missing specimen |
| GET | `/reports/summary` | ملخص إحصائي للعينات والشحنات | Specimen and shipment summary |
| GET | `/form-templates` | عرض إصدارات النماذج | List versioned form templates |
| POST | `/form-templates` | إنشاء مسودة نموذج | Create a form draft |
| POST | `/form-templates/{template_id}/publish` | نشر إصدار بعد الموافقة | Publish an approved version |
| POST | `/form-templates/{template_id}/retire` | إيقاف إصدار | Retire a version |
| GET | `/form-submissions` | عرض الإرسالات المصرح بها | List authorized submissions |
| POST | `/form-submissions` | إرسال نموذج مرتبط بإصداره | Submit a form against its version |

## 4. قواعد المجال | Domain rules

- العينة الفردية هي وحدة التتبع؛ لا تحول أعداداً إجمالية قديمة إلى عينات مصطنعة. / Individual specimens are the tracking unit; never convert legacy aggregate counts into fabricated specimens.
- سجل الحيازة append-only؛ التصحيح حدث جديد مسبب. / Custody is append-only; corrections are new reasoned events.
- الخادم هو المرجع النهائي لإرسال الشحنة واستلامها. / The server is authoritative for shipment dispatch and receipt.
- لا تحتوي رموز QR/Barcode على اسم أو رقم وطني أو هاتف أو تشخيص. / QR/barcodes must not contain names, national IDs, phone numbers or diagnoses.
- اعتماد النموذج السريري من مسؤول الجهة شرط مستقل عن نشره تقنياً. / Clinical form approval by the responsible authority is separate from technical publication.

## 5. العمل دون اتصال | Offline boundary

يدعم المسار الحالي قائمة مشفرة لتسجيل العينات محلياً ومزامنتها لاحقاً. إرسال الشحنات وتأكيد التسليم والاستلام وإرسال النماذج تتطلب اتصالاً مباشراً بالخادم. لا تستخدم مسارات `/api/sync` القديمة بديلاً عن قائمة BLS الحالية.
The current workflow supports an encrypted local queue for specimen registration and later synchronization. Shipment dispatch, delivery/receipt confirmation and form submission require a live server connection. Do not use legacy `/api/sync` endpoints as a substitute for the current BLS queue.

## 6. التنبيهات الفورية | Real-time notifications

WebSocket: `/api/ws/notifications`.

**العربية:** يستخدم اتصال المتصفح جلسة المصادقة عبر cookie محمية مع فحص Origin. لا تمرر access token أو refresh token في query string أو عنوان URL أو رسالة WebSocket. قد يرسل الخادم رسالة اتصال ويستقبل ping ويرد pong وفق عقد الإصدار الحالي.

**English:** Browser WebSocket authentication uses the protected session cookie with Origin validation. Never pass access or refresh tokens in a query string, URL or WebSocket message. The server may send a connection event and respond to ping with pong according to the current release contract.

تغييرات الأحداث التي تبثها القناة يجب أن تطابق التنفيذ الفعلي في الخادم؛ راجع OpenAPI/اختبارات WebSocket قبل الاعتماد على أسماء أحداث أو حقول غير موثقة.
Broadcast event names and payload fields must match the live backend implementation; inspect OpenAPI and WebSocket tests before relying on undocumented fields.

## 7. واجهات التوافق القديمة | Legacy compatibility endpoints

قد تبقى مسارات `/api/transactions` وواجهات المستخدمين والمؤسسات والتقارير القديمة للتوافق مع بيانات الإيصالات السابقة. لا تستخدم عناصر المعاملات الإجمالية كبديل عن عينة فردية أو حدث حيازة. راجع OpenAPI للنسخة الحية قبل استدعاء أي مسار قديم.
Legacy `/api/transactions` and older user, organization and reporting routes may remain for compatibility with historical receipt data. Do not treat aggregate transaction items as individual specimens or custody events. Consult the live OpenAPI schema before calling any legacy endpoint.

## 8. التقارير والصحة | Reports and health

تعرض واجهات `/api/bls/reports/summary` إحصاءات العينات والشحنات ضمن الفترة والنطاق المصرح. لا تعرض معرفات المرضى في تقارير الملخص.
`/api/bls/reports/summary` provides specimen and shipment metrics within the requested period and authorized scope. Summary reports must not expose patient identifiers.

توجد نقاط فحص صحة الخدمة وفق إصدار الخادم؛ تحقق من `/health` و`/health/live` و`/health/ready` و`/health/version` و`/health/dependencies` في بيئة التشغيل قبل الاعتماد عليها.
Health endpoints are version-dependent; verify `/health`, `/health/live`, `/health/ready`, `/health/version` and `/health/dependencies` against the deployed service before relying on them.

## 9. ملاحظة أمنية | Security note

هذا المرجع ليس تصريحاً باستخدام الإنتاج. MFA للحسابات الحساسة والنسخ المشفرة والاستعادة المعزولة واعتماد النماذج والاختبار الميداني ما زالت بوابات إصدار إلزامية.
This reference is not production authorization. Privileged-account MFA, encrypted backups, isolated restore, form approval and field validation remain mandatory release gates.
