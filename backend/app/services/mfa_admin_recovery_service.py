"""Two-person administrative MFA recovery with re-authentication and audit."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any

from sqlalchemy.orm import Session, aliased
from cryptography.exceptions import InvalidTag

from app.core.audit import log_audit
from app.core.exceptions import (
    ConflictError,
    ForbiddenError,
    NotFoundError,
    UnauthorizedError,
    ValidationError,
)
from app.models.user import User
from app.models.user_mfa import (
    MFAAdminRecoveryRequest,
    MFAChallenge,
    MFARecoveryCode,
    UserMFA,
)
from app.services.mfa_crypto import (
    decrypt_totp_secret,
    matching_totp_step,
    verify_recovery_code,
)
from app.services.security import verify_password


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _aware(value: datetime) -> datetime:
    return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value


def _iso(value: datetime | None) -> str | None:
    return _aware(value).isoformat() if value is not None else None


class MFAAdminRecoveryService:
    """Request/approve/reject a high-risk MFA reset with three distinct people."""

    REQUEST_TTL = timedelta(minutes=30)
    MAX_REAUTH_FAILURES = 5
    LOCKOUT_TTL = timedelta(minutes=15)
    PRIVILEGED_TARGET_ROLES = {"admin", "supervisor"}

    def __init__(self, db: Session) -> None:
        self.db = db

    def _lock_users(self, user_ids: set[str]) -> dict[str, User]:
        rows = (
            self.db.query(User)
            .filter(User.id.in_(user_ids))
            .order_by(User.id)
            .with_for_update()
            .all()
        )
        return {str(row.id): row for row in rows}

    @staticmethod
    def _require_active_admin(user: User | None) -> User:
        if user is None or user.status != "active" or user.role != "admin":
            raise ForbiddenError("يتطلب هذا الإجراء حساب مدير نظام فعالاً")
        return user

    def _reauthenticate_admin(
        self,
        user: User,
        *,
        current_password: str,
        code: str | None,
        recovery_code: str | None,
        request: Any = None,
    ) -> None:
        if bool(code) == bool(recovery_code):
            raise ValidationError("أدخل رمز المصادقة أو رمز استرداد واحداً فقط")

        credential = (
            self.db.query(UserMFA)
            .filter(UserMFA.user_id == str(user.id))
            .with_for_update()
            .first()
        )
        if credential is None or not credential.enabled or not credential.secret_encrypted:
            raise ForbiddenError("يجب تفعيل المصادقة الثنائية قبل تنفيذ الاسترداد الإداري")

        now = _utcnow()
        if credential.login_locked_until and _aware(credential.login_locked_until) > now:
            raise UnauthorizedError("تم إيقاف محاولات المصادقة لهذا الحساب مؤقتاً؛ حاول لاحقاً")

        password_valid = False
        try:
            password_valid = verify_password(current_password, user.password_hash)
        except (ValueError, TypeError):
            password_valid = False

        factor_valid = False
        matched_step: int | None = None
        matched_recovery: MFARecoveryCode | None = None

        if password_valid and code:
            try:
                secret = decrypt_totp_secret(credential.secret_encrypted)
                matched_step = matching_totp_step(secret, code)
            except (InvalidTag, ValueError, RuntimeError, TypeError):
                matched_step = None
            factor_valid = (
                matched_step is not None
                and (
                    credential.last_totp_step is None
                    or matched_step > credential.last_totp_step
                )
            )
        elif password_valid and recovery_code:
            recovery_rows = (
                self.db.query(MFARecoveryCode)
                .filter(
                    MFARecoveryCode.user_id == str(user.id),
                    MFARecoveryCode.used_at.is_(None),
                )
                .order_by(MFARecoveryCode.created_at, MFARecoveryCode.id)
                .with_for_update()
                .all()
            )
            for row in recovery_rows:
                if verify_recovery_code(recovery_code, row.code_hash):
                    matched_recovery = row
                    factor_valid = True
                    break

        if not password_valid or not factor_valid:
            credential.login_failed_attempts += 1
            if credential.login_failed_attempts >= self.MAX_REAUTH_FAILURES:
                credential.login_locked_until = now + self.LOCKOUT_TTL
            log_audit(
                user_id=str(user.id),
                action_type="mfa_admin_recovery_reauthentication_failed",
                request=request,
                details="فشل إعادة التحقق قبل إجراء استرداد MFA الإداري؛ لم يتم تنفيذ أي تغيير.",
                db=self.db,
            )
            raise UnauthorizedError("تعذر إعادة التحقق من هوية مدير النظام")

        if matched_step is not None:
            credential.last_totp_step = matched_step
        if matched_recovery is not None:
            matched_recovery.used_at = now
        credential.login_failed_attempts = 0
        credential.login_locked_until = None

    def _expire_request(self, row: MFAAdminRecoveryRequest, request: Any = None) -> None:
        now = _utcnow()
        row.status = "expired"
        row.notification_status = "not_required"
        row.decided_at = now
        log_audit(
            user_id="system",
            action_type="mfa_admin_recovery_expired",
            request=request,
            details=f"انتهت صلاحية طلب استرداد MFA الإداري؛ request_id={row.id}",
            db=self.db,
        )

    def create_request(
        self,
        *,
        requester_id: str,
        target_user_id: str,
        current_password: str,
        code: str | None,
        recovery_code: str | None,
        reason: str,
        ticket_reference: str = "",
        request: Any = None,
    ) -> MFAAdminRecoveryRequest:
        if not reason or len(reason.strip()) < 10:
            raise ValidationError("سبب الاسترداد إلزامي ويجب ألا يقل عن 10 أحرف")
        if len(reason) > 500 or len(ticket_reference) > 120:
            raise ValidationError("تجاوزت بيانات الطلب الحد المسموح")
        if requester_id == target_user_id:
            raise ValidationError("لا يجوز لمدير النظام طلب استرداد حسابه بنفسه")

        users = self._lock_users({requester_id, target_user_id})
        requester = self._require_active_admin(users.get(requester_id))
        target = users.get(target_user_id)
        if target is None:
            raise NotFoundError("الحساب المستهدف غير موجود")
        if target.status != "active" or target.role not in self.PRIVILEGED_TARGET_ROLES:
            raise ConflictError("الاسترداد الإداري متاح فقط لحساب إداري فعال")
        target_credential = (
            self.db.query(UserMFA)
            .filter(
                UserMFA.user_id == target_user_id,
                UserMFA.enabled.is_(True),
                UserMFA.secret_encrypted.is_not(None),
            )
            .with_for_update()
            .first()
        )
        if target_credential is None:
            raise ConflictError("الحساب المستهدف لا يملك عاملاً ثنائياً مفعلاً؛ لا يحتاج إلى إعادة ضبط")

        pending_rows = (
            self.db.query(MFAAdminRecoveryRequest)
            .filter(
                MFAAdminRecoveryRequest.target_user_id == target_user_id,
                MFAAdminRecoveryRequest.status == "pending",
            )
            .order_by(MFAAdminRecoveryRequest.created_at)
            .with_for_update()
            .all()
        )
        now = _utcnow()
        expired_request_ids: list[str] = []
        for old_request in pending_rows:
            if _aware(old_request.expires_at) <= now:
                old_request.status = "expired"
                old_request.notification_status = "not_required"
                old_request.decided_at = now
                expired_request_ids.append(str(old_request.id))
            else:
                raise ConflictError("يوجد طلب استرداد فعال لهذا الحساب بالفعل")

        self._reauthenticate_admin(
            requester,
            current_password=current_password,
            code=code,
            recovery_code=recovery_code,
            request=request,
        )
        row = MFAAdminRecoveryRequest(
            requester_user_id=requester_id,
            target_user_id=target_user_id,
            reason=reason.strip(),
            ticket_reference=ticket_reference.strip(),
            status="pending",
            expires_at=now + self.REQUEST_TTL,
            notification_status="pending",
        )
        self.db.add(row)
        self.db.flush()
        for expired_request_id in expired_request_ids:
            log_audit(
                user_id="system",
                action_type="mfa_admin_recovery_expired",
                request=request,
                details=f"انتهت صلاحية طلب استرداد MFA الإداري؛ request_id={expired_request_id}",
                db=self.db,
            )
        log_audit(
            user_id=requester_id,
            action_type="mfa_admin_recovery_requested",
            request=request,
            details=(
                f"طلب استرداد MFA؛ request_id={row.id}; target_user_id={target_user_id}; "
                "التفاصيل المبررة محفوظة في سجل الطلب المرتبط بالمعرف."
            ),
            db=self.db,
        )
        return row

    def _locked_request_context(
        self, request_id: str, actor_id: str, request: Any = None
    ) -> tuple[MFAAdminRecoveryRequest, User | None, User | None, User]:
        snapshot = (
            self.db.query(MFAAdminRecoveryRequest)
            .filter(MFAAdminRecoveryRequest.id == request_id)
            .first()
        )
        if snapshot is None:
            raise NotFoundError("طلب الاسترداد غير موجود")

        ids = {
            str(snapshot.requester_user_id),
            str(snapshot.target_user_id),
            actor_id,
        }
        users = self._lock_users(ids)
        row = (
            self.db.query(MFAAdminRecoveryRequest)
            .filter(MFAAdminRecoveryRequest.id == request_id)
            .with_for_update()
            .first()
        )
        if row is None:
            raise NotFoundError("طلب الاسترداد غير موجود")
        requester = users.get(str(row.requester_user_id))
        target = users.get(str(row.target_user_id))
        actor = users.get(actor_id)
        return row, requester, target, self._require_active_admin(actor)

    def _require_pending(
        self, row: MFAAdminRecoveryRequest, request: Any = None
    ) -> None:
        if row.status != "pending":
            raise ConflictError("طلب الاسترداد ليس قيد الانتظار")
        if _aware(row.expires_at) <= _utcnow():
            self._expire_request(row, request)
            raise ConflictError("انتهت صلاحية طلب الاسترداد؛ أنشئ طلباً جديداً")

    @staticmethod
    def _require_distinct_people(
        requester: User | None, target: User | None, approver: User
    ) -> tuple[User, User]:
        if requester is None or requester.status != "active" or requester.role != "admin":
            raise ConflictError("لم يعد مقدم الطلب مدير نظام فعالاً")
        if target is None or target.status != "active" or target.role not in {"admin", "supervisor"}:
            raise ConflictError("الحساب المستهدف لم يعد حساباً إدارياً فعالاً")
        ids = {str(requester.id), str(target.id), str(approver.id)}
        if len(ids) != 3:
            raise ForbiddenError("يجب أن يكون مقدم الطلب والمستهدف والموافق ثلاثة أشخاص مختلفين")
        return requester, target

    def approve(
        self,
        *,
        request_id: str,
        approver_id: str,
        current_password: str,
        code: str | None,
        recovery_code: str | None,
        request: Any = None,
    ) -> MFAAdminRecoveryRequest:
        row, requester, target, approver = self._locked_request_context(
            request_id, approver_id, request
        )
        self._require_pending(row, request)
        requester, target = self._require_distinct_people(requester, target, approver)
        requester_credential = (
            self.db.query(UserMFA)
            .filter(
                UserMFA.user_id == str(requester.id),
                UserMFA.enabled.is_(True),
                UserMFA.secret_encrypted.is_not(None),
            )
            .with_for_update()
            .first()
        )
        if requester_credential is None or not requester_credential.secret_encrypted:
            raise ConflictError("لم تعد مصادقة مقدم الطلب مفعلة؛ يجب إنشاء طلب جديد من مدير مفعل")
        self._reauthenticate_admin(
            approver,
            current_password=current_password,
            code=code,
            recovery_code=recovery_code,
            request=request,
        )

        target_credential = (
            self.db.query(UserMFA)
            .filter(UserMFA.user_id == str(target.id))
            .with_for_update()
            .first()
        )
        if target_credential is None or not target_credential.enabled:
            raise ConflictError("عامل المصادقة للمستخدم المستهدف غير مفعّل؛ أُوقف تنفيذ الطلب")

        now = _utcnow()
        target_credential.secret_encrypted = None
        target_credential.enabled = False
        target_credential.last_totp_step = None
        target_credential.enrollment_attempts = 0
        target_credential.enrollment_locked_until = None
        target_credential.pending_enrollment_expires_at = None
        target_credential.login_failed_attempts = 0
        target_credential.login_locked_until = None

        self.db.query(MFARecoveryCode).filter(
            MFARecoveryCode.user_id == str(target.id)
        ).delete(synchronize_session=False)
        self.db.query(MFAChallenge).filter(
            MFAChallenge.user_id == str(target.id),
            MFAChallenge.consumed_at.is_(None),
        ).update(
            {MFAChallenge.consumed_at: now},
            synchronize_session=False,
        )
        target.token_version += 1

        row.status = "approved"
        row.approver_user_id = approver_id
        row.decided_at = now
        row.notification_status = "manual_required"
        row.decision_reason = "تتطلب إبلاغ المستخدم عبر قناة معتمدة وتسجيل نتيجة الإبلاغ."
        log_audit(
            user_id=approver_id,
            action_type="mfa_admin_recovery_approved",
            request=request,
            details=(
                f"اعتماد وإعادة ضبط MFA؛ request_id={row.id}; target_user_id={target.id}; "
                f"requester_user_id={requester.id}; notification=manual_required"
            ),
            db=self.db,
        )
        return row

    def reject(
        self,
        *,
        request_id: str,
        approver_id: str,
        current_password: str,
        code: str | None,
        recovery_code: str | None,
        decision_reason: str,
        request: Any = None,
    ) -> MFAAdminRecoveryRequest:
        if not decision_reason or len(decision_reason.strip()) < 10:
            raise ValidationError("سبب رفض الطلب إلزامي ويجب ألا يقل عن 10 أحرف")
        row, requester, target, approver = self._locked_request_context(
            request_id, approver_id, request
        )
        self._require_pending(row, request)
        requester, target = self._require_distinct_people(requester, target, approver)
        self._reauthenticate_admin(
            approver,
            current_password=current_password,
            code=code,
            recovery_code=recovery_code,
            request=request,
        )
        row.status = "rejected"
        row.notification_status = "not_required"
        row.approver_user_id = approver_id
        row.decided_at = _utcnow()
        row.decision_reason = decision_reason.strip()
        log_audit(
            user_id=approver_id,
            action_type="mfa_admin_recovery_rejected",
            request=request,
            details=(
                f"رفض طلب استرداد MFA؛ request_id={row.id}; target_user_id={target.id}; "
                f"requester_user_id={requester.id}; التفاصيل محفوظة في سجل الطلب."
            ),
            db=self.db,
        )
        return row

    def record_notification_outcome(
        self,
        *,
        request_id: str,
        actor_id: str,
        current_password: str,
        code: str | None,
        recovery_code: str | None,
        outcome: str,
        note: str,
        request: Any = None,
    ) -> MFAAdminRecoveryRequest:
        if outcome not in {"delivered", "failed"}:
            raise ValidationError("نتيجة الإبلاغ يجب أن تكون delivered أو failed")
        if not note or len(note.strip()) < 10:
            raise ValidationError("ملاحظة نتيجة الإبلاغ إلزامية ويجب ألا تقل عن 10 أحرف")
        row, requester, target, actor = self._locked_request_context(
            request_id, actor_id, request
        )
        if row.status != "approved":
            raise ConflictError("لا يمكن تسجيل الإبلاغ قبل اعتماد طلب الاسترداد")
        if row.notification_status == "delivered":
            raise ConflictError("تم تسجيل نجاح الإبلاغ لهذا الطلب بالفعل")
        if target is None:
            raise NotFoundError("الحساب المستهدف غير موجود")
        if str(target.id) == actor_id:
            raise ForbiddenError("لا يجوز للحساب المستهدف تسجيل إبلاغ نفسه")
        self._reauthenticate_admin(
            actor,
            current_password=current_password,
            code=code,
            recovery_code=recovery_code,
            request=request,
        )
        row.notification_attempts += 1
        row.notification_status = outcome
        row.notification_outcome_at = _utcnow()
        row.notification_outcome_by_user_id = actor_id
        row.notification_outcome_note = note.strip()
        log_audit(
            user_id=actor_id,
            action_type="mfa_admin_recovery_notification_outcome",
            request=request,
            details=(
                f"نتيجة الإبلاغ عن إعادة ضبط MFA؛ request_id={row.id}; "
                f"target_user_id={target.id}; outcome={outcome}; "
                f"attempt={row.notification_attempts}; التفاصيل محفوظة في سجل الطلب."
            ),
            db=self.db,
        )
        return row

    def list_requests(
        self, *, status: str | None = None, limit: int = 100
    ) -> list[dict[str, Any]]:
        allowed_statuses = {"pending", "approved", "rejected", "expired"}
        if status is not None and status not in allowed_statuses:
            raise ValidationError("حالة طلب الاسترداد غير صحيحة")
        requester = aliased(User)
        target = aliased(User)
        approver = aliased(User)
        query = (
            self.db.query(
                MFAAdminRecoveryRequest,
                requester.username,
                target.username,
                approver.username,
            )
            .join(requester, requester.id == MFAAdminRecoveryRequest.requester_user_id)
            .join(target, target.id == MFAAdminRecoveryRequest.target_user_id)
            .outerjoin(approver, approver.id == MFAAdminRecoveryRequest.approver_user_id)
        )
        if status:
            query = query.filter(MFAAdminRecoveryRequest.status == status)
        rows = (
            query.order_by(MFAAdminRecoveryRequest.created_at.desc())
            .limit(max(1, min(limit, 100)))
            .all()
        )
        result: list[dict[str, Any]] = []
        for row, requester_name, target_name, approver_name in rows:
            result.append(
                {
                    "id": str(row.id),
                    "requester_user_id": str(row.requester_user_id),
                    "requester_username": requester_name,
                    "target_user_id": str(row.target_user_id),
                    "target_username": target_name,
                    "approver_user_id": str(row.approver_user_id) if row.approver_user_id else None,
                    "approver_username": approver_name,
                    "reason": row.reason,
                    "ticket_reference": row.ticket_reference,
                    "status": row.status,
                    "created_at": _iso(row.created_at),
                    "expires_at": _iso(row.expires_at),
                    "decided_at": _iso(row.decided_at),
                    "decision_reason": row.decision_reason,
                    "notification_status": row.notification_status,
                    "notification_attempts": row.notification_attempts,
                    "notification_outcome_at": _iso(row.notification_outcome_at),
                    "notification_outcome_by_user_id": (
                        str(row.notification_outcome_by_user_id)
                        if row.notification_outcome_by_user_id
                        else None
                    ),
                    "notification_outcome_note": row.notification_outcome_note,
                }
            )
        return result
