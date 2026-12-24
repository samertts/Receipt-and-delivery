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
        raw_token = secrets.token_urlsafe(32)
        challenge = MFAChallenge(
            user_id=str(user.id),
            token_hash=hashlib.sha256(raw_token.encode("utf-8")).hexdigest(),
            expires_at=_utcnow() + self.CHALLENGE_TTL,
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
        credential = (
            self.db.query(UserMFA)
            .filter(UserMFA.user_id == challenge.user_id)
            .with_for_update()
            .first()
        )
        valid = False
        if user and user.status == "active" and credential and credential.enabled and credential.secret_encrypted:
            if code:
                secret = decrypt_totp_secret(credential.secret_encrypted)
                matched_step = matching_totp_step(secret, code)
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
            if challenge.attempts >= self.MAX_CHALLENGE_ATTEMPTS:
                challenge.consumed_at = now
            self.db.commit()
            raise UnauthorizedError("رمز المصادقة غير صحيح")

        challenge.consumed_at = now
        self.db.commit()
        if user is None:
            raise UnauthorizedError("المستخدم غير موجود")
        return user

    def start_enrollment(self, user: User) -> dict[str, str]:
        credential = (
            self.db.query(UserMFA)
            .filter(UserMFA.user_id == str(user.id))
            .with_for_update()
            .first()
        )
        if credential and credential.enabled:
            raise ConflictError("المصادقة الثنائية مفعّلة بالفعل")
        secret = generate_totp_secret()
        if credential is None:
            credential = UserMFA(user_id=str(user.id))
            self.db.add(credential)
        credential.secret_encrypted = encrypt_totp_secret(secret)
        credential.enabled = False
        credential.last_totp_step = None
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
        secret = decrypt_totp_secret(credential.secret_encrypted)
        matched_step = matching_totp_step(secret, code)
        if matched_step is None:
            raise UnauthorizedError("رمز المصادقة غير صحيح")
        credential.enabled = True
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
