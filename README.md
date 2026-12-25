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
├── backend/                    # FastAPI web API
│   ├── app/
│   │   ├── api/v1/            # API endpoints
│   │   ├── core/              # Config, security, logging, exceptions
│   │   ├── db/                # Database session & base
│   │   ├── models/            # SQLAlchemy models
│   │   ├── schemas/           # Pydantic schemas
│   │   └── services/          # Business logic
│   └── tests/                 # API tests
├── frontend/                   # Vue 3 PWA
│   └── src/
│       ├── api/               # API client
│       ├── components/        # Layout & shared components
│       ├── pages/             # Page components
│       ├── router/            # Vue Router
│       └── stores/            # Pinia stores
├── lab_system/                 # PySide6 desktop app
│   └── app/
│       ├── auth/              # Authentication & permissions
│       ├── database/          # SQLite schema & migrations
│       ├── printing/          # PDF generation
│       ├── services/          # Business logic
│       └── ui/                # Desktop UI
├── scripts/                    # Utility scripts
├── installer/                  # Windows installer (Inno Setup)
├── tests/                     # Desktop app tests
├── docker-compose.yml         # Docker setup
└── .env.example               # Environment template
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

```bash
cd backend
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

الوثائق التفاعلية: http://localhost:8000/api/docs

### باستخدام Docker

```bash
cp .env.example .env
docker compose up -d
```

### إنشاء مسؤول النظام الأول

لا توجد كلمة مرور افتراضية مشتركة. يُنشأ حساب المسؤول الأول مرة واحدة عبر أداة التهيئة الآمنة، باستخدام المتغيرات `BLS_BOOTSTRAP_USERNAME` و`BLS_BOOTSTRAP_FULL_NAME` و`BLS_BOOTSTRAP_PASSWORD`. راجع [دليل تشغيل BLS-Track](docs/BLS_TRACK_OPERATIONS.md) وطريقة التهيئة في `backend/scripts/bootstrap_admin.py`.

تطبيق سطح المكتب القديم (PySide6/SQLite) له تهيئة محلية منفصلة: يجب ضبط `LAB_ADMIN_PASSWORD` قبل أول تشغيل ينشئ الحساب المحلي. إذا غاب المتغير أو كانت القيمة ضعيفة، يتوقف إنشاء الحساب بدلاً من توليد كلمة مرور غير معلومة. هذا المتغير لا يحل محل `BLS_BOOTSTRAP_PASSWORD` ولا يُستخدم لتهيئة خادم BLS.

**لا تستخدم حسابات أو كلمات مرور افتراضية في أي بيئة فعلية.**

---

## التوثيق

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
