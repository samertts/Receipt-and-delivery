# فهرس الوثائق | BLS-Track Documentation Index

## الوثائق المرجعية الحالية | Current authoritative documents

| الملف | الغرض |
|---|---|
| [README.md](README.md) | تعريف المشروع ونطاقه وحالته / Product overview, scope and status |
| [CONSTITUTION.md](CONSTITUTION.md) | ميثاق الحوكمة وحدود المنتج / Project governance and product boundary |
| [ARCHITECTURE.md](ARCHITECTURE.md) | العمارة والكيانات وحدود الاتصال / Architecture, entities and connectivity boundary |
| [API.md](API.md) | واجهات API وحدود التوافق / API endpoints and compatibility boundaries |
| [SECURITY.md](SECURITY.md) | سياسة الأمن وموانع الإنتاج / Security policy and production blockers |
| [DEPLOYMENT.md](DEPLOYMENT.md) | بوابات النشر واعتماد الإصدار / Deployment and release gates |
| [docs/BLS_TRACK_OPERATIONS.md](docs/BLS_TRACK_OPERATIONS.md) | التشغيل والتعافي والمزامنة وسلامة الحيازة / Operations, recovery, synchronization and custody integrity |
| [docs/BLS_TRACK_REHABILITATION_PLAN.md](docs/BLS_TRACK_REHABILITATION_PLAN.md) | مراحل التأهيل والقرارات / Rehabilitation plan and decisions |
| [PHASE_EXECUTION_PLAN.md](PHASE_EXECUTION_PLAN.md) | خارطة المراحل وحالتها / Phase roadmap and status |
| [USER_GUIDE.md](USER_GUIDE.md) | دليل المستخدم / User guide |
| [ADMIN_GUIDE.md](ADMIN_GUIDE.md) | مسؤول النظام / Administrator guide |
| [CONTRIBUTING.md](CONTRIBUTING.md) | قواعد المساهمة والاختبار / Contribution and test rules |
| [DEVICE_INTEGRATION.md](DEVICE_INTEGRATION.md) | تكامل الأجهزة / Device integration |
| [docs/WINDOWS_BUILD.md](docs/WINDOWS_BUILD.md) | بناء عميل سطح المكتب التاريخي / Legacy desktop build |
| [docs/BLS_TRACK_FORM_CATALOG.md](docs/BLS_TRACK_FORM_CATALOG.md) | مسودات النماذج / Draft form catalogue |
| [docs/BLS_TRACK_UI_MODERNIZATION.md](docs/BLS_TRACK_UI_MODERNIZATION.md) | معايير الواجهة / UI standard |
| [CHANGELOG.md](CHANGELOG.md) | سجل التغييرات / Changelog |

## ملفات تاريخية غير مرجعية | Historical non-authoritative files

- [RELEASE.md](RELEASE.md) و[RELEASE_NOTES_v1.2.0.md](RELEASE_NOTES_v1.2.0.md): سجلات إصدارات عميل سطح المكتب القديم فقط. / Historical release records for the legacy desktop client only.
- [DEPLOYMENT_GUIDE.md](DEPLOYMENT_GUIDE.md): دليل متقاعد؛ لا تستخدم أوامره أو اعتماده الافتراضي. / Retired guide; do not use its commands or default credential.
- [BACKUP_AND_RECOVERY_GUIDE.md](BACKUP_AND_RECOVERY_GUIDE.md): دليل متقاعد لنسخ SQLite القديمة. / Retired guide for legacy SQLite backups.
- تقارير التقييم القديمة لا تثبت جاهزية BLS-Track الحالية ما لم ترتبط بالـcommit الحالي وتغطي نطاقه. / Historical assessment reports do not prove current BLS-Track readiness unless tied to the current commit and scope.

## تقارير التقييم القديمة | Historical assessment reports

توجد في جذر المستودع تقارير كثيرة بأسماء مثل `*_certification_report.md` و`*_readiness_report.md` و`*_deployment_report.md` و`*_validation_report.md`، إضافة إلى تقارير مثل `SOVEREIGN_PLATFORM_CERTIFICATION_REPORT.md` و`ULTIMATE_CERTIFICATION_V4_REPORT.md`. هذه الملفات لقطات تاريخية من مراحل سابقة ونطاقات مختلفة؛ لا تثبت أن BLS-Track الحالي معتمد أو جاهز للإنتاج. لا تستخدمها للموافقة أو النشر إلا بعد إعادة التحقق منها على commit الإصدار الحالي وبنطاق BLS المحدد.

The repository root contains many files named `*_certification_report.md`, `*_readiness_report.md`, `*_deployment_report.md` and `*_validation_report.md`, plus reports such as `SOVEREIGN_PLATFORM_CERTIFICATION_REPORT.md` and `ULTIMATE_CERTIFICATION_V4_REPORT.md`. These are historical snapshots from earlier phases and different scopes; they do not prove that current BLS-Track is certified or production-ready. Do not use them for approval or deployment unless revalidated against the exact release commit and BLS scope.

## قاعدة اللغة | Language rule

كل وثيقة تشغيلية أو فنية مرجعية يجب أن تقدم المحتوى نفسه بالعربية والإنجليزية. الوثائق التاريخية تحفظ كسجل أرشيفي ولا تعد تعليمات تشغيل حالية.
Every authoritative operational or technical document must provide equivalent Arabic and English content. Historical documents are retained as archive records, not current operating instructions.
