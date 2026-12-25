# ADR-005: تحليل ملفات ملاكات الموظفين محلياً داخل خادم BLS

**الحالة | Status:** قرار معماري معتمد للتنفيذ التدريجي — لا يجيز استيراد الحسابات أو تفعيلها.
**التاريخ | Date:** 2026-12-24

## السياق | Context

تحتاج المؤسسات الصحية إلى تحليل كشوف الموظفين العربية والإنجليزية مع حماية بيانات الهوية والاتصال. رفع الملف إلى مزود ذكاء اصطناعي خارجي أو نموذج عام غير مناسب لبيانات الموظفين الحكومية، كما أن الاستيراد الآلي المباشر قد ينشئ حسابات أو صلاحيات خاطئة.

Health institutions need to analyze Arabic/English staff spreadsheets while protecting identity and contact data. Sending workbooks to third-party AI providers is unsuitable for government personnel data, and direct automated import could create incorrect accounts or permissions.

## القرار | Decision

1. يبدأ النظام بمطابقة حتمية لقواعد ومرادفات عربية/إنجليزية وتشابه نصي؛ لا يستخدم LLM أو API خارجي أو GPU.
2. يرسل المستخدم XLSX إلى واجهة BLS المصرح بها عبر اتصال المؤسسة المحمي؛ تتم المعالجة في ذاكرة خادم BLS فقط، ولا تحفظ بيانات الصفوف أو يعادها.
3. يمنع تحليل الأعمدة الحساسة ويضع المطابقات غير المؤكدة والتكرارات للمراجعة البشرية.
4. تفرض حدود الملفات والمكونات المضغوطة والأوراق والأعمدة والصفوف والخلايا قبل التحليل.
5. لا تنشأ حسابات ولا أدوار ولا كلمات مرور ولا موافقات من ملف Excel. دورة الملاك/الدعوات/التفعيل/موافقة المشرف تتطلب مخطط قاعدة بيانات وعقود API منفصلة.
6. أي نموذج محلي مستقبلي يجب أن يكون اختيارياً وقابلاً للتعطيل، ويقتصر على بيانات وصفية غير معرفة، ولا يستقبل بيانات مرضى أو موظفين أو أسراراً.

The initial engine uses deterministic Arabic/English synonyms and fuzzy matching. It does not use an LLM, external API or GPU. The user uploads an XLSX file to the authorized BLS endpoint over the institution's protected connection; processing occurs in BLS server memory only. Staff row values are neither persisted nor returned. Sensitive headings are ignored, ambiguous mappings require human review, and file/package/sheet/row/column/cell limits are enforced. Excel must never create accounts, roles, passwords or approvals. Any future local model must be optional, disableable and limited to non-identifying metadata.

## المبررات | Rationale

- حماية سيادة البيانات وتقليل نقل بيانات الموظفين.
- قابلية تفسير النتائج وإعادة إنتاجها واختبارها دون تكاليف تشغيل نماذج.
- عدم الاعتماد على اتصال إنترنت خارجي أو خدمة مدفوعة.
- إبقاء قرارات الهوية والصلاحيات والاعتماد بيد مسؤول مخول.
- تقليل سطح الهجوم مقارنة بتحميل مصنفات تحتوي بيانات شخصية إلى مزود خارجي.

- Preserve data sovereignty and minimize staff-data movement.
- Keep results explainable, reproducible and testable without model-serving costs.
- Avoid external Internet and paid-service dependencies.
- Keep identity, permission and approval decisions with authorized staff.
- Reduce exposure compared with uploading personal-data workbooks to external providers.

## المخاطر والضوابط | Risks and controls

| الخطر / Risk | الضابط / Control |
|---|---|
| ملف XLSX مضغوط خبيث / Malicious compressed workbook | حدود ZIP والحجم والنسبة وفحص CRC |
| أبعاد ورقة ضخمة / Oversized worksheet dimensions | حدود 20 ورقة و200 عمود و20,000 صف و2,000,000 خلية |
| بيانات شخصية في الأعمدة / Personal data columns | قائمة تجاهل الرؤوس الحساسة وعدم إعادة صفوف البيانات |
| مطابقة خاطئة / False mapping | درجات تحفظية، كشف التكرار، تأكيد بشري |
| إساءة استخدام الاستيراد / Import abuse | صلاحية `manage_users` وعدم إنشاء حسابات |
| تسرب اسم الملف / Filename metadata leakage | لا يعاد اسم الملف في الاستجابة ولا يحفظ |
| اعتماد مستقبلي على AI خارجي / Future external AI dependency | منع صريح لبيانات الهوية والمرضى والموظفين، ومراجعة أمنية منفصلة |

## حدود القرار | Non-goals

هذا القرار لا يجيز استيراد بيانات الموظفين إلى سجل دائم، ولا تفعيل الحسابات أو الموافقة عليها، ولا تحليل بيانات العينات أو المرضى، ولا يثبت جاهزية الإنتاج. يلزم اختبار CI ومراجعة أمنية وموافقة الجهة الصحية قبل أي تجربة تشغيلية.
This ADR does not authorize persistent staff-roster imports, account activation/approval, specimen or patient-data analysis, or production use. CI, security review and health-authority approval remain required before operational piloting.
