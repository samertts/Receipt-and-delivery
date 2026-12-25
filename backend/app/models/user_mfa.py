from datetime import datetime, timezone

from sqlalchemy import Boolean, BigInteger, CheckConstraint, DateTime, ForeignKey, Index, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.db.session import Base
from app.models.common import UUIDMixin


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class UserMFA(UUIDMixin, Base):
    __tablename__ = "user_mfa"

    user_id: Mapped[str] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False, index=True
    )
    secret_encrypted: Mapped[str | None] = mapped_column(Text, nullable=True)
    enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="false")
    last_totp_step: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    enrollment_attempts: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    enrollment_locked_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    pending_enrollment_expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    login_failed_attempts: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    login_locked_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=False)


class MFAChallenge(UUIDMixin, Base):
    __tablename__ = "mfa_challenges"

    user_id: Mapped[str] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    token_hash: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    token_version: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    attempts: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    consumed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)


class MFARecoveryCode(UUIDMixin, Base):
    __tablename__ = "mfa_recovery_codes"
    __table_args__ = (
        UniqueConstraint("user_id", "code_hash", name="uq_mfa_recovery_user_code"),
    )

    user_id: Mapped[str] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    code_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)


class MFAAdminRecoveryRequest(UUIDMixin, Base):
    """Two-person, time-limited administrative MFA recovery request."""

    __tablename__ = "mfa_admin_recovery_requests"
    __table_args__ = (
        CheckConstraint(
            "status IN ('pending', 'approved', 'rejected', 'expired')",
            name="ck_mfa_admin_recovery_status",
        ),
        CheckConstraint(
            "notification_status IN ('pending', 'manual_required', 'delivered', 'failed', 'not_required')",
            name="ck_mfa_admin_recovery_notification_status",
        ),
        CheckConstraint(
            "notification_attempts >= 0",
            name="ck_mfa_admin_recovery_notification_attempts",
        ),
        CheckConstraint(
            "requester_user_id <> target_user_id",
            name="ck_mfa_admin_recovery_distinct_requester_target",
        ),
        CheckConstraint(
            "expires_at > created_at",
            name="ck_mfa_admin_recovery_expiry_after_creation",
        ),
        Index(
            "ix_mfa_admin_recovery_target_status",
            "target_user_id",
            "status",
        ),
        Index(
            "ix_mfa_admin_recovery_status_expiry",
            "status",
            "expires_at",
        ),
    )

    requester_user_id: Mapped[str] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    target_user_id: Mapped[str] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    approver_user_id: Mapped[str | None] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT"), nullable=True, index=True
    )
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    ticket_reference: Mapped[str] = mapped_column(
        String(120), nullable=False, default="", server_default=""
    )
    status: Mapped[str] = mapped_column(
        String(20), nullable=False, default="pending", server_default="pending"
    )
    expires_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, index=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, nullable=False
    )
    decided_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    decision_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    notification_status: Mapped[str] = mapped_column(
        String(30), nullable=False, default="pending", server_default="pending"
    )
    notification_attempts: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default="0"
    )
    notification_outcome_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    notification_outcome_by_user_id: Mapped[str | None] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT"), nullable=True
    )
    notification_outcome_note: Mapped[str | None] = mapped_column(Text, nullable=True)
