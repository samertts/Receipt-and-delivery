# فهرس النماذج | BLS-Track Form Catalogue — Initial Draft Set

## تنبيه اعتماد | Approval notice

**العربية:** جميع التعريفات أدناه مسودات أولية وليست نماذج سريرية معتمدة. لا تنشر للاستخدام التشغيلي قبل مراجعة المختبر والرعاية الصحية الأولية والصحة العامة للحقول والأساس القانوني وفترة الاحتفاظ وحدود النقل ومعايير القبول.

**English:** All definitions below are initial drafts, not approved clinical forms. Do not publish them for operational use until laboratory, primary-health-care and public-health owners review the fields, legal basis, retention period, transport limits and acceptance criteria.

يضيف سكربت البذر النماذج بحالة `draft` فقط:
The seed script inserts templates with `draft` status only:

```bash
cd backend
python scripts/seed_bls_templates.py
```

## 1. غربلة حديثي الولادة | Newborn screening (NBS)

- **NBS-001 — جمع عينة الغربلة / Screening collection:** مرجع مولود مشفر، تاريخ/وقت الولادة والجمع، وزن الولادة، عمر الحمل، الخداج، نقل الدم قبل الجمع، رقم دفعة ورق الترشيح، باركود البطاقة ورمز الجامع. / Coded newborn reference, birth and collection date/time, birth weight, gestational age, prematurity, pre-collection transfusion flag, filter-paper lot, card barcode and collector code.
- **NBS-002 — فحص جودة DBS / DBS quality check:** باركود البطاقة، اكتمال/تشبع البقع، الطبقات، التلوث، التجفيف، قرار الجودة والملاحظة. / Card barcode, completeness/saturation, layered spots, contamination, drying check, quality decision and note.
- **NBS-003 — متابعة إعادة الجمع / Repeat collection follow-up:** باركود البطاقة الأصلية، السبب، وقت الإبلاغ، الموعد النهائي وحالة المتابعة. / Original card barcode, reason, notification time, due date and follow-up state.
- **NBS-004 — بيان إرسال/استلام / Dispatch and receipt manifest:** رقم الشحنة وأعداد البطاقات وأوقات الإرسال والاستلام. / Shipment number, card counts and dispatch/receipt timestamps.

لا تخزن اسم المولود أو الأم أو الهاتف أو الرقم الوطني في حمولة النموذج العامة. استخدم مرجعاً محلياً معتمداً منفصلاً عن نظام الهوية المخول. لا تضع الملصق فوق دوائر DBS أو معلومات الشركة المصنعة المطلوبة.
Do not store the newborn's or mother's name, phone number or national ID in the generic form payload. Use an approved local reference separate from the authorized identity system. Never place labels over DBS circles or manufacturer-required information.

## 2. نماذج مختبر الرعاية الأولية | Primary-health-care laboratory forms

- **PHC-001:** طلب مختبري عام، مرجع محلي، رموز الفحوص المطلوبة، الأولوية، وقت الجمع، الوحدة الطالبة وملاحظة سريرية موجزة. / General laboratory request, local reference, requested test codes, priority, collection time, requesting unit and brief clinical note.
- **PHC-002:** بيانات جمع الدم، نوع الأنبوب والوقت وموقع الجمع وملاحظة انحلال الدم المرئي. / Blood collection metadata: tube type, time, collection site and visible haemolysis observation.
- **PHC-003:** بيانات جمع البول، طريقة الجمع والوقت والحاوية المغلقة والتلوث المرئي. / Urine collection metadata: collection method, time, sealed container and visible contamination.
- **PHC-004:** بيانات جمع البراز، الوقت والحاوية والمادة الحافظة والتلوث المرئي. / Stool collection metadata: time, container, preservative flag and visible contamination.
- **PHC-005:** إحالة البلغم/الجهاز التنفسي، التسلسل والوقت والحاوية والتسرب ومرجع البرنامج. / Sputum/respiratory referral: sequence, time, sealed container, leakage and programme reference.
- **PHC-006:** إحالة المسحة، الموقع والوقت ووسط النقل وملاحظة التسرب. / Swab referral: site, time, transport medium and leakage observation.
- **PHC-007:** إحالة عينة ترصد مرض انتقالي مع مرجع الحدث والأولوية. / Communicable-disease surveillance referral with event reference and urgency.
- **PHC-008:** بيان تجميع عينات القطاع. / Sector specimen consolidation manifest.

## 3. عقد منشئ النماذج | Dynamic form-builder contract

أنواع الحقول الأولية المسموحة: `text`, `number`, `date`, `datetime`, `boolean`, `select`. لكل نموذج رمز وإصدار ثابت. تنشأ المراجعة الجديدة كمسودة جديدة؛ لا يعدل الإصدار المنشور في مكانه. تحفظ الإرسالية نسخة الإصدار المستخدمة.
Initial permitted field types: `text`, `number`, `date`, `datetime`, `boolean`, `select`. Each template has a code and immutable version. Revisions create new drafts; published versions are not edited in place. Submissions retain the exact version used.

لا يسمح HTML أو JavaScript حر أو رفع ملفات أو حسابات مخفية أو حقول روابط خارجية في المنشئ الأولي. يتحقق API من المفاتيح والأنواع والقيم المطلوبة وخيارات select. يجب عرض النصوص المهروبة لا HTML الخام.
No arbitrary HTML, JavaScript, file uploads, hidden calculations or external URL fields are allowed in the initial builder. The API validates keys, types, required values and select options. Render escaped text, never raw HTML.

## 4. نماذج محتملة لاحقاً | Potential later templates

قد تضاف إحالات فحوص الحمل وفقر الدم والسكري وتحليل/زرع البول وفحوص البراز والملاريا وزرع الدم والمسحات والتحقيق الوبائي وعينات المياه والأغذية والبيئة وبرامج أخرى، فقط بعد اعتماد قائمة الفحوص الفعلية من المختبر المستلم.
Potential later templates include antenatal, anaemia and diabetes referrals; urinalysis/culture; stool and malaria testing; blood culture and swab pathways; outbreak investigation; water/food/environmental samples; and other programmes, only after the receiving laboratory approves the actual testing menu.

وجود النموذج في هذا الفهرس لا يجيز تفعيل الفحص أو نوع العينة.
Listing a form here does not authorize activation of a test or specimen type.
