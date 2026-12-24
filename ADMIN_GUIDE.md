# دليل مسؤول النظام | System Administrator Guide

## 1. الحالة وحدود الاستخدام | Status and operating boundary

**العربية:** هذا الدليل يحدد ضوابط إدارة بيئة BLS-Track. المستودع في مرحلة التطوير والتأهيل، ولا توجد موافقة تشغيل إنتاجي مثبتة. يمنع استخدام بيانات المرضى أو العينات الحقيقية قبل موافقة دائرة الصحة/الجهة المختبرية وإغلاق جميع بوابات الإصدار.

**English:** This guide defines administration controls for BLS-Track. The repository remains in development and rehabilitation; production authorization has not been demonstrated. Real patient or specimen data must not be used until the Health Directorate/laboratory authority approves the pilot and all release gates are closed.

## 2. البنية المستهدفة | Target topology

- خادم تطبيق وقاعدة PostgreSQL مركزيان داخل بيئة حكومية/صحية عراقية معتمدة.
- Central application and PostgreSQL services hosted in an approved Iraqi public-sector/health environment.
- موقع استعادة منفصل جغرافياً وكهربائياً وشبكياً، مع نسخة احتياطية مشفرة.
- A geographically, electrically and network-separated recovery site with encrypted backups.
- اتصال المؤسسات عبر شبكة داخلية معتمدة؛ لا تعرض PostgreSQL مباشرة على الإنترنت.
- Facilities connect through an approved private network; never expose PostgreSQL directly to the Internet.

هذه بنية مستهدفة وليست إثباتاً على نشر التكرار أو النسخ الاحتياطي أو التحويل التلقائي. لا تفعّل التحويل التلقائي قبل fencing واختبار منع split-brain.
This is a target design, not evidence that replication, backups or automated failover are deployed. Do not enable automatic promotion before fencing and split-brain prevention are tested.

## 3. إعداد بيئة التطوير | Development environment setup

استخدم بيئة اختبار معزولة وبيانات اصطناعية فقط. أوامر التطوير لا تمثل تصريحاً بالنشر:
Use an isolated test environment and synthetic data only. Development commands are not production deployment authorization:

```bash
git clone https://github.com/samertts/Receipt-and-delivery.git
cd Receipt-and-delivery

# Backend dependencies / اعتماديات الخادم
python -m venv .venv
# Linux/macOS:
source .venv/bin/activate
# Windows PowerShell:
# .venv\\Scripts\\Activate.ps1
pip install -r backend/requirements.txt

# Frontend / الواجهة
cd frontend
npm ci --ignore-scripts
npm run dev
```

لا تشغل migrations على قاعدة أصلية أو إنتاجية. استخدم قاعدة PostgreSQL مؤقتة قابلة للإتلاف، ثم تحقق من الترقية من قاعدة فارغة ومن آخر إصدار مدعوم.
Never run migrations against an original or production database. Use a disposable PostgreSQL database and verify upgrades from both an empty database and the last supported schema.

## 4. الحسابات والصلاحيات | Accounts and permissions

- أنشئ حساباً فردياً لكل موظف، واربطه بالمؤسسة ونطاق العمل المعتمد.
- Create an individual account for every staff member and assign the approved organization scope.
- امنح أقل صلاحية لازمة، واختبر منع الوصول بين المؤسسات.
- Grant least privilege and test cross-organization access denial.
- لا تستخدم حساب مدير مشتركاً ولا تشارك رموز الجلسات.
- Never use a shared administrator account or disclose session tokens.
- MFA للحسابات الحساسة غير مكتمل في هذه النسخة؛ وهذا مانع إنتاجي.
- MFA for privileged accounts is not complete in this version and remains a production blocker.

لا تعتمد مصفوفة الأدوار القديمة في التطبيق المكتبي على أنها مصفوفة صلاحيات BLS الحالية؛ الصلاحيات الفعلية تُحسم في الخادم.
Do not treat the legacy desktop role matrix as the current BLS permission model; effective permissions must be enforced by the backend.

## 5. قاعدة البيانات وسلامة الحيازة | Database and custody integrity

سجل حيازة العينة append-only. يجب أن تمنع صلاحيات قاعدة البيانات والمشغلات تعديل الأحداث أو حذفها أو تفريغ جدولها. التصحيح يتم بحدث جديد يحدد السبب والمنفذ.
Specimen custody history is append-only. Database privileges and triggers must prevent event updates, deletes and truncation. Corrections are new events identifying the reason and actor.

استخدم هويات قاعدة بيانات منفصلة للترحيل والتشغيل، ولا تمنح تطبيق FastAPI صلاحيات مالك المخطط أو superuser.
Use separate database identities for migrations and runtime. Never grant the FastAPI runtime role schema-owner or superuser privileges.

## 6. النسخ الاحتياطي والاستعادة | Backup and recovery

لا يوجد دليل في هذه النسخة على نشر خدمة نسخ احتياطي آلية مكتملة أو نجاح استعادة حديثة. لا تعرض حالة النسخ على أنها سليمة ولا تفعّل `AUTO_BACKUP_ENABLED` حتى:
There is no evidence in this version that a complete automated backup service is deployed or that a recent restore succeeded. Do not report backups as healthy or enable `AUTO_BACKUP_ENABLED` until:

1. نشر خدمة نسخ احتياطي حقيقية مع تشفير النسخ ومفاتيح منفصلة.
2. Deploy a real backup service with encrypted backups and separately managed keys.
3. نسخ WAL/السجلات إلى موقع منفصل ومراقبة التأخر.
4. Copy WAL/archive data to a separate site and monitor lag.
5. إجراء استعادة معزولة ناجحة وقياس RPO/RTO.
6. Complete a successful isolated restore and measure RPO/RTO.
7. توثيق إجراء الاستعادة ومراجعته دورياً.
8. Document and periodically review the recovery runbook.

نجاح مهمة النسخ وحده لا يثبت إمكانية الاستعادة.
A successful backup job alone does not prove recoverability.

## 7. إيقاف توزيع تطبيق سطح المكتب القديم | Legacy desktop distribution hold

تطبيق PySide6/SQLite التاريخي لا يحقق تكافؤ دورة حياة عينة BLS، وتشفير قاعدة بياناته ومرفقاته بالكامل غير مكتمل. كما أن بعض حزم EXE القديمة تحتوي اعتماداً إدارياً مشتركاً ثابتاً. لا توزع أو تشغل هذه الحزم مع بيانات صحية حقيقية.
The legacy PySide6/SQLite application does not provide BLS specimen-lifecycle parity; full database and attachment encryption is incomplete. Some older EXE packages also contain a shared static administrative credential. Do not distribute or run those packages with real health data.

## 8. المراقبة والاستجابة | Monitoring and incident response

راقب توافر API، أخطاء المصادقة، محاولات الوصول المرفوضة، تأخر المزامنة، مساحة التخزين، سلامة قاعدة البيانات، عمر آخر نسخة احتياطية وتأخر WAL. لا تسجل كلمات المرور أو رموز الجلسات أو معرفات المرضى في السجلات.
Monitor API availability, authentication failures, denied access, synchronization lag, storage capacity, database integrity, backup age and WAL lag. Never log passwords, session tokens or patient identifiers.

عند الاشتباه بفقد عينة أو اختراق حساب أو تلف قاعدة البيانات: احفظ الأدلة، أوقف الكتابة عند الشك بسلامة البيانات، أبلغ مسؤول الحادث، ولا تحذف السجلات.
For suspected specimen loss, account compromise or database corruption: preserve evidence, stop writes if integrity is uncertain, notify the incident lead and do not delete records.

## 9. بوابات ما قبل الإنتاج | Production release gates

- [ ] MFA مفعل ومختبر للحسابات الحساسة. / MFA enforced and tested for privileged accounts.
- [ ] عزل المؤسسات والصلاحيات واختبارات IDOR ناجحة. / Organization isolation and IDOR tests pass.
- [ ] ترحيلات PostgreSQL واختبارات التزامن ومنع التكرار ناجحة. / PostgreSQL migrations, concurrency and idempotency tests pass.
- [ ] سجل الحيازة append-only مثبت بصلاحيات ومشغلات واختبارات. / Append-only custody is enforced and tested.
- [ ] النسخ المشفرة والاستعادة المنعزلة وموقع DR مجربة. / Encrypted backups, isolated restore and DR site are exercised.
- [ ] اعتماد أنواع العينات والنماذج ومسارات النقل من الجهة المختصة. / Specimen types, forms and transport routes approved by the responsible authority.
- [ ] اختبار الطابعات والماسحات والملصقات ميدانياً. / Printers, scanners and labels field-tested.
- [ ] تجربة محدودة ببيانات اختبار وموافقة خطية قبل أي بيانات حقيقية. / Controlled test-data pilot and written approval before any real data.
- [ ] مراجعة أمنية دون ثغرات حرجة أو عالية غير معالجة. / Security review has no unresolved critical or high findings.

**لا تنشر ولا تدمج إلى الفرع الرئيسي اعتماداً على نجاح البناء وحده.**
**Do not deploy or merge to the default branch based on a successful build alone.**
