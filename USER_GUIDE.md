# دليل المستخدم | User Guide

## 1. الغرض والنطاق | Purpose and scope

**العربية:** يشرح هذا الدليل واجهة BLS-Track لتسجيل وتتبع العينات المختبرية الفردية والشحنات والنماذج المرتبطة بها بين المراكز الصحية والقطاعات والمختبرات المستلمة. لا ينفذ النظام التحاليل ولا يعتمد النتائج ولا يقدم تشخيصاً.

**English:** This guide covers the BLS-Track interface for registering and tracking individual laboratory specimens, shipments and associated forms between health centres, sectors and receiving laboratories. The system does not perform laboratory tests, approve results or provide diagnoses.

> **تنبيه | Important:** المستودع في مرحلة التطوير والتأهيل، وليس معتمداً للاستخدام الإنتاجي. لا تدخل بيانات مرضى أو عينات حقيقية قبل الموافقة الرسمية وإغلاق بوابات الأمن والاستعادة والاختبار الميداني.
>
> The repository is in development and rehabilitation. It is not approved for production use. Do not enter real patient or specimen data until formal authorization and all security, recovery and field-validation gates are complete.

## 2. تسجيل الدخول واللغة | Sign-in and language

- افتح عنوان النظام المعتمد من مسؤول الجهة، ثم أدخل بيانات حسابك الفردي.
- Open the system URL supplied by your administrator and sign in with your individual account.
- من القائمة الجانبية اختر **English** أو **العربية**. تتغير اتجاهات الواجهة إلى LTR أو RTL.
- Use the language control in the sidebar to switch between English and Arabic. The interface direction changes to LTR or RTL.

لا تستخدم حساباً مشتركاً، ولا تشارك كلمة المرور أو رمز الجلسة. MFA للحسابات الحساسة غير مكتمل في هذه النسخة، لذلك لا تستخدمها للإنتاج.
Do not use shared accounts or disclose passwords/session tokens. MFA for sensitive accounts is not complete in this version; do not use it in production.

## 3. لوحة القيادة | Dashboard

تعرض لوحة القيادة مؤشرات مجمعة للعينات والشحنات وحالاتها وبرامجها، مع تنبيهات العينات المحجورة أو المفقودة والشحنات الاستثنائية. تخضع البيانات لنطاق صلاحيات الحساب.
The dashboard displays aggregated specimen and shipment indicators, statuses, programmes, and alerts for quarantined or missing specimens and exceptional shipments. Data is restricted by the account's permissions.

الأرقام ملخصات تشغيلية وليست بديلاً عن سجل العينة الفردي أو سجل الحيازة. راجع تفاصيل العينة قبل اتخاذ إجراء.
Dashboard totals are operational summaries, not substitutes for an individual specimen record or custody history. Open the specimen record before taking action.

## 4. تسجيل عينة | Register a specimen

1. افتح **العينات والشحنات** ثم تبويب تسجيل عينة.
2. اختر نوع العينة والمؤسسة الجامعة والبرنامج والأولوية.
3. أدخل المعرف المرجعي المحلي المعتمد ورقم طلب الفحص ووقت الجمع ورمز جامع العينة.
4. لا تدخل اسم المريض أو رقمه الوطني أو هاتفه أو تشخيصه في حقول المعرف أو في QR/Barcode.
5. راجع البيانات ثم أرسل التسجيل.
6. احفظ أو اطبع الملصق بعد تأكيد الخادم إنشاء العينة.

1. Open **Specimens & shipments**, then the specimen-registration tab.
2. Select the specimen type, collecting organization, programme and priority.
3. Enter the approved local reference, test-order reference, collection time and collector code.
4. Never enter a patient's name, national ID, phone number or diagnosis in the reference field or QR/barcode payload.
5. Review the data and submit the registration.
6. Save or print the label only after the server confirms specimen creation.

## 5. الانقطاع والمزامنة | Connectivity loss and synchronization

قد يحتفظ التطبيق بتسجيل عينة محلياً ضمن قائمة مشفرة عندما ينقطع الاتصال. تظهر العملية على أنها محلية/بانتظار المزامنة ولا تعتبر عينة مؤكدة مركزياً حتى يقبلها الخادم.
The application may retain a specimen-registration request in an encrypted local queue when connectivity is lost. Such a request remains local/pending synchronization and is not a centrally confirmed specimen until accepted by the server.

إرسال الشحنات وتأكيد التسليم والاستلام وإرسال النماذج تتطلب اتصالاً بالخادم في الإصدار الحالي. لا تحاول تجاوز هذا القيد أو اعتبار إجراء محلي تأكيداً للحيازة.
Shipment dispatch, delivery/receipt confirmation and form submission require server connectivity in the current release. Do not bypass this restriction or treat a local action as a custody confirmation.

زامن قبل تبديل الجهاز أو مسح بيانات المتصفح. قد يؤدي فقد الجهاز أو ملف المتصفح إلى فقد التسجيلات غير المتزامنة.
Synchronize before replacing a device or clearing browser data. Device loss or browser-profile deletion may destroy unsynchronized registrations.

## 6. الشحنات والاستلام | Shipments and receipt

تُنشأ الشحنة من عينات مسجلة، ويُتحقق من وجهتها ومسارها المسموح. عند الاستلام امسح الرموز الفردية وراجع العينات الناقصة أو الزائدة أو المتضررة، وسجل الحالة الفعلية وفق الصلاحيات.
A shipment groups registered specimens and must follow an authorized route. At receipt, scan individual labels, reconcile missing, extra or damaged specimens, and record the observed state within your permissions.

لا تؤكد الاستلام قبل المطابقة الفعلية. لا تحذف حدثاً تاريخياً لتصحيح خطأ؛ يجب أن يسجل التصحيح كحدث جديد مسبب.
Do not confirm receipt before physical reconciliation. Never delete a historical event to correct an error; corrections must be recorded as new, reasoned events.

## 7. مكتبة النماذج | Form library

تُنشأ النماذج الجديدة كمسودات. لا تصبح صالحة للاستخدام التشغيلي أو السريري لمجرد ظهورها في المكتبة؛ يجب أن تعتمدها الجهة المختبرية/الصحية المخولة. تحفظ الإصدارات المنشورة ولا تعدل في مكانها.
New forms are created as drafts. Their appearance in the library does not make them operationally or clinically approved; the responsible laboratory/health authority must approve them. Published versions are immutable and must not be edited in place.

## 8. التقارير وسجل التدقيق | Reports and audit log

تقدم التقارير أعداداً مجمعة حسب الفترة والمؤسسة والبرنامج ونوع العينة. لا تعرض معرفات المرضى. استخدم سجل التدقيق للتحقق من الأحداث والإجراءات التي يسمح لك نطاق صلاحياتك بعرضها.
Reports provide aggregated counts by period, organization, programme and specimen type and do not expose patient identifiers. Use the audit log to review events and actions visible within your permission scope.

## 9. مشكلات شائعة | Common issues

| الحالة | الإجراء |
|---|---|
| تعذر تسجيل الدخول / Sign-in fails | تحقق من بياناتك واتصل بمسؤول النظام؛ لا تطلب كلمة مرور مستخدم آخر. / Verify your credentials and contact the administrator; never use another user's password. |
| تسجيل محلي بانتظار المزامنة / Local registration pending | أعد الاتصال بالشبكة المعتمدة ثم نفذ المزامنة، وتحقق من إقرار الخادم. / Reconnect to the approved network, synchronize and verify server acknowledgement. |
| تعذر إرسال شحنة أو تأكيد استلام / Shipment or receipt cannot be submitted | تحقق من الاتصال والمسار والصلاحيات، ولا تسجل تأكيداً خارج النظام. / Check connectivity, route and permissions; do not record an off-system confirmation as if it were in BLS-Track. |
| عينة مفقودة أو متضررة / Missing or damaged specimen | اتبع إجراء الاستثناء المعتمد وسجل الوقائع بدقة. / Follow the approved exception procedure and record the facts accurately. |

**قاعدة أساسية | Core rule:** حالة الخادم وسجل الحيازة هما المرجع؛ لا تعتبر اللون أو رسالة محلية أو لقطة شاشة دليلاً على استلام مركزي مؤكد.
The server state and custody history are authoritative. A colour, local message or screenshot is not proof of centrally confirmed receipt.
