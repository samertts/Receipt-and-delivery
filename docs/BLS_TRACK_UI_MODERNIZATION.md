# معيار تحديث الواجهة | BLS-Track UI Modernization Standard

## 1. النطاق | Scope

**العربية:** ينظم هذا المعيار واجهة Vue 3 PWA لمسارات تسجيل العينات والشحنات والحيازة والاستلام والنماذج وإدارة المؤسسات والتقارير والأجهزة. لا يغير قواعد قبول العينات أو انتقال الحالات أو الصلاحيات أو محتوى النماذج السريرية.

**English:** This standard governs the Vue 3 PWA for specimen registration, shipments, custody, receipt, forms, organization administration, reporting and device workflows. It does not change specimen acceptance rules, state transitions, authorization policy or clinical form content.

## 2. مبادئ التصميم | Design principles

1. العربية RTL والإنجليزية LTR بتكافؤ كامل. استخدم خصائص CSS المنطقية. / Full Arabic RTL and English LTR parity; prefer logical CSS properties.
2. الوضوح التشغيلي قبل الزخرفة. اعرض حالة العينة والجهة الحائزة والمزامنة والاستثناء دون الاعتماد على اللون وحده. / Operational clarity before decoration; never rely on colour alone for specimen state, custody, sync or exceptions.
3. تصميم يبدأ بالهاتف ويدعم الأجهزة اللوحية والحواسيب والشاشات منخفضة الدقة. / Mobile-first responsive design for phones, tablets, workstations and low-resolution displays.
4. إمكانية الوصول: عناصر دلالية، تركيز لوحة مفاتيح ظاهر، تسميات برمجية، تباين مناسب، تقليل الحركة، وأهداف لمس رئيسية لا تقل عن 44px. / Accessibility: semantic elements, visible keyboard focus, programmatic labels, adequate contrast, reduced motion and primary touch targets of at least 44px.
5. حالات تحميل وفراغ وخطأ وانقطاع وانتظار مزامنة ومنع صلاحية وإعادة محاولة واضحة. / Explicit loading, empty, error, offline, pending-sync, permission-denied and retry states.
6. لا توحِ الحالة المرئية وحدها بقرار سريري أو تأكيد حيازة؛ تأكيد الخادم هو المرجع. / Visual state alone must never imply a clinical decision or custody confirmation; server acknowledgement is authoritative.

## 3. الرموز الدلالية | Semantic tokens

المصدر المعتمد: `frontend/src/styles/main.css`.
Canonical source: `frontend/src/styles/main.css`.

- `--bls-brand-950` إلى `--bls-brand-50`: الهوية اللونية / brand palette.
- `--bls-success`, `--bls-warning`, `--bls-danger`, `--bls-info`: الحالات / status colours.
- `--bls-surface`, `--bls-surface-subtle`, `--bls-border-strong`: الأسطح والحدود / surfaces and borders.
- `--bls-radius-*`, `--bls-shadow-card`, `--bls-shadow-floating`: الشكل والظل / shape and elevation.
- `--bls-focus-ring`: مؤشر التركيز / focus indicator.

استخدم الرموز الدلالية في المكونات الجديدة. لا تنفذ إعادة كتابة جماعية للصفحات المستقرة دون اختبار انحدار ومراجعة بصرية.
Use semantic tokens in new components. Do not mass-rewrite stable pages without regression tests and visual review.

## 4. متطلبات الصفحات | Page requirements

- **لوحة القيادة / Dashboard:** مؤشرات قابلة للإجراء، فصل أعداد العينات عن الشحنات والاستثناءات، إظهار الفترة وحداثة البيانات، وحالة البيانات الفارغة أو القديمة. / Actionable KPIs, separate specimen/shipment/exception counts, period and freshness, explicit empty/stale states.
- **العينات والشحنات / Specimens and shipments:** إظهار المعرف والجهة الحائزة والحالة؛ سجل زمني؛ عدم إخفاء حقول حرجة على الهاتف؛ تمييز التسجيل المحلي عن المؤكد مركزياً. / Show identifier, custody organization and state; preserve chronology; keep critical fields available on mobile; distinguish local queued records from server-confirmed records.
- **النماذج / Form templates:** فصل المسودة والمنشور والموقوف، إظهار الإصدار والموافقة، وعدم الإيحاء باعتماد سريري لمسودة. / Distinguish draft/published/retired, show version and approval, never imply clinical approval for drafts.
- **المؤسسات والمستخدمون والأمن / Organizations, users and security:** إظهار نطاق المستخدم وصلاحياته الفعلية؛ الإجراءات الحساسة تحتاج تأكيداً وتدقيقاً. لا تعرض MFA أو device trust كأنهما فعالان قبل فرضهما في الخادم. / Show effective scope and permissions; sensitive actions require confirmation and audit. Never show MFA/device trust as active before backend enforcement.
- **التقارير / Reports:** تسمية الفترة والمنطقة الزمنية والفلاتر وحداثة البيانات، وتوفير بديل جدولي للمخططات. / Label period, timezone, filters and freshness; provide tabular alternatives to charts.

## 5. بوابات الجودة | Quality gates

كل تغيير واجهة يجب أن يمر بـ:
Every UI change must pass:

- `npm ci --ignore-scripts`
- `npm run test:unit`
- `npm run build`
- `npm audit --audit-level=high`
- مراجعة RTL/LTR على 320 و375 و768 و1024 و1440 CSS px. / RTL/LTR review at 320, 375, 768, 1024 and 1440 CSS px.
- اختبار لوحة المفاتيح والتركيز والتباين وتقليل الحركة. / Keyboard, focus, contrast and reduced-motion checks.
- مراجعة الانحدار للمزامنة والحالة والصلاحيات والأخطاء. / Regression review for sync, state, permissions and error handling.

الأهداف Lighthouse: Accessibility >=95 وPerformance >=90 على جهاز وشبكة مرجعيين موثقين. هذه أهداف وليست قياسات حالية.
Lighthouse targets: Accessibility >=95 and Performance >=90 on a documented reference device/network. These are targets, not current measurements.

## 6. التسلسل | Rollout sequence

1. الرموز والمكونات المشتركة / Tokens and shared primitives.
2. هيكل التطبيق والتنقل المتجاوب / Responsive shell and navigation.
3. لوحة القيادة والعينات والشحنات / Dashboard, specimens and shipments.
4. النماذج والمؤسسات والمستخدمون والتقارير / Forms, organizations, users and reports.
5. الأجهزة والعمل دون اتصال وإمكانية الوصول / Devices, offline and accessibility.
6. الترقية بعد CI والمراجعة البصرية وموافقة مالك المنتج / Promote only after CI, visual review and product-owner approval.

لا يجيز هذا المعيار النشر الإنتاجي أو اعتماد النماذج السريرية.
This standard does not authorize production deployment or clinical form approval.
