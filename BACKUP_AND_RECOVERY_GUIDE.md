# إشعار تقاعد دليل النسخ القديم | Retired Legacy Backup Guide

## العربية

هذا الدليل يصف نسخ SQLite الاحتياطية لتطبيق PySide6/SQLite القديم، ولا يصف خدمة النسخ الاحتياطي المركزية لـBLS-Track. تعليمات إنشاء النسخ أو استعادتها عبر صفحة Backup في تطبيق سطح المكتب غير معتمدة لبيانات العينات الحالية.

لا توجد خدمة نسخ احتياطي آلية منشورة مثبتة في Compose الحالي. لا تفعّل `AUTO_BACKUP_ENABLED` ولا تعتبر وجود ملف نسخة دليلاً على سلامة الاستعادة. يلزم نشر خدمة حقيقية وتشفير المفاتيح والنسخ وإجراء استعادة معزولة ناجحة.

راجع:
- [ضوابط التشغيل والتعافي](docs/BLS_TRACK_OPERATIONS.md)
- [ضوابط النشر](DEPLOYMENT.md)
- [دليل مسؤول النظام](ADMIN_GUIDE.md)

## English

This guide describes SQLite backups for the legacy PySide6/SQLite desktop application. It does not describe a central BLS-Track backup service. The desktop application's Backup page is not an approved backup mechanism for current specimen data.

No automated backup service is proven to be deployed in the current Compose stack. Do not enable `AUTO_BACKUP_ENABLED` or treat the presence of a backup file as proof of recoverability. A real service, encryption/key management and a successful isolated restore are required.

See the authoritative documents linked above.
