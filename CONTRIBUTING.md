# المساهمة في BLS-Track | Contributing to BLS-Track

## 1. النطاق | Scope

BLS-Track نظام لتتبع العينات المختبرية الفردية والشحنات وسلسلة الحيازة والنماذج المرتبطة بها. لا توسع النطاق إلى LIMS أو نظام معلومات صحي عام دون قرار مشروع مستقل.
BLS-Track tracks individual laboratory specimens, shipments, chain of custody and associated forms. Do not expand it into a LIMS or general health information system without a separate project decision.

## 2. اللغة | Language requirement

كل تغيير ظاهر للمستخدم وكل وثيقة تشغيلية أو فنية يجب أن يتوفر بالعربية والإنجليزية مع تكافؤ المعنى. اختبر RTL للعربية وLTR للإنجليزية. لا تترك رسائل خطأ أو أزراراً أو حالات فارغة بلغة واحدة.
Every user-facing change and every operational or technical document must be available in Arabic and English with equivalent meaning. Test Arabic RTL and English LTR. Do not leave errors, buttons or empty states in only one language.

## 3. الفروع وحماية البيانات | Branches and data protection

- لا تطور مباشرة على `main`.
- Never develop directly on `main`.
- ابدأ من فرع BLS معتمد وحديث أو من فرع المهمة الذي يحدده مالك المشروع؛ لا تفترض أن `main` يحتوي أحدث أساس BLS.
- Branch from the latest approved BLS base or the task branch specified by the project owner; do not assume `main` contains the latest BLS baseline.
- لا تستخدم force-push أو تعيد كتابة التاريخ أو تحذف الفروع أو العلامات.
- Do not force-push, rewrite history or delete branches/tags.
- لا تستخدم بيانات مرضى أو عينات حقيقية في التطوير أو الاختبارات أو الصور أو CI.
- Never use real patient/specimen data in development, tests, screenshots or CI.
- لا تنفذ migrations أو reset أو bulk import على قاعدة أصلية. اختبر على PostgreSQL مؤقتة واحتفظ بخطة استعادة.
- Never run migrations, resets or bulk imports against original data. Test on disposable PostgreSQL and maintain a recovery plan.
- لا تدمج أو تنشر دون مراجعة وموافقة إصدار صريحة.
- Do not merge or deploy without review and explicit release approval.

## 4. إعداد الواجهة | Frontend setup

المتطلبات: Node.js وفق نسخة CI وnpm.
Requirements: Node.js matching CI and npm.

```bash
cd frontend
npm ci --ignore-scripts
npm run dev
npm run test:unit
npm run build
npm audit --audit-level=high
```

## 5. إعداد الخادم | Backend setup

استخدم Python وفق نسخة CI الخاصة بالمسار الذي تعمل عليه، وثبت اعتماديات المسار المحدد:
Use the Python version configured by CI for the area you are changing, and install the dependencies for that component:

```bash
python -m venv .venv
# Linux/macOS:
source .venv/bin/activate
# Windows PowerShell:
# .venv\\Scripts\\Activate.ps1
pip install -r backend/requirements.txt
```

اختبر قاعدة PostgreSQL وValkey/Redis ضمن بيئة CI أو بيئة محلية معزولة. لا تستبدل الخدمات المطلوبة بمخازن ذاكرة عند اختبار خصائص الاعتمادية.
Test with PostgreSQL and Valkey/Redis in CI or an isolated local environment. Do not replace required shared services with in-memory stores when validating reliability behavior.

## 6. الاختبارات | Tests

- واجهة المستخدم: `cd frontend && npm run test:unit && npm run build`.
- Frontend: `cd frontend && npm run test:unit && npm run build`.
- الخادم: شغّل مجموعة اختبارات backend كاملة مع قاعدة PostgreSQL مؤقتة.
- Backend: run the complete backend test suite against a disposable PostgreSQL database.
- تطبيق سطح المكتب التاريخي: اختبره فقط عند تعديل مكوناته؛ لا تعتبر نجاح اختباراته دليلاً على جاهزية BLS.
- Legacy desktop: test it only when modifying its components; its tests do not establish BLS readiness.
- أضف اختبار انحدار لكل إصلاح، واختبار أمان لكل تغيير أمني.
- Add regression tests for fixes and security tests for security changes.
- اذكر الأوامر والنتائج الفعلية، ولا تكتب أن الاختبارات نجحت إذا لم تُشغل.
- Report exact commands and observed results; never claim tests passed if they were not run.

## 7. قواعد المجال | Domain rules

- العينة الفردية هي وحدة التتبع؛ لا تولّد عينات من إجماليات تاريخية.
- The individual specimen is the tracking unit; never fabricate specimens from historical aggregates.
- سجل الحيازة append-only؛ التصحيح حدث جديد مع السبب.
- Custody is append-only; corrections are new events with reasons.
- مزامنة التسجيلات المحلية idempotent؛ لا تنشئ سجلات مكررة عند إعادة المحاولة.
- Local-registration synchronization must be idempotent; retries must not create duplicates.
- الخادم هو المرجع النهائي لتأكيد الإرسال والاستلام.
- The server is authoritative for dispatch and receipt confirmation.
- لا تضع بيانات تعريف المريض في QR/Barcode أو السجلات.
- Never put patient identifiers in QR/barcode payloads or logs.
- لا تعتمد نموذجاً أو نوع عينة سريرياً دون موافقة الجهة المختصة.
- Do not clinically approve a form or specimen type without authorization from the responsible authority.

## 8. طلبات الدمج | Pull requests

يجب أن يوضح طلب الدمج الهدف، الملفات المتأثرة، الأثر على العربية والإنجليزية، الاختبارات المنفذة، المخاطر، وخطة التراجع. تبقى الطلبات غير مكتملة حتى اكتمال CI ومراجعة RTL/LTR والأمن.
A pull request must state its goal, changed files, Arabic/English impact, tests run, risks and rollback plan. It remains incomplete until CI, RTL/LTR and security reviews are complete.
