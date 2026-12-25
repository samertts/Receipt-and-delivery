# BLS-Track API Reference and Legacy Compatibility - نظام تتبع العينات المختبرية

Base URL: `/api`

Interactive docs: `/api/docs` (Swagger) | `/api/redoc` (ReDoc)

---

## Authentication

### GET /api/auth/me

يعيد بيانات المستخدم الحالي، الدور، الصلاحيات الفعلية، وجميع الأدوار المدعومة. يتطلب access token صالحًا.

### POST /api/auth/login

Authenticate using an individually provisioned account. There is no shared default username or password.

**Request:**
```json
{
  "username": "<configured-username>",
  "password": "<securely-provisioned-password>"
}
```

**Response:**

- Browser clients receive Secure, HttpOnly session cookies; JavaScript does not receive or store JWT values.
- Non-browser API clients receive a token response and must protect tokens in the client credential store.

The initial administrator is created once through `backend/scripts/bootstrap_admin.py` using protected environment variables. Never place actual credentials in documentation, source control, screenshots, or issue comments.

### POST /api/auth/refresh

Refresh the browser session using the Secure, HttpOnly refresh cookie and the CSRF protection required by the endpoint. Browser JavaScript must not read, store, or send the refresh token value.

### POST /api/auth/logout

Revoke the current session and clear browser session cookies. Requires an authenticated session.

### POST /api/auth/change-password

Change the authenticated user's password. The request body is defined by the OpenAPI schema; never include real passwords in logs or example payloads.

### MFA / المصادقة الثنائية

| Method | Path | Purpose |
|---|---|---|
| POST | `/api/auth/mfa/enroll/start` | Start TOTP enrollment; returns a one-time QR image and manual setup key |
| POST | `/api/auth/mfa/enroll/verify` | Verify enrollment code, enable MFA, rotate existing sessions, and show one-time recovery codes |
| POST | `/api/auth/mfa/verify-login` | Complete a password-authenticated MFA challenge using a TOTP or one recovery code |
| GET | `/api/auth/mfa/status` | Return whether MFA is enabled and required for the current role |

TOTP uses RFC 6238 (six digits, 30-second period). The login challenge expires after five minutes and permits at most five failed attempts. TOTP time-step reuse is rejected. Recovery codes are one-time and stored only as password hashes. Administrators and supervisors are required to enroll before accessing protected operations in production/staging.

Production and staging require an independent `MFA_ENCRYPTION_KEY`: Base64-encoded 32-byte key material, provisioned from the deployment secret manager. It must not be reused from `SECRET_KEY`, committed to source control, or stored in the database. Generate a key with:

```bash
python3 -c "import base64,secrets; print(base64.b64encode(secrets.token_bytes(32)).decode())"
```

The controlled two-person administrative MFA recovery workflow is implemented on the isolated branch `security/mfa-admin-recovery-2026-12`; it is not yet production-approved. It does not provide a direct reset endpoint or a permanent bypass. Automatic SMS/email/push delivery is not configured; the workflow requires a manual notification through an approved channel and records the outcome. A first-administrator break-glass procedure remains an offline dual-custodian process, not an API endpoint.

### Two-person administrative MFA recovery (development branch)

These endpoints are mounted under `/api/v1/auth` in the current BLS API. They are restricted to active system administrators with MFA enabled.

| Method | Path | Purpose |
|---|---|---|
| POST | `/mfa/admin-recovery/requests` | Create a 30-minute request for a different privileged account; requires current password plus a fresh TOTP or unused recovery code, reason and optional incident reference |
| GET | `/mfa/admin-recovery/requests?status=pending` | List bounded recovery request metadata; optional status filter |
| POST | `/mfa/admin-recovery/requests/{request_id}/approve` | Independent administrator approval with fresh re-authentication |
| POST | `/mfa/admin-recovery/requests/{request_id}/reject` | Independent administrator rejection with a mandatory reason |
| POST | `/mfa/admin-recovery/requests/{request_id}/notification-outcome` | Record manual target notification as `delivered` or `failed` |

The requester, target and approver must be three distinct people. The target cannot request or approve their own reset. PostgreSQL triggers protect request identity and justification from mutation, constrain legal state transitions and reject DELETE/TRUNCATE. Approval atomically clears the old TOTP secret, removes recovery codes, consumes outstanding MFA challenges, increments the target token version and requires the target to enroll a new factor. Requests cannot be approved after expiry or approved twice.

Do not include patient identifiers, specimen barcodes or clinical details in the reason, incident reference or notification note. OTPs, recovery codes, passwords, encrypted secrets and challenge tokens are never returned in these responses or written to audit details. The audit event references the immutable request ID; the justification remains in the request record.

The notification endpoint records an administrator's attestation after the target has been contacted through a separately approved channel. It does not send messages itself and does not imply delivery unless the outcome is recorded as delivered.

Implementation details and remaining release gates: [Administrative MFA recovery status](docs/security/MFA_ADMIN_RECOVERY_IMPLEMENTATION.md). Exact-head CI, security review, notification-channel ownership, distributed rate limiting and operational recovery drills remain required before production acceptance.

---
---

## BLS-Track specimen workflow API

All endpoints in this section are mounted under `/api/bls`. They operate on individually registered laboratory specimens and their chain of custody, not on aggregate counts in legacy receipts.

| Method | Path | Purpose |
|---|---|---|
| GET | `/specimen-types` | List active specimen types |
| POST | `/specimen-types` | Create a specimen type |
| PATCH | `/specimen-types/{type_id}/status` | Change specimen-type status |
| POST | `/specimens` | Register an individual specimen |
| GET | `/specimens` | Search/list specimens within the user's authorized organization scope |
| GET | `/specimens/by-barcode/{barcode_value}` | Resolve a specimen by barcode |
| GET | `/specimens/{specimen_id}` | Read specimen details and custody history |
| GET | `/specimens/{specimen_id}/label.pdf` | Generate specimen label PDF |
| GET | `/routes` | List configured specimen routes |
| POST | `/routes` | Create a specimen route |
| POST | `/routes/{route_id}/deactivate` | Deactivate a route |
| POST | `/shipments` | Create a shipment for a permitted route |
| GET | `/shipments` | List shipments visible to the current organization |
| POST | `/shipments/{shipment_id}/receive` | Record receipt of a shipment |
| POST | `/specimens/{specimen_id}/decision` | Record an authorized laboratory decision |
| POST | `/specimens/{specimen_id}/recover` | Record recovery of a missing specimen |
| GET | `/reports/summary` | Read specimen and shipment summary metrics |
| GET | `/form-templates` | List versioned form templates |
| POST | `/form-templates` | Create a form-template draft |
| POST | `/form-templates/{template_id}/publish` | Publish an approved template version |
| POST | `/form-templates/{template_id}/retire` | Retire a template version |
| GET | `/form-submissions` | List authorized form submissions |
| POST | `/form-submissions` | Submit a form against a template version |

The full request/response schemas, validation constraints and authorization dependencies are published by the running service at `/api/openapi.json` and `/api/docs`. Do not infer a clinical acceptance rule from a schema or metadata field: specimen handling and final acceptance/rejection remain under the responsible laboratory's approved procedures.

**Offline boundary:** the current PWA queue supports offline specimen registration only. Shipment dispatch/receipt and form submission require a live server connection. Do not use legacy `/api/sync` endpoints as a substitute for the BLS specimen queue.

**Privacy:** QR labels carry opaque identifiers and barcode values carry a specimen reference. Do not place patient name, national ID, phone, address, diagnosis, or other direct identifiers in labels or free-form specimen metadata.

---

## Legacy transaction compatibility API

The following transaction endpoints preserve the earlier receipt/count workflow for historical compatibility. They are not the current BLS individual-specimen workflow. Do not create new live specimen custody records through aggregate transaction items.

---

## Localization

تدعم الواجهة العربية والإنجليزية. يُحفظ اختيار المستخدم محليًا، وتتحول الصفحة تلقائيًا بين اتجاهي `RTL` و`LTR`. تُرسل صفحة التقارير معامل `lang=ar` أو `lang=en` إلى Backend لتوطين عناوين وحقول ملفات PDF وExcel.

## Dashboard

### GET /api/dashboard/summary

إرجاع مؤشرات لوحة التحكم وبيانات الرسوم البيانية للمستخدمين المصرح لهم برؤية لوحة التحكم.

**Query Parameters:**

| Param | Type | Description |
|---|---|---|
| days | int | عدد أيام الاتجاه اليومي، من 7 إلى 90، والقيمة الافتراضية 7 |

**Response data:**

```json
{
  "summary": {
    "total_transactions": 125,
    "total_organizations": 18,
    "by_status": {
      "approved": 80,
      "draft": 20,
      "rejected": 10,
      "archived": 10,
      "cancelled": 5
    }
  },
  "trends": {
    "total": 12,
    "approved": 8,
    "draft": -4,
    "orgs": 3
  },
  "trend": [{"date": "2026-08-24", "count": 16}],
  "by_type": [{"key": "استلام", "count": 70}],
  "recent_transactions": []
}
```

تُرجع الواجهة الخلفية هذه البيانات داخل غلاف الاستجابة القياسي `{success, message, data, meta}`. يتطلب endpoint صلاحية `view_dashboard`.

---

## Reports

### GET /api/reports/summary

يعيد تقرير المعاملات والإحصائيات وفق الفلاتر. يدعم `start_date` و`end_date` و`status` و`transaction_type`، إضافة إلى معامل `lang` الاختياري بقيمة `ar` أو `en`.

### GET /api/reports/transactions.xlsx

ينزّل تقرير المعاملات والإحصائيات بصيغة Excel باللغة المختارة.

### GET /api/reports/transactions.pdf

ينزّل تقرير المعاملات والإحصائيات بصيغة PDF باللغة المختارة.

يتطلب الملخص والتصدير صلاحية `view_reports`.

---

## Real-time Notifications

### WebSocket /api/ws/notifications

يفتح المستخدم المصادق عليه اتصال WebSocket لاستقبال تغيّرات المعاملات فور حدوثها. بسبب قيود متصفح WebSocket، يُمرَّر access token في query parameter أثناء المصافحة:

```text
ws://localhost:8000/api/ws/notifications?token=<access-token>
```

في الإنتاج يُستخدم `wss://` تلقائيًا عبر نفس مضيف الواجهة. يرسل الخادم رسالة `connected` بعد نجاح الاتصال، ويدعم رسالة `ping` من العميل ويرد عليها بـ `pong` للحفاظ على الاتصال.

**رسالة تغيير معاملة:**

```json
{
  "id": "notification-uuid",
  "type": "transaction",
  "event": "created|updated|status_changed|deleted",
  "title": "تم تحديث معاملة",
  "message": "TXN-... — الحالة: approved",
  "transaction_id": "uuid",
  "transaction_no": "TXN-...",
  "status": "approved",
  "actor_username": "admin",
  "created_at": "2026-08-24T20:00:00+00:00"
}
```

يتم رفض الرموز المنتهية أو المبطلَة والحسابات غير النشطة برمز إغلاق WebSocket `1008`. التشغيل الافتراضي يستخدم عامل Backend واحدًا للحفاظ على مشاركة اتصالات WebSocket داخل العملية؛ عند استخدام عدة عمال أو عدة نسخ يجب إضافة broker مركزي مثل Redis للبث بين العمليات.

---

## RBAC

يطبق Backend الصلاحيات على كل endpoint، كما تمنع الواجهة فتح المسارات غير المسموح بها وتخفي روابط Sidebar التي لا يملك المستخدم صلاحيتها. الأدوار المدعومة هي `admin` و`supervisor` و`user` و`auditor`.

| الصلاحية | الأدوار المسموح لها |
|---|---|
| `view_dashboard` | admin, supervisor, user, auditor |
| `view_transactions` | admin, supervisor, user, auditor |
| `create_transaction` | admin, supervisor, user |
| `edit_transaction` | admin, supervisor |
| `delete_transaction` | admin |
| `view_reports` | admin, supervisor |
| `view_users` | admin, supervisor |
| `manage_users` | admin |
| `view_audit_logs` | admin, auditor |
| `manage_organizations` | admin, supervisor |
| `manage_settings` | admin |
| `use_devices` | admin, supervisor, user |

### User management

يدعم `GET /api/users` معاملات `role` و`status=active|inactive` للتصفية. يدعم `PUT /api/users/{id}` تعديل `full_name` و`role` و`password` و`status`. لا يمكن تعطيل المستخدم الحالي أو إزالة آخر مدير نظام نشط.

---

## Device integrations

لا تضيف تكاملات الأجهزة الحالية endpoints جديدة إلى Backend؛ تتم الكاميرا والباركود وOCR وNFC والطباعة من المتصفح بعد إذن المستخدم عبر `/devices`. يدعم قارئ USB الذي يعمل كلوحة مفاتيح إرسال الرمز ثم `Enter`، وتبقى نتيجة OCR نصًا قابلًا للتحرير ولا تُحفظ تلقائيًا.

يتطلب مسار الواجهة صلاحية `use_devices`. تحتاج الكاميرا إلى سياق آمن (`HTTPS` أو `localhost`)، بينما Web NFC اختياري وغير متاح في أغلب بيئات سطح المكتب وiOS. تستخدم الطباعة `window.print()` للطابعات المسجلة في نظام التشغيل. التحكم الخام بالطابعات الحرارية أو USB/Serial غير متاح مباشرة للمتصفح، ويجب تنفيذه لاحقًا عبر جسر محلي موثوق يستمع إلى `127.0.0.1` ويصادق كل طلب.

لخطوات الإعداد والتوافق والأمان راجع [DEVICE_INTEGRATION.md](DEVICE_INTEGRATION.md).

---

## Transactions

### GET /api/transactions

List transactions (requires auth).

**Query Parameters:**
| Param | Type | Description |
|-------|------|-------------|
| page | int | Page number (default: 1) |
| limit | int | Items per page (default: 20, max: 100) |
| status | string | Filter by status: draft/approved/rejected/archived/cancelled |
| search | string | Search in transaction number |

### POST /api/transactions

Create a new transaction.

**Request:**
```json
{
  "transaction_type": "Sample Receipt",
  "sender_organization_id": "uuid",
  "receiver_organization_id": "uuid",
  "sender_name": "مختبر بغداد",
  "receiver_name": "مختبر الكرخ",
  "authorization_no": "AUTH-001",
  "transaction_date": "2026-05-27",
  "items": [
    {
      "sample_type": "Serum",
      "total_count": 10,
      "valid_count": 8,
      "damaged_count": 1,
      "rejected_count": 1,
      "nonconforming_count": 0,
      "transport_condition": "Cooler box"
    }
  ]
}
```

### GET /api/transactions/{id}

Get transaction details.

### PUT /api/transactions/{id}

Update transaction.

### DELETE /api/transactions/{id}

Delete transaction (admin only).

---

## Legacy user administration API

The following endpoints belong to the earlier compatibility API. Current BLS authentication and authorization must be verified against the live OpenAPI specification.

### GET /api/users

List users (admin/supervisor).

### POST /api/users

Create user (admin only).

**Request:**
```json
{
  "username": "newuser",
  "full_name": "New User",
  "password": "Strong@Pass123",
  "role": "user"
}
```

### PUT /api/users/{id}

Update user.

### DELETE /api/users/{id}

Delete user.

---

## Organizations

### GET /api/organizations

List organizations.

### POST /api/organizations

Create organization (admin/supervisor).

### GET /api/organizations/{id}

Get organization details.

### PUT /api/organizations/{id}

Update organization.

### DELETE /api/organizations/{id}

Delete organization.

---

## Audit Logs

### GET /api/audit-logs

List audit logs (admin/auditor only).

**Query Parameters:**
| Param | Type | Description |
|-------|------|-------------|
| action_type | string | Filter by action type |

---

## Health

### GET /api/health

Health check endpoint (no auth required).

**Response:**
```json
{
  "status": "ok",
  "version": "1.0.0",
  "app_name": "نظام إدارة المعاملات المختبرية"
}
```
