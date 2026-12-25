"""Persistent TOTP MFA lifecycle with one-time challenges and recovery codes."""
from __future__ import annotations

import hashlib
import secrets
from datetime import datetime, timedelta, timezone
from urllib.parse import quote

from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError, UnauthorizedError, ValidationError
from app.models.user import User
from app.models.user_mfa import MFAChallenge, MFARecoveryCode, UserMFA
from app.services.mfa_crypto import (
    decrypt_totp_secret,
    encrypt_totp_secret,
    generate_recovery_codes,
    generate_totp_secret,
    hash_recovery_code,
    matching_totp_step,
    verify_recovery_code,
)


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _aware(value: datetime) -> datetime:
    return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value


class MFAService:
    CHALLENGE_TTL = timedelta(minutes=5)
    MAX_CHALLENGE_ATTEMPTS = 5

    def __init__(self, db: Session) -> None:
        self.db = db

    @staticmethod
    def is_mandatory_role(user: User) -> bool:
        return user.role in {"admin", "supervisor"}

    def create_login_challenge(self, user: User) -> str:
        now = _utcnow()
        credential = (
            self.db.query(UserMFA)
            .filter(UserMFA.user_id == str(user.id))
            .with_for_update()
            .first()
        )
        if credential and credential.login_locked_until:
            if _aware(credential.login_locked_until) > now:
                raise UnauthorizedError("تم إيقاف محاولات المصادقة لهذا الحساب مؤقتاً؛ حاول لاحقاً")
            credential.login_locked_until = None
            credential.login_failed_attempts = 0
            self.db.commit()
        self.db.query(MFAChallenge).filter(
            MFAChallenge.expires_at < now - timedelta(days=1)
        ).delete(synchronize_session=False)
        raw_token = secrets.token_urlsafe(32)
        challenge = MFAChallenge(
            user_id=str(user.id),
            token_hash=hashlib.sha256(raw_token.encode("utf-8")).hexdigest(),
            expires_at=now + self.CHALLENGE_TTL,
            token_version=user.token_version,
            attempts=0,
        )
        self.db.add(challenge)
        self.db.commit()
        return raw_token

    def verify_login_challenge(
        self, raw_token: str, code: str | None = None, recovery_code: str | None = None
    ) -> User:
        if bool(code) == bool(recovery_code):
            raise ValidationError("أدخل رمز المصادقة أو رمز استرداد واحداً فقط")
        token_hash = hashlib.sha256(raw_token.encode("utf-8")).hexdigest()
        challenge = (
            self.db.query(MFAChallenge)
            .filter(MFAChallenge.token_hash == token_hash)
            .with_for_update()
            .first()
        )
        now = _utcnow()
        if (
            challenge is None
            or challenge.consumed_at is not None
            or _aware(challenge.expires_at) <= now
            or challenge.attempts >= self.MAX_CHALLENGE_ATTEMPTS
        ):
            raise UnauthorizedError("تحدي المصادقة غير صالح أو منتهي الصلاحية")

        user = self.db.query(User).filter(User.id == challenge.user_id).first()
        if user is None or user.status != "active" or user.token_version != challenge.token_version:
            challenge.consumed_at = now
            self.db.commit()
            raise UnauthorizedError("تم إبطال تحدي المصادقة بسبب تغير حالة الحساب")
        credential = (
            self.db.query(UserMFA)
            .filter(UserMFA.user_id == challenge.user_id)
            .with_for_update()
            .first()
        )
        valid = False
        if credential and credential.login_locked_until and _aware(credential.login_locked_until) > now:
            raise UnauthorizedError("تم إيقاف محاولات المصادقة لهذا الحساب مؤقتاً؛ حاول لاحقاً")
        if credential and credential.enabled and credential.secret_encrypted:
            if code:
                try:
                    secret = decrypt_totp_secret(credential.secret_encrypted)
                except (ValueError, RuntimeError):
                    secret = ""
                matched_step = matching_totp_step(secret, code) if secret else None
                if matched_step is not None and (
                    credential.last_totp_step is None
                    or matched_step > credential.last_totp_step
                ):
                    credential.last_totp_step = matched_step
                    valid = True
            else:
                recovery = (
                    self.db.query(MFARecoveryCode)
                    .filter(
                        MFARecoveryCode.user_id == challenge.user_id,
                        MFARecoveryCode.used_at.is_(None),
                    )
                    .with_for_update()
                    .all()
                )
                for item in recovery:
                    if verify_recovery_code(recovery_code or "", item.code_hash):
                        item.used_at = now
                        valid = True
                        break

        if not valid:
            challenge.attempts += 1
            if credential:
                credential.login_failed_attempts += 1
                if credential.login_failed_attempts >= self.MAX_CHALLENGE_ATTEMPTS:
                    credential.login_locked_until = now + timedelta(minutes=15)
            if challenge.attempts >= self.MAX_CHALLENGE_ATTEMPTS:
                challenge.consumed_at = now
            self.db.commit()
            raise UnauthorizedError("رمز المصادقة غير صحيح")

        if credential:
            credential.login_failed_attempts = 0
            credential.login_locked_until = None
        challenge.consumed_at = now
        self.db.commit()
        if user is None:
            raise UnauthorizedError("المستخدم غير موجود")
        return user

    def rotate_recovery_codes(
        self, user: User, code: str | None = None, recovery_code: str | None = None
    ) -> list[str]:
        if bool(code) == bool(recovery_code):
            raise ValidationError("أدخل رمز المصادقة أو رمز استرداد واحداً فقط")
        credential = (
            self.db.query(UserMFA)
            .filter(UserMFA.user_id == str(user.id))
            .with_for_update()
            .first()
        )
        if credential is None or not credential.enabled or not credential.secret_encrypted:
            raise ConflictError("المصادقة الثنائية غير مفعّلة لهذا الحساب")
        now = _utcnow()
        if code:
            try:
                secret = decrypt_totp_secret(credential.secret_encrypted)
            except (ValueError, RuntimeError) as exc:
                raise UnauthorizedError("تعذر التحقق من سر المصادقة") from exc
            matched_step = matching_totp_step(secret, code)
            if matched_step is None or (
                credential.last_totp_step is not None
                and matched_step <= credential.last_totp_step
            ):
                raise UnauthorizedError("رمز المصادقة غير صحيح أو سبق استخدامه")
            credential.last_totp_step = matched_step
        else:
            recovery_rows = (
                self.db.query(MFARecoveryCode)
                .filter(
                    MFARecoveryCode.user_id == str(user.id),
                    MFARecoveryCode.used_at.is_(None),
                )
                .with_for_update()
                .all()
            )
            matched = next(
                (row for row in recovery_rows if verify_recovery_code(recovery_code or "", row.code_hash)),
                None,
            )
            if matched is None:
                raise UnauthorizedError("رمز الاسترداد غير صحيح أو سبق استخدامه")
            matched.used_at = now

        codes = generate_recovery_codes()
        self.db.query(MFARecoveryCode).filter(
            MFARecoveryCode.user_id == str(user.id)
        ).delete(synchronize_session=False)
        for recovery in codes:
            self.db.add(
                MFARecoveryCode(
                    user_id=str(user.id),
                    code_hash=hash_recovery_code(recovery),
                )
            )
        user.token_version += 1
        self.db.commit()
        return codes

    def start_enrollment(self, user: User) -> dict[str, str]:
        credential = (
            self.db.query(UserMFA)
            .filter(UserMFA.user_id == str(user.id))
            .with_for_update()
            .first()
        )
        if credential and credential.enabled:
            raise ConflictError("المصادقة الثنائية مفعّلة بالفعل")
        now = _utcnow()
        secret = generate_totp_secret()
        if credential is None:
            credential = UserMFA(user_id=str(user.id))
            self.db.add(credential)
        credential.secret_encrypted = encrypt_totp_secret(secret)
        credential.enabled = False
        credential.last_totp_step = None
        credential.enrollment_attempts = 0
        credential.enrollment_locked_until = None
        credential.pending_enrollment_expires_at = now + timedelta(minutes=10)
        self.db.query(MFARecoveryCode).filter(
            MFARecoveryCode.user_id == str(user.id)
        ).delete(synchronize_session=False)
        self.db.commit()
        label = quote(f"BLS-Track:{user.username}", safe="")
        issuer = quote("BLS-Track", safe="")
        uri = (
            f"otpauth://totp/{label}?secret={secret}&issuer={issuer}"
            "&algorithm=SHA1&digits=6&period=30"
        )
        return {"secret": secret, "otpauth_uri": uri}

    def verify_enrollment(self, user: User, code: str) -> list[str]:
        credential = (
            self.db.query(UserMFA)
            .filter(UserMFA.user_id == str(user.id))
            .with_for_update()
            .first()
        )
        if credential is None or credential.enabled or not credential.secret_encrypted:
            raise ConflictError("ابدأ إعداد المصادقة الثنائية أولاً")
        now = _utcnow()
        if (
            credential.pending_enrollment_expires_at is None
            or _aware(credential.pending_enrollment_expires_at) <= now
        ):
            credential.secret_encrypted = None
            credential.pending_enrollment_expires_at = None
            credential.enrollment_attempts = 0
            credential.enrollment_locked_until = None
            self.db.commit()
            raise ConflictError("انتهت صلاحية إعداد المصادقة؛ أعد بدء الإعداد بكلمة المرور الحالية")
        if credential.enrollment_locked_until and _aware(credential.enrollment_locked_until) > now:
            raise UnauthorizedError("تم إيقاف محاولة إعداد المصادقة مؤقتاً؛ حاول لاحقاً")
        try:
            secret = decrypt_totp_secret(credential.secret_encrypted)
        except (ValueError, RuntimeError) as exc:
            raise UnauthorizedError("تعذر التحقق من سر المصادقة؛ أعد بدء الإعداد") from exc
        matched_step = matching_totp_step(secret, code)
        if matched_step is None:
            credential.enrollment_attempts += 1
            if credential.enrollment_attempts >= self.MAX_CHALLENGE_ATTEMPTS:
                credential.enrollment_locked_until = now + timedelta(minutes=15)
                credential.enrollment_attempts = 0
            self.db.commit()
            raise UnauthorizedError("رمز المصادقة غير صحيح")
        credential.enabled = True
        credential.pending_enrollment_expires_at = None
        user.token_version += 1
        credential.enrollment_attempts = 0
        credential.enrollment_locked_until = None
        credential.last_totp_step = matched_step
        recovery_codes = generate_recovery_codes()
        for recovery_code in recovery_codes:
            self.db.add(
                MFARecoveryCode(
                    user_id=str(user.id),
                    code_hash=hash_recovery_code(recovery_code),
                )
            )
        self.db.commit()
        return recovery_codes
