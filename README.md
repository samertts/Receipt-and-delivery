# BLS-Track — نظام بابل لتتبع العينات المختبرية

**Babylon Laboratory Specimen Tracking System**

منصة لتسجيل العينات المختبرية الفردية وتتبع انتقالها بين المراكز الصحية والقطاعات والمختبرات، مع سلسلة حيازة موثقة، نماذج ديناميكية، دعم العمل المحلي دون الإنترنت، ومزامنة آمنة. يحتفظ المستودع أيضاً بمكونات نظام الاستلام القديم إلى حين خطة فصل وترحيل معتمدة.

---

## المميزات

- **إيصالات استلام وتسليم** مع ترقيم تلقائي `LAB-YYYY-XXXXXX`
- **التحقق الإلزامي لمعادلة العينات** قبل الحفظ
- **إدارة المستخدمين والصلاحيات** (Admin / Supervisor / User / Auditor)
- **إدارة المؤسسات** الديناميكية
- **أنواع معاملات وأنواع عينات** ديناميكية
- **PDF احترافي** مع QR Code و Barcode وتوقيعات
- **سجل تدقيق (Audit Log)** غير قابل للتعديل
- **إدارة المرفقات** مع SHA-256 hash وضغط صور
- **نسخ احتياطي محلي**
- **واجهة سطح مكتب** (PySide6 + SQLite)
- **واجهة ويب** (FastAPI + Vue 3 + PostgreSQL)
- **ـPWA** (Progressive Web App) مع دعم عدم الاتصال
- **ـAPI RESTful** مع توثيق Swagger
- **ـDocker** support
- **ـCI/CD** via GitHub Actions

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
