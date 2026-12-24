# الملحق العربي الكامل | Arabic Operational Reference

## 1. النطاق

يسجل BLS-Track هوية العينة المختبرية المادية وموقعها والتعامل معها وتسليمها واستلامها. لا يعد LIMS ولا يستبدل التحليل المختبري أو اعتماد النتائج أو التقارير السريرية.

يمنع استخدام بيانات مرضى أو عينات حقيقية قبل اجتياز بوابات الإصدار وموافقة دائرة صحة بابل والجهة المختبرية المخولة.

## 2. بنية الاستضافة المستهدفة

- **الخادم الأساسي:** تطبيق وقاعدة PostgreSQL مركزية داخل مركز بيانات معتمد لدائرة صحة بابل.
- **الخادم الثانوي:** موقع استعادة منفصل بالطاقة والاتصال وتحت الحوكمة العراقية ذاتها.
- **الشبكة المحلية:** تصل المؤسسات إلى الخادم المركزي عبر شبكة الدائرة الخاصة حتى عند انقطاع الإنترنت العام، إذا بقي المسار الداخلي متاحاً.
- **الاتصال الخارجي:** عبر TLS من خلال بوابة حكومية أو VPN معتمد. يمنع كشف PostgreSQL للإنترنت.
- **العمل المحلي دون اتصال:** يحتفظ PWA بطلب تسجيل العينة في قائمة مشفرة؛ لا تصبح العينة مؤكدة مركزياً حتى إقرار الخادم بالمزامنة.
- **خادم القطاع المحلي:** قدرة مستقبلية اختيارية لا تفعل إلا بعد دراسة ميدانية تثبت الحاجة؛ ليست جزءاً من قائمة PWA الحالية.

إرسال الشحنات وتأكيد الاستلام يتطلبان اتصالاً بالخادم في الإصدار الحالي. أي دعم مستقبلي لحيازة دون اتصال يجب أن يستخدم أحداثاً موقعة append-only ومعرفات فريدة ومراجعة تعارضات واختبارات مصالحة.

## 3. التعافي من الكوارث

يستهدف التصميم replication في PostgreSQL بين الموقعين، ويفضل البدء بالتكرار غير المتزامن. لا تفعل الترقية التلقائية قبل fencing للخادم القديم واختبار منع split-brain.

أهداف أولية وليست ضمانات حالية:
- RPO لا يتجاوز 5 دقائق، ويقاس بتأخر WAL أثناء تمرين فشل.
- RTO لا يتجاوز 60 دقيقة، ويقاس بتمرين تحويل واستعادة خدمة.
- نسخة كاملة مشفرة يومياً وأرشفة WAL مستمرة.
- تمرين استعادة معزول شهري، وتمرين تعافٍ من الكوارث ربع سنوي.
- هدف الإتاحة 99.9% شهرياً، غير محقق أو معتمد حتى الآن.

يجب على مالك الخدمة اعتماد RPO/RTO بعد قياس الشبكة والطاقة والموارد البشرية. لا تعتبر هذه القيم ضماناً تشغيلياً.

### سياسة النسخ الاحتياطي

1. نسخة PostgreSQL كاملة مشفرة يومياً.
2. أرشفة WAL مستمرة إلى الموقع الثانوي.
3. الاحتفاظ بـ30 نقطة يومية و12 نقطة شهرية، وفق جدول الاحتفاظ العراقي المعتمد.
4. نسخة immutable/offline منفصلة عن اعتماديات وشبكة الإنتاج.
5. حفظ مفاتيح التشفير منفصلة عن ملفات النسخ وحصرها بأشخاص مسمين.
6. مراقبة اكتمال النسخ وتأخر WAL والسعة وآخر استعادة ناجحة.
7. لا يعد نجاح مهمة النسخ دليلاً على الاستعادة؛ الاستعادة المعزولة الناجحة هي الدليل.

### تسلسل التحويل

1. إعلان الحادث وإيقاف الكتابة إذا كانت سلامة الأساسي غير مؤكدة.
2. عزل أو إطفاء الأساسي القديم لمنع split-brain.
3. التحقق من موضع إعادة التشغيل وRPO للموقع الثانوي.
4. ترقية الثانوي وفق runbook معتمد.
5. تحويل عنوان الخدمة عبر البوابة أو DNS المعتمد.
6. التحقق من قاعدة البيانات والترحيلات والمصادقة ونطاق المؤسسات والبحث والاستلام وسجل التدقيق.
7. إعادة الكتابة بعد موافقة قائد الحادث.
8. إعادة بناء الخادم القديم كنسخة تابعة؛ لا تشغل خادمين قابلين للكتابة بالتوازي.

## 4. قواعد العمل دون اتصال والمزامنة

- لكل تسجيل محلي مفتاح idempotency عشوائي ومعرف جهاز.
- تخزن البيانات المحلية مشفرة بمفتاح متصفح غير قابل للتصدير حيث يدعم المتصفح ذلك.
- ترتب القائمة، وتستخدم كل إعادة محاولة نفس الحمولة والمفتاح.
- يعيد الخادم العينة الموجودة عند إعادة إرسال متطابقة، ويرفض إعادة استخدام المفتاح مع محتوى مختلف.
- إذا تجاوز التأخير من الجمع إلى التسجيل الحد المسموح، تحول العينة للحجر والمراجعة ولا تحذف بصمت.
- القائمة محلية للجهاز وملف المتصفح؛ فقد الجهاز أو حذف الملف أو إخلاء التخزين قد يفقد العمليات غير المتزامنة.
- لا يؤكد الإرسال أو الاستلام دون اتصال في الإصدار الحالي.

## 5. خط الأساس الأمني

- TLS لكل اتصال خارج حدود المضيف المحمية.
- PostgreSQL ضمن شبكة خاصة، ويسمح بالاتصال فقط لخوادم التطبيق والنسخ.
- فرض الدور ونطاق المؤسسة في كل عملية عرض أو تعديل.
- MFA للحسابات الحساسة شرط إلزامي لكنه غير منفذ في هذا الفرع بتاريخ 2026-12-24؛ مانع إنتاجي.
- إدارة الأسرار عبر secret manager أو حقن بيئي محمي.
- سجل الحيازة والتدقيق append-only؛ التصحيح حدث جديد مع السبب والمنفذ.
- QR يحتوي رمزاً مبهمًا فقط، وCode 128 يحمل مرجع العينة دون اسم أو رقم وطني أو هاتف أو تشخيص.
- تشفير النسخ، وأقل صلاحية لقاعدة البيانات، وتحديث الأنظمة، وتقييد الوصول للسجلات.
- تبقى البيانات الصحية ضمن نطاق الاستضافة العراقية المعتمد إلا بإذن قانوني خطي.

## 6. تسلسل التجربة الميدانية

1. اعتماد الهيكل التنظيمي وأنواع العينات وحدود النقل وقواعد القبول من المختبر المختص.
2. تجهيز الأساسي والثانوي وإكمال تمارين الاستعادة والتحويل.
3. إنشاء مؤسسة اختبار وبيانات عينات اصطناعية.
4. تجربة مركز صحي واحد وقطاعه ومختبر استلام محدد.
5. اختبار طباعة QR وCode 128 على الملصقات والماسحات الفعلية.
6. محاكاة انقطاع الإنترنت والشبكة المحلية وإعادة تشغيل التطبيق والتكرار والتأخر والمستلم الخطأ وتجاوز الحرارة وفقد العينة وفشل قاعدة البيانات.
7. مقارنة السجلات الورقية والإلكترونية لفترة مضبوطة.
8. الحصول على موافقة خطية من المختبر والصحة العامة وتقنية المعلومات والأمن وإدارة الدائرة.
9. التوسع قطاعاً بعد قطاع فقط بعد اجتياز مؤشرات القبول.

## 7. بوابات الإصدار

لا يعد الإصدار جاهزاً للإنتاج حتى يثبت:
- نجاح CI على commit الإصدار نفسه.
- نجاح ترقية PostgreSQL وتجربة downgrade/forward recovery وفحص schema drift.
- نجاح الاستعادة والتحويل للموقع الثانوي ضمن RPO/RTO المعتمدين.
- نجاح عزل المؤسسات والصلاحيات ومنع الوصول بين المؤسسات.
- عدم تكرار التسجيلات عند إعادة مزامنة قائمة offline وعدم فقد السجلات المؤكدة.
- قابلية تدقيق انتقالات الحيازة والفقد والاسترداد والحجر.
- نجاح المسح والطباعة على الأجهزة الفعلية.
- اعتماد المختبر لفهرس العينات وكل إصدار نموذج منشور.
- نجاح اختبارات الحمل على أجهزة الدائرة المرجعية ضمن حدود latency والذاكرة المتفق عليها.
- عدم وجود ثغرات حرجة/عالية غير معالجة، وأي استثناء يتطلب قبول مخاطر خطياً.

## 8. حدود التنفيذ الحالية

يتضمن الفرع أساسيات تسجيل العينة والشحنات وأحداث الحيازة والهيكل التنظيمي وإصدارات النماذج ومسودات NBS/PHC وملصقات الباركود/QR وقائمة تسجيل عينات محلية مشفرة.

واجهة Vue PWA هي العميل الوحيد في هذا الفرع الذي يملك مسار العينة الفردية. تطبيق PySide6/SQLite هو تطبيق الإيصالات/المعاملات القديم ولا يثبت تكافؤ مسار العينات، كما أن قاعدة SQLite ومرفقاتها غير مشفرة بالكامل. يبقى خارج الاستخدام الإنتاجي لبيانات المرضى والعينات حتى استبعاده رسمياً من النطاق أو إكمال التشفير واستعادة المفاتيح والتحقق من مسار BLS.

الموقع الثانوي وreplication والنسخ الإنتاجية وfailover الآلي وخوادم القطاعات واختبارات الأجهزة الميدانية أعمال نشر وتشغيل لم يثبت اكتمالها بتغيير الكود. كما أن MFA غير موجود بعد.

## 9. ضوابط نشر الحاويات

- يربط ملف Compose الإنتاجي واجهة الويب على `127.0.0.1:8080`؛ يجب أن ينهي reverse proxy موثوق TLS ويمرر ترويسات البروتوكول والعميل الأصلية.
- تولد الأسرار القوية عبر أداة آمنة وتحفظ في `.env` غير المتعقب. تضبط CORS على أصل HTTPS الدقيق.
- لا ينشر منفذ Backend مباشرة على المضيف، وتبقى PostgreSQL على شبكة خاصة/loopback للإدارة والنسخ.
- يفرض Compose الإنتاجي `ENVIRONMENT=production` و`DEBUG=false` ومفتاحاً قوياً وأصول CORS صريحة.
- لا يسمح للنسخة الاحتياطية بترقية نفسها تلقائياً قبل fencing.
- أوامر Compose في ملف النشر تصلح لاختبار staging لموقع واحد فقط؛ لا تنشئ الموقع الثانوي أو replication أو النسخ أو TLS أو DNS أو failover، ولا تمثل نشر الدائرة الكامل.

## 10. عدم قابلية تعديل سجل الحيازة

تضيف migration `f5c8e3d0b721` مشغلات PostgreSQL تمنع UPDATE وDELETE وTRUNCATE على `sample_custody_events`. يسجل التصحيح كحدث تعويضي جديد مع السبب. لا يحق للمشغلين تعديل أو محو الدليل التاريخي. الترحيل خاص بـPostgreSQL ويغطيه مسار اختبارات قاعدة البيانات.

## 11. تسجيل العينات دون اتصال والتوقيت

- تستخدم عملية التسجيل قائمة كتابة محلية WAL؛ يحفظ الأمر المشفر ومفتاح idempotency في IndexedDB قبل محاولة API، لمنع فقد المفتاح عند انقطاع الاستجابة.
- يرتبط الأمر بحساب المستخدم الذي أنشأه؛ يجب تسجيل الدخول بالحساب نفسه للمزامنة. يمنع حساب آخر من إرسال الأوامر.
- القائمة تدعم تسجيل العينات فقط. إرسال الشحنات والاستلام وإرسال النماذج تتطلب اتصالاً.
- يفحص زمن الجمع إلى المختبر عندما تكون الجهة المستلمة مختبراً، وليس عند تسجيل المركز أو استلام القطاع الوسيط.
- تخزن أوقات العينات والشحنات الجديدة UTC. وتفسر التقارير تواريخ المستخدم وفق `Asia/Baghdad` وتحول حدودها إلى UTC قبل الاستعلام.
- تشفير IndexedDB يحمي القائمة المحلية في ملف المتصفح، لكنه لا يغني عن تشفير الجهاز وقفل الشاشة وحماية الحساب والطرفية. يلزم HTTPS.

## 12. سياسة قبول أنواع العينات

يفرض الفهرس حدود زمن النقل والحرارة واشتراط تسجيل الحرارة. يحتفظ `acceptance_rules` بمرجع سياسة إصدارية للمختبر، لكنه **ليس محرك قواعد سريرية قابلاً للتنفيذ**. يبقى قرار القبول أو الرفض أو الحجر بيد مختص مختبر مخول. لا تنشر نوع عينة قبل مراجعة واعتماد مرجع التعامل والقبول.

## 13. العينات المحجورة

لا يجوز إرسال العينة المحجورة إلى مركز صحي أو قطاع آخر. يمكن إحالتها فقط إلى مختبر مخول للتقييم. يبقى الحجر قائماً أثناء النقل والاستلام المختبري، ولا يرفع إلا بقرار مختبر مسجل. تجاوز الحرارة في القطاع الوسيط لا ينبغي أن يترك العينة عالقة فيه نهائياً.

## 14. ذاكرة التخزين المؤقت للفهرس دون اتصال

- يخزن فهرس أنواع العينات والمؤسسات النشطة المصرح بها مشفراً في IndexedDB بعد تحديث online ناجح.
- يرتبط التخزين بمعرف المستخدم ومؤسسته ودوره وينتهي بعد 24 ساعة؛ لا يعاد استخدامه لحساب أو دور مختلف.
- إذا لم يوجد cache حديث مطابق، يمنع التسجيل المحلي بدلاً من استخدام فهرس مجهول أو قديم.
- لا تعرف الأجهزة غير المتصلة تغييرات الهيكل أو الصلاحيات حتى الاتصال؛ يعيد الخادم التحقق من كل طلب قبل قبوله.

## 15. استرداد العينة المفقودة

تبقى العينة المفقودة مرتبطة بآخر موقع مؤكد. عند العثور عليها يسجل مستخدم مخول المؤسسة الفعلية التي عثر عليها فيها والسبب ومفتاح منع التكرار. يضيف النظام حدث حيازة جديداً ولا يعيد كتابة حدث الفقد أو الشحنة الأصلية.

## 16. الجلسة الموثقة دون اتصال

- بعد تحميل ملف المستخدم online بنجاح، يخزن الحد الأدنى من الملف والصلاحيات مشفراً في IndexedDB لمدة تصل إلى 24 ساعة لإعادة فتح PWA أثناء الانقطاع.
- هذا تسهيل محلي فقط وليس اعتماداً للخادم ولا يتيح API online؛ يعيد الخادم التحقق من cookie ونطاق المؤسسة عند المزامنة.
- تسجيل الخروج الصريح يحذف الملف المحلي لكنه يبقي أوامر العينات المشفرة مرتبطة بالمستخدم الأصلي. يجب أن يصادق المستخدم الأصلي online قبل مزامنتها.
- استخدم أجهزة عمل مخصصة ومسيطر عليها مادياً مع قفل نظام التشغيل وتسجيل خروج عند تسليم الوردية. يمنع استخدام أجهزة عامة مشتركة للتسجيل offline.

## 17. التحويل عبر القطاع الوسيط ورؤية الحيازة

يمكن للقطاع الوسيط تجهيز عينة استلمها لإرسالها عبر مسار معتمد دون اعتبارها مقبولة نهائياً من المختبر. يحتفظ المركز بحق قراءة العينة التي تعامل معها في سجل الحيازة حتى إذا أعلنت جهة الاستلام فقد الشحنة. يربط حدث الفقد بنقطتي الشحنة دون ادعاء استلام مادي غير حاصل. يتطلب الاسترداد صلاحية على سجل الحيازة والمؤسسة الفعلية التي وجدت العينة فيها.

## 18. نشر الإنتاج وترحيلات قاعدة البيانات

لا تشغل حاويات الويب ترحيلات قاعدة البيانات تلقائياً؛ لمنع تشغيل الأساسي والاحتياطي لترحيل Alembic نفسه بالتزامن.
قبل ترحيل إنتاج مضبوط:
1. تحقق من سلامة PostgreSQL الأساسي.
2. تأكد من وجود نسخة احتياطية قابلة للاستعادة.
3. نفذ خدمة الترحيل لمرة واحدة وفق إجراء معتمد.
4. تحقق من رقم migration الحالي.
5. شغل خدمات التطبيق بعد نجاح الترحيل.
6. اجعل `RUN_MIGRATIONS=false` على كل عقدة ويب واحتياطية.
7. اختبر الترقية والتراجع/الاسترداد على نسخة حديثة منزوعة البيانات الحساسة.

لا تطبق migration على قاعدة الإنتاج الوحيدة دون نسخة قابلة للاستعادة. ولا توجه موقعين قابلين للكتابة إلى قواعد منفصلة وتتوقع الحفاظ على سلامة الحيازة بالمزامنة التطبيقية.

### شبكة replication الخاصة

يبقى منفذ قاعدة البيانات على loopback افتراضياً. إذا تطلب الموقع الاحتياطي streaming replication، لا تغير عنوان الربط إلا بعد تجهيز VPN وجدار الحماية و`pg_hba.conf` وحساب replication محدود الصلاحيات. اسمح بـTCP 5432 من عنوان خاص ثابت للموقع الاحتياطي فقط؛ لا تكشف PostgreSQL للإنترنت.

## 19. بوابة تحديد معدل الطلبات

تستخدم محاولات تسجيل الدخول عداداً ذرياً مشتركاً مبنياً على PostgreSQL وتخزن HMAC لعناوين IP بدلاً من العنوان الخام. إذا تعذر العداد المشترك تفشل المصادقة مغلقة بـ503 ولا تعود إلى ذاكرة كل عملية.

محدد المعدل العام للـAPI يبقى محلياً لكل عملية ما لم يضبط Redis ويعمل. محول Redis الحالي قد يعود إلى الذاكرة المحلية إذا تعذر Redis؛ لذلك ليس حداً موزعاً مضموناً بين العمال أو المواقع. حتى اعتماد بوابة مركزية:
- أبقِ عاملاً واحداً لكل حاوية Uvicorn.
- فرض حدود API مشتركة عند reverse proxy أو API gateway المركزي.
- لا تعتمد على المحدد المحلي وحده لمنع إغراق الطلبات.
- اختبر حدود البوابة وثقة عنوان العميل المحول وسلوك failover.

## 20. حالة النسخ الاحتياطي الآلي

لا تثبت حاويات Compose الحالية وجود وكيل نسخ PostgreSQL أو جدولته. يبقى `AUTO_BACKUP_ENABLED` معطلاً في أمثلة الإنتاج. تصميم pgBackRest/WAL هو هدف تشغيلي لا خدمة منشورة. لا تفعّل المتغير ولا تدعِ أن النسخ فعالة حتى نشر الوكيل واعتماد بياناته ومفاتيحه واجتياز تمرين استعادة.

## 21. الحفاظ على بيانات المعاملات القديمة

تحتفظ قاعدة البيانات بجداول وسجلات الإيصالات/المعاملات القديمة. لا يحول BLS-Track تلقائياً كميات `TransactionItem` الإجمالية إلى سجلات `Specimen` فردية؛ فالعدد لا يثبت هوية كل عينة أو وقت جمعها أو سلسلة حيازتها أو طريقة التعامل معها. تحويلها إلى عينات وهمية يصنع تتبعاً زائفاً.

تبدأ التجربة بعينات مسجلة بصورة فردية. لا يسمح بالترحيل التاريخي إلا إذا احتوت المصادر هوية موثقة لكل عينة وأدلة الحيازة، وبعد خطة استيراد قابلة للتراجع واختبارها على نسخة منزوعة البيانات الحساسة. تبقى السجلات القديمة تاريخية ولا تخلط مع أعداد العينات الحية أو مؤشرات الحيازة.

---

# BLS-Track — Operational Architecture and Release Controls

## 1. Scope

BLS-Track records the identity, location, handling, handover and receipt of physical laboratory specimens. It is not a LIMS and does not replace laboratory analysis, result validation or clinical reporting.

The application must not be used with production patient data until the release gates in this document have passed and the Directorate of Health Babylon has approved the pilot.

## 2. Target hosting topology

- **Primary:** centrally managed application and PostgreSQL service inside the Directorate of Health Babylon's approved data-centre environment.
- **Secondary:** a separately powered, separately connected recovery site under the same Iraqi public-sector data-governance authority.
- **LAN:** facilities reach the primary service over the Directorate's private network even when the public Internet is unavailable.
- **Internet:** remote authorized facilities use TLS through the approved government gateway or VPN. PostgreSQL is never exposed directly to the Internet.
- **Local offline:** the PWA can queue specimen-registration requests in encrypted browser storage. A queued request is not a centrally confirmed specimen until the server acknowledges synchronization.
- **Sector-local server:** optional future capability, enabled only where a field connectivity study demonstrates need. It is not represented as implemented by the current PWA queue.

Shipment dispatch and receipt confirmations remain online-only in this release. This prevents an offline device from asserting custody transfer against stale central state. A later offline custody-event workflow must use signed, append-only events, unique event IDs, conflict review and reconciliation tests before activation.

## 3. Recovery design

Use PostgreSQL physical streaming replication or a supported managed equivalent between the primary and secondary sites. Start with asynchronous replication; synchronous commit is a later decision only after measuring inter-site latency and availability. Never enable automatic promotion without fencing the old primary and a tested split-brain prevention procedure.

Provisional service objectives for the pilot:

| Measure | Target | Evidence required |
|---|---:|---|
| Recovery point objective (RPO) | <= 5 minutes | measured WAL/archive lag during failure exercise |
| Recovery time objective (RTO) | <= 60 minutes | timed failover and service validation |
| Backup freshness | <= 24 hours for full backup, continuous WAL archive | automated backup and archive monitoring |
| Restore exercise | monthly | successful isolated restore report |
| Primary availability | 99.9% monthly target | monitored service-level report; not yet achieved or certified |

These are acceptance targets, not current service guarantees. The Directorate must approve final RPO/RTO based on its network, power and staffing capability.

**Target status:** older project documents contained different provisional RTO proposals. The service owner must approve one target after infrastructure measurement; the 60-minute value above is not currently measured or guaranteed.

### Backup policy

1. Daily encrypted full database backup.
2. Continuous WAL archiving to the secondary site.
3. Retain at least 30 daily recovery points and 12 monthly recovery points, subject to the approved Iraqi records-retention schedule.
4. Keep one immutable/offline copy separated from the production credentials and network.
5. Store encryption keys separately from backup files; restrict key access to named custodians.
6. Monitor backup completion, archive lag, storage capacity and last successful restore.
7. Perform monthly isolated restore tests and quarterly disaster-recovery exercises.
8. Never treat a successful backup job as proof of recoverability; only a verified restore counts.

### Failover sequence

1. Declare an incident and stop new writes if primary integrity is uncertain.
2. Fence or power-isolate the old primary to prevent split brain.
3. Verify the secondary's replay position and recorded RPO.
4. Promote the secondary using the approved runbook.
5. Switch the application endpoint through the approved gateway/DNS mechanism.
6. Verify database health, migrations, authentication, organization scope, specimen lookup, shipment receipt and audit-log continuity.
7. Re-enable writes only after the incident commander signs off.
8. Rebuild the former primary as a replica; never merge two writable primaries.

## 4. Offline and synchronization rules

- Every offline registration receives a cryptographically random idempotency key and device ID.
- Local queued specimen data is encrypted with a non-exportable browser key where the browser supports it.
- The queue is ordered and retries use the same payload and idempotency key.
- The server returns the existing specimen for an identical replay and rejects reuse of a key with changed content.
- A specimen whose collection-to-registration delay exceeds its configured limit is recorded in quarantine for review; it is not silently discarded.
- An offline queue is device-local. Device loss, browser-profile deletion or storage eviction can destroy unsynchronized records. Staff must synchronize before device replacement and report any lost device immediately.
- Dispatch and receipt are not confirmed offline in this release.

## 5. Security baseline

- Use TLS for every network hop outside a physically protected host boundary.
- Keep PostgreSQL on a private subnet; permit connections only from application and backup hosts.
- Enforce role permissions and organization-subtree scope on every list, detail and mutation route.
- Require MFA for privileged accounts and prohibit shared staff accounts.
- **Implementation status:** MFA (TOTP/WebAuthn) is not implemented in this branch as of 2026-12-24. This is a production-blocking gap; do not activate privileged production accounts until the MFA implementation and recovery/lockout tests pass.
- Use managed secrets or protected environment injection; never commit production secrets.
- Keep audit and custody events append-only. Corrections are new events with reason and actor.
- QR contains only an opaque token; Code 128 contains the specimen reference. Neither contains patient name, national ID, phone number or diagnosis.
- Apply encrypted backups, least-privilege database users, host patching and log access controls.
- Keep patient and specimen data within the approved Iraqi public-sector hosting jurisdiction unless a written legal authorization states otherwise.

## 6. Pilot sequence

1. Approve organization hierarchy, specimen types, transport limits and acceptance rules by the responsible laboratory authority.
2. Configure the primary and secondary environments and complete restore/failover exercises.
3. Create a test-only tenant and synthetic specimen records.
4. Pilot one health centre, its receiving sector and one designated laboratory.
5. Test QR and Code 128 printing on the actual label stock and scanners.
6. Simulate Internet loss, LAN loss, application restart, duplicate submissions, delayed synchronization, wrong receiver, temperature excursion, missing specimen and database failover.
7. Compare paper/electronic handover records for a controlled period.
8. Obtain written sign-off from laboratory operations, public health, IT/security and Directorate management.
9. Expand by sector only after the pilot meets all acceptance thresholds.

## 7. Release gates

A release is not production-ready until all of the following are evidenced:

- CI passes on the exact release commit.
- PostgreSQL upgrade, downgrade rehearsal and schema-drift check pass.
- Backup restore and secondary-site failover meet approved RPO/RTO.
- Organization-scope and permission tests pass, including cross-organization denial.
- Offline registration replay creates no duplicates and does not lose acknowledged records.
- Custody transitions, missing/recovered samples and quarantine decisions are auditable.
- Label scans and printing pass on actual devices.
- Laboratory owners approve the specimen catalog and each published form version.
- Load tests on Directorate reference hardware meet the agreed latency and memory budgets.
- No unresolved critical/high security finding remains; documented exceptions require written risk acceptance.

## 8. Current implementation boundary

The feature branch contains the application-level foundations and test coverage for specimen registration, shipments, custody events, organization hierarchy, form versioning, NBS/PHC draft templates, barcode/QR labels and encrypted local specimen-registration queue.

The current Vue PWA is the only client in this branch with the BLS individual-specimen workflow. The PySide6/SQLite desktop client remains the legacy receipt/transaction application and has not been shown to provide specimen-workflow parity. Its local SQLite database and attachments are not fully encrypted; ADR-003 remains under evaluation. Keep the desktop client outside production use with patient/specimen data until it is either formally excluded from the BLS production scope or receives full encryption, key recovery and a validated BLS workflow.

The secondary site, database replication, production backups, automated failover, sector-local servers and field-device acceptance tests are operational deployment work and are **not** claimed as completed by source-code changes alone.

MFA is also absent from the current authentication implementation even though it is a mandatory production security requirement. Track and close this gap before approving privileged production accounts.


## 9. Container deployment safeguards

- The production Compose file binds the web container to `127.0.0.1:8080`; a trusted host reverse proxy must terminate TLS and forward the original `X-Forwarded-Proto: https`, `X-Forwarded-For` and `X-Real-IP` headers.
- Generate URL-safe secrets with `openssl rand -hex 32` for both `POSTGRES_PASSWORD` and `SECRET_KEY`; put them in the untracked `.env` file. Set `ALLOWED_ORIGINS` to the exact public HTTPS origin (scheme and host, no path).
- The backend container is not published directly to the host. PostgreSQL remains bound to localhost for controlled administration and backup.
- Production Compose forces `ENVIRONMENT=production`, `DEBUG=false`, a non-empty `SECRET_KEY` and explicit `ALLOWED_ORIGINS`. The application rejects default database credentials and insecure HTTP CORS origins in production.
- The primary node may use `RUN_MIGRATIONS=true`. A warm standby must use `RUN_MIGRATIONS=false` while its database is a read-only replica; promote and fence the database first, then apply any approved pending migration before opening writes.
- Never expose the Compose web port directly to the public Internet without the approved TLS reverse proxy and firewall rules.
- A staging-only start, after creating and reviewing `.env`, is:

```bash
docker compose -f docker-compose.prod.yml config
docker compose -f docker-compose.prod.yml up -d --build
```

This starts the single-site stack only. It does not configure the secondary site, PostgreSQL replication, backup storage, TLS proxy, DNS or failover. Do not treat it as the complete national or Directorate production deployment.


## 10. Custody history immutability

Alembic revision `f5c8e3d0b721` installs PostgreSQL triggers that reject UPDATE, DELETE and TRUNCATE against `sample_custody_events`. Corrections must be recorded as new compensating events with a reason; operators must not edit or erase historical custody evidence. The migration is PostgreSQL-specific and is covered by the PostgreSQL migration pipeline.


## 11. Offline registration and time handling

- Specimen registration uses a write-ahead local queue: the encrypted, idempotent command is committed to IndexedDB before the online API request is attempted. A lost response therefore cannot silently discard the operation key.
- Each queued command is bound to the user account that created it. Sign back in as that same account before synchronization. A different account is blocked from sending those commands; do not clear the local queue as a workaround.
- The offline queue currently supports specimen registration only. Shipment dispatch/receipt and form submission require a live server connection; do not represent those operations as offline-capable.
- The maximum collection-to-laboratory time is evaluated when the receiving organization is configured as a laboratory. It is not evaluated when a center registers the specimen or when an intermediate sector receives it.
- New specimen and shipment timestamps are normalized to UTC for storage. Date-based reports interpret user-selected dates in `Asia/Baghdad` and convert the boundaries to UTC before querying.
- Local IndexedDB encryption protects queued payloads at rest in the browser profile, but it is not a substitute for device encryption, screen locking, account controls or endpoint security. Use HTTPS for browser cryptography and synchronization.


## 12. Specimen-type acceptance policy

The catalog enforces configured transport-time and temperature limits and whether temperature must be recorded. The `acceptance_rules` JSON is retained as a versioned policy reference for the laboratory; it is **not** an executable clinical rules engine. Final accept/reject/quarantine decisions remain with an authorized laboratory professional. Do not publish a specimen type until its handling and acceptance references have been reviewed and approved by the responsible laboratory.


## 13. Quarantined specimens

A quarantined specimen cannot be dispatched to another health center or sector. It may be forwarded only to an authorized laboratory for assessment. The quarantine flag remains active through that transit and laboratory receipt; only the laboratory's recorded decision can accept or reject it. A temperature excursion at an intermediate sector must not leave the specimen permanently stranded at that sector.


## 14. Offline catalog cache

- The active specimen-type catalog and the user's authorized active organizations are cached encrypted in IndexedDB after a successful online refresh.
- The cache is bound to the same user ID, assigned organization and role as the offline queue, and expires after 24 hours. A different account or changed role/assigned organization cannot reuse it.
- If there is no fresh matching catalog cache, offline registration is blocked rather than allowing selection against unknown or stale organizations and specimen types.
- Organization hierarchy or permission changes made while a device is offline cannot be known until reconnection. The server revalidates every queued registration against current permissions before accepting it.


## 15. Missing specimen recovery

A specimen marked missing remains assigned to its last confirmed location. If found later, an authorized receiving user records the actual finding organization, reason and idempotency key through the recovery workflow. The system appends a new custody event; it does not rewrite the original missing event or shipment record.


## 16. Offline authenticated session

- After a successful online profile load, the minimal user profile and permissions are encrypted in IndexedDB for up to 24 hours so the installed PWA can reopen during an outage.
- The cached profile is a local offline-session convenience only. It is not a server credential and grants no online API access; the server revalidates the actual HttpOnly-cookie session and organization scope when queued work is synchronized.
- Explicit logout removes the offline profile but leaves queued specimen operations encrypted and bound to their original user ID. The original user must authenticate again online before those operations can synchronize.
- Use dedicated, physically controlled workstations or devices, operating-system login/lock, and explicit logout at shift handover. Do not use shared public devices for offline specimen registration.


## 17. Intermediate-sector forwarding and custody visibility

A specimen received at an intermediate sector may be prepared for dispatch and forwarded along an approved route without being marked finally accepted by a laboratory. A facility retains read access to a specimen it handled in the custody history, including a shipment declared missing at the receiving end; missing shipment events are linked to the recorded shipment endpoints without falsely claiming physical receipt. Recovery requires the operator to be authorized for the specimen's custody history and for the actual organization where it was found.


## 18. Production deployment and database migrations

Production web containers do not run schema migrations automatically. This is deliberate: a primary node and a standby node must never race to apply the same Alembic migration during simultaneous startup or failover.

For a single controlled deployment operator, after confirming a verified backup and a maintenance/change window:

1. Start or verify the PostgreSQL primary and confirm it is healthy.
2. Run the one-shot migration service: `docker compose -f docker-compose.prod.yml --profile migration run --rm migrate`.
3. Confirm the migration command completed successfully and inspect `alembic current`.
4. Start or update the application services with `docker compose -f docker-compose.prod.yml up -d backend frontend`.
5. Keep `RUN_MIGRATIONS=false` on all web and standby application nodes.
6. For a standby database, use a documented PostgreSQL replication/failover design. Do not point two writable application sites at independently writable databases and assume application-level sync will preserve custody integrity.

Never apply migrations to the only production database without a verified, restorable backup. Rehearse upgrades and rollback/forward-recovery procedures on a recent sanitized copy first.


### Private PostgreSQL replication network

The Compose database port binds to loopback by default. If a separate standby site requires physical streaming replication, set `POSTGRES_BIND_ADDRESS` to the primary site's private VPN/interface IP only after the network tunnel, host firewall, PostgreSQL `pg_hba.conf`, and a dedicated least-privilege replication account have been configured. Permit TCP 5432 only from the standby's fixed private address; never publish PostgreSQL to the public Internet. If no approved replication link is configured, leave the loopback default unchanged.


## 19. Rate-limiting deployment gate

Login attempts now use an atomic PostgreSQL-backed fixed-window counter shared by application workers and the replicated database. Client addresses are HMAC-hashed before storage; raw IP addresses are not persisted. If the shared counter store is unavailable, login requests fail closed with HTTP 503 rather than falling back to per-process memory.

The general API limiter remains process-local unless Redis is explicitly configured and healthy; the current Redis adapter falls back to process-local memory if Redis is unavailable. It is a secondary per-process control, not a guaranteed distributed limit across workers or sites. Therefore:
- Keep one Uvicorn worker per application container (`WEB_CONCURRENCY=1`) until gateway limits are verified.
- Enforce shared API request limits at the approved central reverse proxy/API gateway, consistently across all backend replicas.
- Do not treat the in-process API limiter as the sole defense against request floods.
- Verify gateway limits, forwarded-client-IP trust, and failover behavior during security acceptance testing.

Login counters use fixed windows (default 5 attempts per 60 seconds) and stale hashed keys are periodically cleaned. The shared database is required for login rate-limit decisions; loss of that database already prevents normal authentication and is surfaced explicitly as a 503.


## 20. Automated backup status

The current Compose stack does not install or schedule a PostgreSQL backup agent. Therefore `AUTO_BACKUP_ENABLED` remains false in production examples. The documented pgBackRest/WAL-archive design is an operational target, not an implemented service. Do not set this flag to true or claim backups are active until the approved backup agent is deployed, its credentials and encryption keys are provisioned, and a restore drill has passed.


## 21. Legacy transaction data preservation

The legacy receipt/transaction tables and their records are retained. The BLS-Track specimen module does not automatically convert old aggregate `TransactionItem` quantities into individual `Specimen` records: aggregate counts do not prove the identity, collection time, custody chain, or handling history of each physical sample. Converting them into synthetic specimens would create false traceability.

The pilot begins with individually registered specimens. Historical backfill is permitted only when source records provide a verifiable per-specimen identity and custody evidence, and after a reviewed, reversible import plan has been tested on a sanitized copy. Until then, legacy records remain historical records and are not mixed into live specimen counts or chain-of-custody metrics.
