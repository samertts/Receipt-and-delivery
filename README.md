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

لا توجد كلمة مرور افتراضية مشتركة أو كلمة مرور عشوائية مجهولة تُطبع في السجلات.

- **واجهة API:** أنشئ المسؤول الأول مرة واحدة عبر `backend/scripts/bootstrap_admin.py` باستخدام `BLS_BOOTSTRAP_USERNAME` و`BLS_BOOTSTRAP_FULL_NAME` و`BLS_BOOTSTRAP_PASSWORD` من بيئة تشغيل محمية. تُفرض عليه إعادة تعيين كلمة المرور عند أول دخول، ثم تفعيل MFA قبل استخدام الوظائف الحساسة.
- **تطبيق سطح المكتب القديم:** إذا استُخدم للتطوير فقط، يتطلب إنشاء أول مسؤول تعيين `LAB_ADMIN_PASSWORD` صراحةً في بيئة العملية قبل التهيئة. يجب أن يطابق سياسة القوة، ولا يُسجل أو يُولد تلقائياً. تُفرض إعادة تعيينه عند أول دخول. قواعد البيانات القائمة التي تحتوي مستخدمين لا يعاد تهيئتها.
- **تحذير البيانات:** قاعدة SQLite ومرفقات تطبيق سطح المكتب غير مشفرة بالكامل؛ لا تستخدمه مع بيانات مرضى أو عينات حقيقية.

لا تضع كلمات المرور في أوامر محفوظة أو ملفات المستودع أو GitHub Issues أو سجلات التشغيل. استخدم مدير أسرار/قناة تشغيل محمية، ثم أزل متغير التهيئة بعد نجاح العملية.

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
| [docs/GULA_INTEGRATION_CONTRACT.md](docs/GULA_INTEGRATION_CONTRACT.md) | عقد تكامل سلسلة حيازة العينات مع GULA LIS |

---

## الترخيص والحقوق

يُرجع إلى ملف `LICENSE` في جذر المستودع لمعرفة شروط الترخيص البرمجي الحالية. لا يُنسب النظام إلى جهة حكومية أو يُعلن أن جهة بعينها هي مالكة الحقوق المؤسسية قبل وجود تفويض أو اتفاق مكتوب من صاحب الحق. أي اعتماد أو إعادة توزيع باسم مؤسسة صحية عراقية يحتاج موافقة الجهة المختصة وتدقيقاً قانونياً مستقلاً.
