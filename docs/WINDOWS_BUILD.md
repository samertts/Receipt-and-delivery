# بناء تطبيق Windows القديم | Legacy Windows Desktop Build

## 1. تنبيه الاستخدام | Usage warning

**العربية:** هذا الملف يخص تطبيق PySide6/SQLite التاريخي، وليس واجهة BLS-Track PWA. لا توزع أو تستخدم حزم EXE القديمة مع بيانات مرضى أو عينات حقيقية. بعض الإصدارات التاريخية تحتوي اعتماداً إدارياً مشتركاً ثابتاً، كما أن تشفير قاعدة SQLite والمرفقات بالكامل غير مكتمل.

**English:** This document applies to the historical PySide6/SQLite desktop application, not the BLS-Track PWA. Do not distribute or use legacy EXE packages with real patient or specimen data. Some historical releases contain a shared static administrative credential, and full SQLite database/attachment encryption is incomplete.

## 2. النطاق | Scope

يجب التعامل مع بناء EXE كعمل صيانة للعميل التاريخي فقط. نجاح البناء لا يجعله عميلاً معتمداً لمسار العينة الفردية ولا يجيز تشغيله في بيئة صحية إنتاجية.
Treat EXE builds as maintenance of the legacy client only. A successful build does not make it an approved individual-specimen client or authorize production health-data use.

## 3. متطلبات البناء | Build requirements

- Windows runner أو جهاز Windows؛ لا تعتمد على PyInstaller على Linux لإنتاج EXE Windows. / Use a Windows runner or Windows host; do not rely on Linux PyInstaller to produce a Windows EXE.
- Python 3.11+ وInno Setup عند الحاجة للمثبت. / Python 3.11+ and Inno Setup when an installer is required.
- استخدم بيانات اختبار اصطناعية فقط. / Use synthetic test data only.

قد يبني السكربت الموجود في `scripts/build_windows.ps1` ملفات `LabReceiptSystem.exe` و`LabReceiptSetup.exe` ويولد SHA-256. لا تعتبر الملفات الناتجة صالحة للتوزيع المؤسسي قبل مراجعة الاعتماد الأمني.
The existing `scripts/build_windows.ps1` may produce `LabReceiptSystem.exe` and `LabReceiptSetup.exe` and generate SHA-256 checksums. Do not consider the outputs approved for institutional distribution until security review is complete.

## 4. تحقق الصيانة | Maintenance verification

عند تعديل تطبيق سطح المكتب فقط:
When modifying the desktop application only:

1. شغّل اختبارات التطبيق التاريخي على بيئة معزولة. / Run legacy-client tests in an isolated environment.
2. تحقق من المسارات والموارد والطباعة على حساب Windows عادي. / Validate paths, resources and printing under a standard Windows account.
3. افحص الاعتماديات والملفات التنفيذية بحثاً عن أسرار واعتمادات ثابتة. / Scan dependencies and binaries for secrets and static credentials.
4. وثق البصمات ونتائج الاختبار. / Record checksums and test evidence.
5. لا تدخل بيانات حقيقية ولا توزع الحزمة قبل موافقة منفصلة. / Do not use real data or distribute the package without separate approval.

## 5. المسار المعتمد حالياً | Current approved client path

واجهة BLS-Track الحالية هي Vue 3 PWA. يمكن تثبيتها كتطبيق ويب على الأجهزة المتوافقة، لكنها ليست تطبيق Android/iOS أصلياً. راجع README والعمارة التقنية وحدود العمل دون اتصال.
The current BLS-Track client is the Vue 3 PWA. It may be installed as a web app on compatible devices, but it is not a native Android/iOS application. See the README, architecture and offline boundary.
