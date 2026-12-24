# سياسة الأمن | Security Policy — BLS-Track

## 1. الإبلاغ عن الثغرات | Reporting vulnerabilities

أبلغ مسؤول النظام أو مالك المشروع مباشرةً عن أي ثغرة مشتبه بها، مع تجنب إرسال بيانات المرضى أو الأسرار في البلاغ. لا تنشر تفاصيل الاستغلال علناً قبل التنسيق على المعالجة.
Report suspected vulnerabilities directly to the system administrator or project owner. Do not include patient data or secrets in the report. Do not publicly disclose exploit details before coordinating remediation.

## 2. المصادقة والجلسات | Authentication and sessions

- تستخدم الواجهة API موثقاً عبر جلسات/رموز وفق تنفيذ الخادم الحالي؛ راجع الاختبارات والكود قبل تغيير الافتراضات.
- The client authenticates through the backend API using the session/token mechanism implemented in the current server; verify code and tests before changing assumptions.
- MFA للحسابات الحساسة غير مكتمل في هذا الفرع ويظل مانعاً للإنتاج.
- MFA for privileged accounts is not complete in this branch and remains a production blocker.
- الحسابات فردية؛ الحسابات المشتركة ممنوعة.
- Accounts must be individual; shared accounts are prohibited.
- يجب ضبط انتهاء الجلسة وتدوير الرموز وإبطالها واختبار حدود المعدل.
- Session expiry, token rotation/revocation and rate limits must be configured and tested.

## 3. الصلاحيات وعزل المؤسسات | Authorization and organization isolation

كل عملية محمية يجب أن تتحقق في الخادم من هوية المستخدم ودوره ونطاق المؤسسة. إخفاء زر في الواجهة ليس وسيلة حماية. يجب أن تشمل الاختبارات محاولات الوصول إلى معرفات مؤسسات أو عينات خارج النطاق.
Every protected operation must enforce identity, role and organization scope on the server. Hiding a frontend button is not a security control. Tests must include attempts to access organization or specimen IDs outside the user's scope.

## 4. حماية البيانات | Data protection

- لا تستخدم بيانات صحية حقيقية في التطوير أو CI أو العروض.
- Do not use real health data in development, CI or demonstrations.
- لا تضع الاسم أو الرقم الوطني أو الهاتف أو التشخيص في QR/Barcode أو السجلات.
- Never put names, national IDs, phone numbers or diagnoses in QR/barcode payloads or logs.
- تشفير مرفقات الملفات أو بصمات SHA-256 لا يعني تشفير محتواها.
- File integrity hashes such as SHA-256 do not encrypt file contents.
- تطبيق PySide6/SQLite القديم لا يملك تشفيراً كاملاً للبيانات والمرفقات؛ يمنع استخدامه مع بيانات حقيقية.
- The legacy PySide6/SQLite client lacks full database and attachment encryption; it must not be used with real data.
- PostgreSQL يجب أن يبقى ضمن شبكة خاصة مع TLS وفق بيئة النشر المعتمدة.
- PostgreSQL must remain on a private network with TLS as required by the approved deployment environment.

## 5. سلامة سجل الحيازة | Custody-log integrity

سجل الحيازة append-only. يجب أن تمنع صلاحيات قاعدة البيانات والمشغلات UPDATE وDELETE وTRUNCATE على أحداث الحيازة. لا يعد hash chain وحده توقيعاً رقمياً أو ضماناً ضد مسؤول قاعدة بيانات مخول.
Custody history is append-only. Database privileges and triggers must prevent UPDATE, DELETE and TRUNCATE on custody events. A hash chain alone is not a digital signature or protection against a privileged database administrator.

## 6. الأسرار والاعتماديات | Secrets and dependencies

- لا تحفظ كلمات مرور أو رموزاً أو مفاتيح خاصة أو ملفات `.env` في Git.
- Never commit passwords, tokens, private keys or `.env` files.
- استخدم هويات قاعدة بيانات منفصلة للترحيل والتشغيل بأقل صلاحية.
- Use separate least-privilege database identities for migration and runtime.
- راجع نتائج `npm audit` و`pip-audit` وBandit، ووثق أي استثناء محدد بمدة ومالك ومبرر.
- Review `npm audit`, `pip-audit` and Bandit findings. Document every narrow exception with an owner, rationale and expiry/review date.

## 7. النسخ الاحتياطي والاستعادة | Backup and recovery

خدمة النسخ الاحتياطي الآلية وموقع الاستعادة لا يعدان جاهزين حتى يتم نشرهما واختبار الاستعادة المنعزلة. لا تفعّل `AUTO_BACKUP_ENABLED` اعتماداً على متغير إعداد فقط.
Automated backups and the recovery site are not considered ready until deployed and verified through an isolated restore. Do not enable `AUTO_BACKUP_ENABLED` based on a configuration flag alone.

## 8. قائمة منع الإنتاج | Production blockers

- [ ] MFA للحسابات الحساسة / Privileged-account MFA.
- [ ] اختبارات عزل المؤسسات وIDOR / Organization-isolation and IDOR tests.
- [ ] تشفير النسخ الاحتياطية وفحص الاستعادة / Encrypted backups and restore verification.
- [ ] موقع DR واختبار failover / DR site and failover exercise.
- [ ] اختبار سجل الحيازة append-only / Append-only custody enforcement tests.
- [ ] اعتماد النماذج وأنواع العينات / Form and specimen-catalog approval.
- [ ] مراجعة أمنية واختبار ميداني / Security review and field validation.

لا تعلن الجاهزية الإنتاجية أو تدمج إلى الفرع الرئيسي قبل تقديم دليل موثق وموافقة الجهة الصحية المختصة.
Do not declare production readiness or merge to the default branch without documented evidence and approval from the responsible health authority.
