# ضوابط النشر والتشغيل | Deployment and Operations Controls

## 1. الحالة | Status

**العربية:** هذا الملف يحل محل تعليمات النشر القديمة التي كانت تصف المستودع كأنه نظام إنتاج جاهز. BLS-Track في مرحلة التطوير والتأهيل. لا توجد موافقة مثبتة لتشغيل بيانات حقيقية. لا تنفذ أوامر نشر إنتاجي من هذا المستودع قبل إغلاق البوابات أدناه.

**English:** This document supersedes legacy deployment instructions that presented the repository as production-ready. BLS-Track remains in development and rehabilitation. No authorization for real-data operation has been demonstrated. Do not execute production deployment commands from this repository before the gates below are closed.

## 2. النطاق | Scope

النشر المستهدف هو واجهة Vue 3 PWA وخدمات FastAPI وقاعدة PostgreSQL داخل بيئة عراقية صحية/حكومية معتمدة. تطبيق PySide6/SQLite التاريخي ليس عميلاً إنتاجياً معتمداً لـBLS-Track.
The target deployment comprises the Vue 3 PWA, FastAPI services and PostgreSQL in an approved Iraqi public-sector/health environment. The legacy PySide6/SQLite application is not an approved production BLS-Track client.

## 3. ضوابط البيئة | Environment controls

- بيئة تطوير واختبار معزولة عن الإنتاج وببيانات اصطناعية فقط. / Isolated development/test environments using synthetic data only.
- أسرار عبر secret manager أو حقن بيئي محمي؛ لا تودعها في Git. / Secrets supplied through a secret manager or protected environment injection; never commit them.
- PostgreSQL على شبكة خاصة، ولا يتصل به العميل مباشرة. / PostgreSQL stays on a private network and is never accessed directly by clients.
- TLS لكل اتصال شبكي خارج حدود المضيف المحمية. / TLS for network hops outside protected host boundaries.
- فصل أدوار الترحيل والتشغيل، ومنع superuser/owner لتطبيق API. / Separate migration/runtime roles; API must not be superuser or schema owner.
- ضبط CORS ونسخ المفاتيح وتدويرها ومراقبة السجلات. / Restrict CORS, manage key rotation and monitor logs.

## 4. الاستضافة والتعافي | Hosting and recovery

الخادم المركزي وموقع الاستعادة المنفصل هدفان معماريان. لا تعلن أن replication أو النسخ الاحتياطي أو failover جاهز دون نشر فعلي واختبار استعادة معزول وتمرين تحويل ناجح.
The central server and separate recovery site are target architecture. Do not claim replication, backup or failover is ready without actual deployment, a successful isolated restore and a successful failover exercise.

قيم RPO/RTO في وثائق المشروع ما زالت أهدافاً أولية وتوجد بينها تعارضات تاريخية. يجب على مالك الخدمة اعتماد قيمة موحدة بعد قياس الربط والطاقة والموارد البشرية.
RPO/RTO values remain provisional and legacy documents contain conflicting targets. The service owner must approve one set after measuring connectivity, power and staffing capability.

## 5. شروط منع النشر | Deployment blockers

- MFA غير مكتمل للحسابات الحساسة. / Privileged-account MFA is incomplete.
- النسخ الاحتياطي الآلي والاستعادة غير مثبتين. / Automated backups and restore are not proven.
- الموقع الثانوي وreplication وfailover غير مثبتة. / Secondary site, replication and failover are not proven.
- يلزم إغلاق اختبارات عزل المؤسسات وIDOR والتزامن والمزامنة. / Organization isolation, IDOR, concurrency and synchronization tests must pass.
- يجب اعتماد النماذج وأنواع العينات ومسارات النقل. / Forms, specimen types and routes require approval.
- يلزم اختبار ميداني للطابعات والملصقات والماسحات. / Printers, labels and scanners require field validation.
- يجب منع حزم EXE القديمة ذات الاعتماد الإداري المشترك الثابت من التوزيع. / Legacy EXE packages with shared static administrative credentials must remain blocked from distribution.

## 6. مسار اعتماد الإصدار | Release approval path

1. تثبيت commit مرشح الإصدار ونسخة المصدر. / Freeze the release-candidate commit and source revision.
2. تشغيل CI الكامل وفحوص الاعتماديات والأمن على commit نفسه. / Run full CI, dependency and security checks on that exact commit.
3. اختبار migrations وترقية/تراجع قاعدة مؤقتة. / Test migrations and upgrade/rollback on a disposable database.
4. اختبار الصلاحيات وسجل الحيازة والمزامنة دون اتصال. / Test authorization, custody integrity and offline synchronization.
5. استعادة نسخة مشفرة إلى بيئة معزولة وقياس RPO/RTO. / Restore an encrypted backup into an isolated environment and measure RPO/RTO.
6. تنفيذ اختبار DR مع fencing ومنع split-brain. / Execute DR testing with fencing and split-brain prevention.
7. اعتماد النماذج والعمليات من الجهة المختبرية والصحية. / Obtain laboratory and health-authority approval for forms and workflows.
8. تنفيذ تجربة محدودة ببيانات اصطناعية أولاً ثم موافقة خطية منفصلة لأي بيانات حقيقية. / Run a synthetic-data pilot first; obtain separate written authorization before any real data.
9. اعتماد خطة رجوع ومراقبة ودعم قبل فتح الخدمة. / Approve rollback, monitoring and support plans before opening the service.

## 7. النسخ الاحتياطي | Backup policy

لا تفعّل `AUTO_BACKUP_ENABLED` لمجرد وجود المتغير. يجب أن توجد خدمة فعلية، وتشفير ومفاتيح منفصلة، ومراقبة اكتمال وأرشفة WAL، واحتفاظ معتمد، واختبار استعادة ناجح. نجاح مهمة النسخ لا يثبت الاستعادة.
Do not enable `AUTO_BACKUP_ENABLED` merely because the variable exists. A real service, encryption, separate keys, completion/WAL monitoring, approved retention and successful restore test are required. A successful backup job does not prove recoverability.

## 8. قاعدة نهائية | Final rule

**لا يوجد نشر إنتاجي أو اعتماد تشغيل حتى يقدم مالك الخدمة والجهة الصحية دليلاً موثقاً على كل بوابة ويصدرا موافقة خطية.**
**No production deployment or operational approval is permitted until the service owner and health authority have documented evidence for every gate and issue written approval.**
