# Session revocation and organization access
# إبطال الجلسات ونطاق الوصول المؤسسي

## Browser clients | عملاء المتصفح

The browser API uses the HttpOnly `lab_refresh_token` cookie. The client must retain the CSRF cookie and send its value in the `X-CSRF-Token` header for state-changing requests.

تستخدم واجهات المتصفح ملف الارتباط المحمي `lab_refresh_token`. يجب إرسال قيمة ملف CSRF في الترويسة `X-CSRF-Token` عند تنفيذ الطلبات التي تغيّر الحالة.

- `POST /api/auth/logout`: revokes the current access token and refresh token, then clears session cookies.
- `POST /api/auth/change-password`: verifies the current password, changes it, revokes the current access token and refresh token.

## Bearer clients | عملاء Bearer

Bearer clients must send the current refresh token in the JSON body. The token must be signed by this service, have type `refresh`, and belong to the authenticated username.

يجب على تطبيقات Bearer إرسال رمز التحديث الحالي ضمن جسم JSON. يجب أن يكون الرمز موقعاً من الخدمة ونوعه `refresh` وأن يعود إلى اسم المستخدم المصادق عليه.

Logout request:

```json
{
  "refresh_token": "<current-refresh-token>"
}
```

Change-password request:

```json
{
  "current_password": "<current-password>",
  "new_password": "<new-password>",
  "refresh_token": "<current-refresh-token>"
}
```

Requests without a valid current-session refresh token are rejected; revoking only the access token would leave the session renewable.

تُرفض الطلبات التي لا تتضمن رمز تحديث صالحاً للجلسة الحالية؛ لأن إبطال رمز الوصول وحده يترك الجلسة قابلة للتجديد.

## Organization lifecycle | دورة حياة المؤسسة

Non-admin users must be assigned to an active organization. Deactivating the assigned organization blocks operational data access. Supervisor and auditor scopes include only active descendants.

يجب ربط المستخدم غير الإداري بمؤسسة فعالة. يؤدي تعطيل المؤسسة المرتبط بها الحساب إلى منع الوصول التشغيلي للبيانات. ويشمل نطاق المشرف والمدقق المؤسسات التابعة الفعالة فقط.

## Explicit limitations | حدود معلنة

- Password change and logout revoke the current session only. Other sessions on other devices remain valid; account-wide revocation requires a session registry or token-version mechanism.
- The `sync_data` permission remains disabled for every role. Do not enable synchronization until device enrollment, device ownership, organization-scoped persistence, replay protection, and offline conflict handling are implemented and tested.
- Organization access checks do not replace institutional approval, MFA, field validation, backup/restore validation, or disaster-recovery exercises.

- تغيير كلمة المرور وتسجيل الخروج يبطلان الجلسة الحالية فقط. تبقى الجلسات الأخرى على الأجهزة الأخرى صالحة؛ ويتطلب الإبطال الشامل لجميع الجلسات سجل جلسات أو آلية إصدار رموز.
- تبقى صلاحية `sync_data` معطلة لجميع الأدوار. لا تُفعّل المزامنة قبل تنفيذ تسجيل الأجهزة وربط ملكيتها بالمؤسسة وحفظ البيانات ضمن نطاق المؤسسة والحماية من إعادة الإرسال ومعالجة تعارضات العمل دون اتصال واختبارها.
- لا تغني ضوابط نطاق المؤسسة عن الموافقات المؤسسية أو MFA أو التحقق الميداني أو اختبار النسخ الاحتياطي والاستعادة أو تمارين التعافي من الكوارث.
