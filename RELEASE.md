# إشعار إصدار تاريخي | Historical Release Notice — v1.0.0

## العربية

هذا الملف يصف الإصدار التاريخي v1.0.0 من تطبيق سطح المكتب القديم لإدارة الإيصالات، وليس نظام BLS-Track الحالي لتتبع العينات الفردية.

**تحذير أمني:** استخدم الإصدار التاريخي اعتماداً إدارياً مشتركاً ثابتاً في بعض الحزم. هذا الاعتماد متقاعد ولا يجوز استخدامه. لا تنزل أو توزع أو تشغل ملفات EXE القديمة مع بيانات مرضى أو عينات حقيقية. كما أن تشفير قاعدة SQLite ومرفقاتها بالكامل غير مكتمل.

لا تعتمد مؤشرات الاختبارات أو النسخ الاحتياطي أو التشغيل دون إنترنت الواردة في التقرير التاريخي بوصفها شهادة حالية. لم تثبت تلك المؤشرات جاهزية BLS-Track.

العميل الحالي لمسار BLS هو Vue 3 PWA. أما تطبيق PySide6/SQLite فيبقى عميلاً تاريخياً للصيانة فقط، خارج التشغيل الإنتاجي للعينات إلى حين تقييم مستقل وإغلاق جميع المخاطر.

## English

This document describes the historical v1.0.0 release of the legacy receipt-management desktop application, not the current BLS-Track individual-specimen tracking system.

**Security warning:** Some historical packages shipped with a shared static administrator credential. That credential is retired and must not be used. Do not download, distribute or run old EXE binaries with real patient or specimen data. Full SQLite database and attachment encryption is also incomplete.

Historical test, backup or offline-operation claims in this release document are not current certification evidence and do not establish BLS-Track readiness.

The current client for BLS workflows is the Vue 3 PWA. The PySide6/SQLite application remains a legacy maintenance client only and is outside production specimen operations pending separate assessment and risk closure.
