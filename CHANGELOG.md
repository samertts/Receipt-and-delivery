# سجل التغييرات | Changelog — BLS-Track

يسجل هذا الملف التغييرات البرمجية والتوثيقية. الإشارات إلى إصدارات سطح المكتب القديمة أو تقارير الاعتماد التاريخية لا تمثل حالة BLS-Track الحالية.
This file records code and documentation changes. References to legacy desktop releases or historical certification reports do not describe the current BLS-Track status.

## [Unreleased] — 2026-12-24

### Added | إضافات

- تحديث لوحة القيادة المختبرية لتدعم العربية RTL والإنجليزية LTR، مع حالات تحميل وخطأ وإعادة محاولة. / Made the laboratory dashboard bilingual with RTL/LTR, loading, error and retry states.
- إضافة اختبارات تكامل للوحة القيادة تغطي اللغتين واتجاه العرض ورسائل الخطأ. / Added dashboard integration tests for both locales, direction and error handling.
- توحيد وثائق README والعمارة وأدلة المستخدم والإدارة والمساهمة والأمن والنشر وفهرس النماذج وخطة التأهيل ومعيار الواجهة باللغتين. / Reworked the README, architecture, user/admin/contribution/security/deployment guides, form catalogue, rehabilitation plan and UI standard bilingually.
- تحديث توثيق طلب الدمج رقم 25 ليعرض التغييرات وحدود الإصدار وموانع الدمج. / Updated PR #25 to describe changes, release boundaries and merge blockers.

### Changed | تغييرات

- استبدال تعليمات النشر القديمة التي توحي بجاهزية إنتاجية غير مثبتة بضوابط إصدار صريحة. / Replaced legacy deployment steps that implied unproven production readiness with explicit release gates.
- تثبيت حدود offline: التسجيل المحلي للعينة فقط؛ إرسال الشحنة والاستلام وإرسال النماذج يتطلب اتصالاً بالخادم. / Clarified the offline boundary: local specimen registration only; shipment dispatch/receipt and form submission require server connectivity.
- توضيح أن عميل PySide6/SQLite قديم وغير معتمد للبيانات الصحية الحقيقية. / Clarified that the PySide6/SQLite client is legacy and not approved for real health data.

### Verification status | حالة التحقق

- تم تشغيل GitHub Actions على commit `71d8175afd7e788ad16671b5e0b8b4b604e7405f`، وفشل اختبار واجهة واحد بسبب عدم ضبط اللغة في الاختبار. / GitHub Actions ran on commit `71d8175afd7e788ad16671b5e0b8b4b604e7405f`; one UI test failed because the test did not set its locale.
- تم إصلاح إعداد الاختبار في commit `f3b29b168ffc4372b424c94ede8934239758279e`؛ إعادة التحقق قيد الانتظار. / The test setup was fixed in commit `f3b29b168ffc4372b424c94ede8934239758279e`; rerun is pending.
- لا يعني ذلك اكتمال مراجعة RTL/LTR البصرية أو الجاهزية الإنتاجية. / This does not complete visual RTL/LTR review or establish production readiness.

---

## السجل التاريخي | Historical entries

The entries below preserve earlier project history, including legacy receipt/transaction and desktop-client work. They are historical records, not a statement that those features are part of the current BLS-Track production scope or that their prior certification claims remain valid.
المداخل أدناه تحفظ تاريخ المشروع السابق، بما فيه تطبيق الإيصالات والمعاملات وسطح المكتب. وهي سجلات تاريخية لا تعني أن تلك الوظائف جزء من نطاق إنتاج BLS-Track الحالي أو أن ادعاءات الاعتماد السابقة ما زالت سارية.

\n