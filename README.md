# BLS-Track — نظام بابل لتتبع العينات المختبرية

**Babylon Laboratory Specimen Tracking System**

منصة لتسجيل العينات المختبرية الفردية وتتبع انتقالها بين المراكز الصحية والقطاعات والمختبرات، مع سلسلة حيازة موثقة، وشحنات مجمعة، وكتالوج ونماذج مختبرية ذات إصدارات معتمدة، وسجل تدقيق قابل للتحقق.

> **حالة الإصدار:** هذا الفرع قيد التطوير والتأهيل، وليس إصداراً إنتاجياً معتمداً. يمنع إدخال بيانات مرضى حقيقية قبل اجتياز بوابات الإصدار والموافقة الرسمية على التجربة.
>
> **واجهة BLS الحالية:** تطبيق Vue PWA مع FastAPI وPostgreSQL هو مسار واجهة العينات الجاري تطويره. ويمكن تثبيته كتطبيق ويب على أجهزة Android وiOS والحاسوب؛ لا توجد في هذا الفرع تطبيقات Android أو iOS أصلية منفصلة.
>
> **تطبيق سطح المكتب:** تطبيق PySide6/SQLite الموجود هو تطبيق الاستلام القديم، ولا يحقق حالياً تكافؤ دورة حياة العينة الفردية في BLS-Track. كما أن تشفير قاعدة SQLite ومرفقاتها بالكامل لم يُنجز بعد؛ لذلك لا يُعتمد لمعالجة بيانات مختبر حقيقية.
>
> **تحذير أمني للإصدارات القديمة:** ملفات EXE المنشورة للإصدارات التاريخية `v1.0.0` و`v1.1.0` ونسخ RC تتضمن اعتماداً إدارياً مشتركاً ثابتاً في مصدرها. لا تثبّتها ولا تستخدمها مع بيانات صحية أو عينات حقيقية. إصلاح وثائق الفرع الحالي لا يغيّر الملفات التنفيذية القديمة؛ يجب إيقاف توزيعها حتى استبدالها بحزمة مؤمنة ومسار ترحيل يحافظ على قاعدة البيانات والمرفقات.
>
> **العمل دون اتصال:** التسجيل المحلي للعينة فقط مدعوم حالياً بقائمة مشفرة ومزامنة لاحقة. إرسال الشحنة واستلامها وإرسال النماذج يتطلب اتصالاً بالخادم في هذا الإصدار.

---

## المميزات

- **تسجيل عينة فردية** بمعرف فريد ورمز QR/Barcode.
- **تجميع العينات في شحنات** بين المركز الصحي والقطاع والمختبر.
- **سلسلة حيازة append-only** مع أحداث الاستلام والتسليم والفقد والاسترداد.
- **إدارة المؤسسات والمسارات** وفق التسلسل التنظيمي وصلاحيات النطاق.
- **حجر العينات والاستثناءات** مع قرار نهائي من المختبر المختص.
- **نماذج ديناميكية ذات إصدارات**، وتتضمن مسودات أولية لنماذج PHC وNBS/DBS؛ ولا تعد النماذج معتمدة سريرياً قبل موافقة الجهة المختصة.
- **PWA عربية** مع تسجيل عينات محلي مشفر ومزامنة آمنة عند عودة الاتصال.
- **تقارير وسجل تدقيق** مع حفظ بيانات النظام القديم دون تحويل كميات إجمالية إلى عينات فردية مصطنعة.
- **API موثق** وواجهة ويب مبنية على Vue 3 وFastAPI وPostgreSQL.
- **Docker وGitHub Actions** للتحقق والبناء المستمر.

---

## هيكل المشروع

```
├── backend/                   # BLS-Track FastAPI API
│   ├── app/                   # API, domain services, models and schemas
│   ├── alembic/               # PostgreSQL migrations
│   └── tests/                 # Backend/API/security tests
├── frontend/                  # BLS-Track Vue 3 PWA
│   ├── src/                   # API client, views, components and stores
│   └── tests/                 # Frontend tests
├── docs/                      # Maintained product, security and operations docs
│   ├── adr/                   # Architecture decision records
│   ├── security/              # Threat model and authorization controls
│   ├── operations/            # Runbooks and operational procedures
│   ├── deployment/            # Deployment and acceptance evidence
│   ├── performance/           # Benchmarks and baselines
│   └── archive/               # Historical reports (not current certification)
├── lab_system/                # Legacy PySide6/SQLite desktop application
├── scripts/                   # Build, maintenance and migration utilities
├── installer/                 # Legacy Windows installer assets
├── tests/                     # Legacy desktop test suite
├── deploy/                    # Deployment examples and host configuration
├── docker-compose*.yml        # Local and production Compose profiles
└── .github/                   # CI, templates and dependency automation
```

---

## التشغيل السريع

### واجهة سطح المكتب

```bash
pip install -r requirements.txt
python main.py
```

### بناء نسخة Windows EXE

على Windows شغّل PowerShell من جذر المشروع لتنفيذ الاختبارات وبناء النسخة المحمولة والمثبت اختياريًا:

```powershell
Set-ExecutionPolicy -Scope Process Bypass
.\scripts\build_windows.ps1
```

التفاصيل ومسار GitHub Actions موضحان في [دليل بناء Windows](docs/WINDOWS_BUILD.md). لا يمكن إنتاج Windows EXE موثوق من Linux مباشرة عبر PyInstaller. لإعداد التحديثات الآلية الموقعة راجع [دليل Auto-updater](docs/AUTO_UPDATER.md).

### واجهة الويب (API)

يتطلب المسار الخلفي Python 3.12 وقاعدة PostgreSQL وخدمة Valkey محليتين. من جذر المشروع:

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

على Windows فعّل البيئة عبر `.venv\\Scripts\\Activate.ps1`. إعداد قواعد البيانات والمتغيرات موضح في [دليل التشغيل](docs/BLS_TRACK_OPERATIONS.md).

الوثائق التفاعلية: http://localhost:8000/api/docs

### باستخدام Docker

هذا المسار للتطوير المحلي فقط، وليس إعداد نشر إنتاجي:

```bash
cp .env.example .env
docker compose up -d
```

لا تستخدم `docker-compose.yml` الافتراضي كنشر إنتاجي. راجع [دليل التشغيل](docs/BLS_TRACK_OPERATIONS.md) و[دليل النشر](DEPLOYMENT_GUIDE.md) قبل إعداد بيئة فعلية.

### إنشاء مسؤول النظام الأول

لا توجد كلمة مرور افتراضية مشتركة. يُنشأ حساب المسؤول الأول مرة واحدة عبر أداة التهيئة الآمنة، باستخدام المتغيرات `BLS_BOOTSTRAP_USERNAME` و`BLS_BOOTSTRAP_FULL_NAME` و`BLS_BOOTSTRAP_PASSWORD`. راجع [دليل تشغيل BLS-Track](docs/BLS_TRACK_OPERATIONS.md) وطريقة التهيئة في `backend/scripts/bootstrap_admin.py`.

**لا تستخدم حسابات أو كلمات مرور افتراضية في أي بيئة فعلية.**

---

## التوثيق

ابدأ من [فهرس التوثيق](docs/README.md) و[حوكمة المستودع](docs/REPOSITORY_GOVERNANCE.md). يوضح [حالة الإصدار الحالية](docs/BLS_TRACK_CURRENT_RELEASE_STATUS.md) ما هو منفذ فعلياً وما يزال مانعاً للإنتاج. التقارير التاريخية ليست شهادات إنتاج حالية؛ راجع [سياسة الأرشفة](docs/archive/README.md).

| الملف | الوصف |
|------|-------|
| [ARCHITECTURE.md](ARCHITECTURE.md) | شرح العمارة التقنية |
| [SECURITY.md](SECURITY.md) | السياسات الأمنية |
| [API.md](API.md) | توثيق API |
| [CONTRIBUTING.md](CONTRIBUTING.md) | دليل المساهمة |
| [CHANGELOG.md](CHANGELOG.md) | سجل التغييرات |
| [DEVICE_INTEGRATION.md](DEVICE_INTEGRATION.md) | تكامل الكاميرا والباركود وOCR وNFC والطباعة والجسر المحلي |
| [docs/AUTO_UPDATER.md](docs/AUTO_UPDATER.md) | إعداد التحديثات الآلية الموقعة لتطبيق Windows |
| [docs/WINDOWS_BUILD.md](docs/WINDOWS_BUILD.md) | بناء نسخة Windows EXE والمثبت |

---

## الترخيص

هذا النظام مملوك لـ Iraqi Health Laboratory Directorate.
