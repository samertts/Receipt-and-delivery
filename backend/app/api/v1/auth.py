from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, Request, Response
from sqlalchemy.orm import Session

from app.api.container_deps import get_auth_service
from app.api.deps import get_current_user, require_permission, verify_csrf
from app.core.cookie_auth import (
    REFRESH_COOKIE,
    clear_session_cookies,
    is_browser_api_request,
    request_token,
    set_session_cookies,
)
from app.core.rbac import ROLE_PERMISSIONS, ROLES, permissions_for_role
from app.core.response_envelope import wrap_response
from app.db.session import get_db
from app.models.user import User
from app.models.user_mfa import UserMFA
from app.services.mfa_service import MFAService
from app.schemas.auth import (
    ChangePasswordRequest,
    LoginRequest,
    RefreshTokenRequest,
    TokenResponse,
    MFALoginVerifyRequest,
    MFAEnrollmentVerifyRequest,
    MFAEnrollmentStartRequest,
    MFARecoveryRotateRequest,
    MFAAdminRecoveryCreateRequest,
    MFAAdminRecoveryDecisionRequest,
    MFAAdminRecoveryNotificationOutcomeRequest,
)

router = APIRouter(prefix="/auth", tags=["المصادقة"])


def _auth_response(data: dict, request: Request, response: Response) -> dict:
    response.headers["Cache-Control"] = "no-store"
    response.headers["Pragma"] = "no-cache"
    response.headers["Referrer-Policy"] = "no-referrer"
    if data.get("mfa_required"):
        return data
    if is_browser_api_request(request):
        set_session_cookies(response, data, request)
        return {
            "authenticated": True,
            "mfa_enrollment_required": data.get("mfa_enrollment_required", False),
        }
    return TokenResponse(**data).model_dump()


@router.post("/login")
def login(
    payload: LoginRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
):
    svc = get_auth_service(db)
    data = svc.login(payload.username, payload.password, request=request)
    return wrap_response(
        data=_auth_response(data, request, response),
        message="تم تسجيل الدخول بنجاح",
    )


@router.post("/refresh")
def refresh_token(
    request: Request,
    response: Response,
    payload: RefreshTokenRequest | None = None,
    db: Session = Depends(get_db),
):
    verify_csrf(request)
    token = request_token(
        request,
        payload.refresh_token if payload else None,
        cookie_name=REFRESH_COOKIE,
    )
    if not token:
        from app.core.exceptions import UnauthorizedError

        raise UnauthorizedError("رمز التحديث غير موجود")
    svc = get_auth_service(db)
    data = svc.refresh_token(token, request=request)
    if is_browser_api_request(request):
        set_session_cookies(response, data, request)
        result = {"authenticated": True}
    else:
        result = TokenResponse(**data).model_dump()
    return wrap_response(data=result, message="تم تحديث رمز الدخول بنجاح")


@router.get("/me")
def current_user_profile(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return wrap_response(
        data={
            "id": str(current_user.id),
            "organization_id": str(current_user.organization_id) if current_user.organization_id else None,
            "username": current_user.username,
            "full_name": current_user.full_name,
            "role": current_user.role,
            "must_change_password": current_user.must_change_password,
            "mfa_enabled": bool(
                db.query(UserMFA).filter(UserMFA.user_id == str(current_user.id), UserMFA.enabled.is_(True)).first()
            ),
            "mfa_enrollment_required": current_user.role in {"admin", "supervisor"},
            "permissions": permissions_for_role(current_user.role),
            "roles": list(ROLES),
            "role_permissions": {role: list(perms) for role, perms in ROLE_PERMISSIONS.items()},
        },
        message="تم تحميل ملف المستخدم والصلاحيات بنجاح",
    )


@router.post("/logout")
def logout(
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    auth_header = request.headers.get("Authorization", "")
    bearer_token = auth_header[7:] if auth_header.lower().startswith("bearer ") else None
    token = request_token(request, bearer_token)
    svc = get_auth_service(db)
    svc.logout(token, current_user, request=request)
    if is_browser_api_request(request):
        clear_session_cookies(response)
    return wrap_response(data=None, message="تم تسجيل الخروج بنجاح")


@router.post("/change-password")
def change_password(
    payload: ChangePasswordRequest,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    auth_header = request.headers.get("Authorization", "")
    bearer_token = auth_header[7:] if auth_header.lower().startswith("bearer ") else None
    token = request_token(request, bearer_token)
    svc = get_auth_service(db)
    svc.change_password(
        payload.current_password,
        payload.new_password,
        current_user,
        token=token,
        request=request,
    )
    return wrap_response(data=None, message="تم تغيير كلمة المرور بنجاح")

@router.post("/mfa/verify-login")
def verify_mfa_login(
    payload: MFALoginVerifyRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
):
    svc = get_auth_service(db)
    data = svc.verify_mfa_login(
        payload.challenge_token,
        code=payload.code,
        recovery_code=payload.recovery_code,
        request=request,
    )
    return wrap_response(
        data=_auth_response(data, request, response),
        message="تم التحقق من المصادقة الثنائية وتسجيل الدخول",
    )


@router.get("/mfa/status")
def mfa_status(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    credential = (
        db.query(UserMFA)
        .filter(UserMFA.user_id == str(current_user.id))
        .first()
    )
    return wrap_response(
        data={
            "enabled": bool(credential and credential.enabled),
            "required": current_user.role in {"admin", "supervisor"},
        },
        message="حالة المصادقة الثنائية",
    )


@router.post("/mfa/enroll/start")
def start_mfa_enrollment(
    payload: MFAEnrollmentStartRequest,
    request: Request,
    response: Response,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if current_user.must_change_password:
        from app.core.exceptions import ForbiddenError
        raise ForbiddenError("يجب تغيير كلمة المرور قبل إعداد المصادقة الثنائية")
    from app.services.security import verify_password
    from app.core.exceptions import UnauthorizedError
    if not verify_password(payload.current_password, current_user.password_hash):
        from app.core.audit import log_audit
        log_audit(
            user_id=str(current_user.id),
            action_type="mfa_enrollment_reauth_failed",
            request=request,
            details="فشل إعادة التحقق من كلمة المرور قبل إعداد المصادقة الثنائية",
            db=db,
        )
        raise UnauthorizedError("كلمة المرور الحالية غير صحيحة")
    response.headers["Cache-Control"] = "no-store"
    response.headers["Pragma"] = "no-cache"
    response.headers["Referrer-Policy"] = "no-referrer"
    result = MFAService(db).start_enrollment(current_user)
    from app.core.audit import log_audit
    log_audit(
        user_id=str(current_user.id),
        action_type="mfa_enrollment_started",
        request=request,
        details="بدء إعداد المصادقة الثنائية بعد إعادة التحقق من كلمة المرور",
        db=db,
    )
    import base64
    from io import BytesIO
    import qrcode

    qr_buffer = BytesIO()
    qrcode.make(result["otpauth_uri"]).save(qr_buffer, format="PNG")
    result["qr_data_url"] = (
        "data:image/png;base64,"
        + base64.b64encode(qr_buffer.getvalue()).decode("ascii")
    )
    return wrap_response(
        data=result,
        message="امسح رمز QR في تطبيق المصادقة ثم أدخل الرمز للتحقق",
    )


@router.post("/mfa/enroll/verify")
def verify_mfa_enrollment(
    payload: MFAEnrollmentVerifyRequest,
    request: Request,
    response: Response,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if current_user.must_change_password:
        from app.core.exceptions import ForbiddenError
        raise ForbiddenError("يجب تغيير كلمة المرور قبل إعداد المصادقة الثنائية")
    codes = MFAService(db).verify_enrollment(current_user, payload.code)
    from app.services.security import create_access_token, create_refresh_token
    session_data = {
        "access_token": create_access_token(
            sub=current_user.username,
            role=current_user.role,
            token_version=current_user.token_version,
        ),
        "refresh_token": create_refresh_token(
            sub=current_user.username,
            token_version=current_user.token_version,
        ),
    }
    session_result = _auth_response(session_data, request, response)
    from app.core.audit import log_audit
    log_audit(
        user_id=str(current_user.id),
        action_type="mfa_enabled",
        details=f"تفعيل المصادقة الثنائية للمستخدم: {current_user.username}",
        db=db,
    )
    return wrap_response(
        data={"enabled": True, "recovery_codes": codes, "session": session_result},
        message="تم تفعيل المصادقة الثنائية. احفظ رموز الاسترداد؛ لن تُعرض مرة أخرى",
    )


@router.post("/mfa/recovery-codes/rotate")
def rotate_mfa_recovery_codes(
    payload: MFARecoveryRotateRequest,
    request: Request,
    response: Response,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    from app.services.security import verify_password, create_access_token, create_refresh_token
    from app.core.exceptions import UnauthorizedError

    if current_user.must_change_password:
        from app.core.exceptions import ForbiddenError
        raise ForbiddenError("يجب تغيير كلمة المرور قبل إدارة رموز الاسترداد")
    if not verify_password(payload.current_password, current_user.password_hash):
        from app.core.audit import log_audit
        log_audit(
            user_id=str(current_user.id),
            action_type="mfa_recovery_rotation_reauth_failed",
            request=request,
            details="فشل إعادة التحقق من كلمة المرور عند تدوير رموز الاسترداد",
            db=db,
        )
        raise UnauthorizedError("كلمة المرور الحالية غير صحيحة")

    codes = MFAService(db).rotate_recovery_codes(
        current_user, code=payload.code, recovery_code=payload.recovery_code
    )
    session_data = {
        "access_token": create_access_token(
            sub=current_user.username,
            role=current_user.role,
            token_version=current_user.token_version,
        ),
        "refresh_token": create_refresh_token(
            sub=current_user.username,
            token_version=current_user.token_version,
        ),
    }
    response.headers["Cache-Control"] = "no-store"
    response.headers["Pragma"] = "no-cache"
    response.headers["Referrer-Policy"] = "no-referrer"
    session_result = _auth_response(session_data, request, response)
    from app.core.audit import log_audit
    log_audit(
        user_id=str(current_user.id),
        action_type="mfa_recovery_codes_rotated",
        request=request,
        details="تم تدوير رموز الاسترداد وإبطال الرموز السابقة والجلسات القديمة",
        db=db,
    )
    return wrap_response(
        data={"recovery_codes": codes, "session": session_result},
        message="تم إنشاء رموز استرداد جديدة وإبطال الرموز السابقة؛ احفظها الآن",
    )


@router.post("/mfa/admin-recovery/requests", status_code=201)
def create_admin_mfa_recovery_request(
    payload: MFAAdminRecoveryCreateRequest,
    request: Request,
    response: Response,
    current_user: User = Depends(require_permission("manage_mfa_recovery")),
    db: Session = Depends(get_db),
):
    verify_csrf(request)
    response.headers["Cache-Control"] = "no-store"
    response.headers["Pragma"] = "no-cache"
    from app.services.mfa_admin_recovery_service import MFAAdminRecoveryService

    row = MFAAdminRecoveryService(db).create_request(
        requester_id=str(current_user.id),
        target_user_id=str(payload.target_user_id),
        current_password=payload.current_password,
        code=payload.code,
        recovery_code=payload.recovery_code,
        reason=payload.reason,
        ticket_reference=payload.ticket_reference,
        request=request,
    )
    return wrap_response(
        data={
            "id": str(row.id),
            "status": row.status,
            "created_at": row.created_at,
            "expires_at": row.expires_at,
        },
        message="تم تسجيل طلب استرداد المصادقة؛ ينتظر موافقة مدير نظام مستقل",
    )


@router.get("/mfa/admin-recovery/requests")
def list_admin_mfa_recovery_requests(
    response: Response,
    status: str | None = None,
    current_user: User = Depends(require_permission("manage_mfa_recovery")),
    db: Session = Depends(get_db),
):
    response.headers["Cache-Control"] = "no-store"
    response.headers["Pragma"] = "no-cache"
    from app.services.mfa_admin_recovery_service import MFAAdminRecoveryService

    rows = MFAAdminRecoveryService(db).list_requests(status=status)
    return wrap_response(data=rows, message="طلبات استرداد المصادقة الإدارية")


@router.post("/mfa/admin-recovery/requests/{request_id}/approve")
def approve_admin_mfa_recovery_request(
    request_id: UUID,
    payload: MFAAdminRecoveryDecisionRequest,
    request: Request,
    response: Response,
    current_user: User = Depends(require_permission("manage_mfa_recovery")),
    db: Session = Depends(get_db),
):
    verify_csrf(request)
    response.headers["Cache-Control"] = "no-store"
    response.headers["Pragma"] = "no-cache"
    from app.services.mfa_admin_recovery_service import MFAAdminRecoveryService

    row = MFAAdminRecoveryService(db).approve(
        request_id=str(request_id),
        approver_id=str(current_user.id),
        current_password=payload.current_password,
        code=payload.code,
        recovery_code=payload.recovery_code,
        request=request,
    )
    return wrap_response(
        data={
            "id": str(row.id),
            "status": row.status,
            "target_user_id": str(row.target_user_id),
            "target_must_reenroll_mfa": True,
            "notification_status": row.notification_status,
        },
        message="تم اعتماد الاسترداد وإبطال عامل المصادقة والجلسات السابقة؛ يجب على المستخدم إعادة التسجيل",
    )


@router.post("/mfa/admin-recovery/requests/{request_id}/reject")
def reject_admin_mfa_recovery_request(
    request_id: UUID,
    payload: MFAAdminRecoveryDecisionRequest,
    request: Request,
    response: Response,
    current_user: User = Depends(require_permission("manage_mfa_recovery")),
    db: Session = Depends(get_db),
):
    verify_csrf(request)
    response.headers["Cache-Control"] = "no-store"
    response.headers["Pragma"] = "no-cache"
    from app.services.mfa_admin_recovery_service import MFAAdminRecoveryService

    row = MFAAdminRecoveryService(db).reject(
        request_id=str(request_id),
        approver_id=str(current_user.id),
        current_password=payload.current_password,
        code=payload.code,
        recovery_code=payload.recovery_code,
        decision_reason=payload.decision_reason,
        request=request,
    )
    return wrap_response(
        data={"id": str(row.id), "status": row.status},
        message="تم رفض طلب استرداد المصادقة",
    )


@router.post("/mfa/admin-recovery/requests/{request_id}/notification-outcome")
def record_admin_mfa_recovery_notification_outcome(
    request_id: UUID,
    payload: MFAAdminRecoveryNotificationOutcomeRequest,
    request: Request,
    response: Response,
    current_user: User = Depends(require_permission("manage_mfa_recovery")),
    db: Session = Depends(get_db),
):
    verify_csrf(request)
    response.headers["Cache-Control"] = "no-store"
    response.headers["Pragma"] = "no-cache"
    from app.services.mfa_admin_recovery_service import MFAAdminRecoveryService

    row = MFAAdminRecoveryService(db).record_notification_outcome(
        request_id=str(request_id),
        actor_id=str(current_user.id),
        current_password=payload.current_password,
        code=payload.code,
        recovery_code=payload.recovery_code,
        outcome=payload.outcome,
        note=payload.note,
        request=request,
    )
    return wrap_response(
        data={
            "id": str(row.id),
            "notification_status": row.notification_status,
            "notification_attempts": row.notification_attempts,
        },
        message="تم تسجيل نتيجة إبلاغ المستخدم",
    )
