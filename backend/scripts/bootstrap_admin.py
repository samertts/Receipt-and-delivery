"""One-time, fail-closed bootstrap for the first BLS-Track administrator."""
from __future__ import annotations

import os
import sys

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.audit import log_audit
from app.core.exceptions import ConflictError, ValidationError
from app.core.security import validate_password_strength
from app.db.session import SessionLocal
from app.models.audit_log import AuditLog
from app.models.user import User
from app.services.security import hash_password


def bootstrap_admin(
    db: Session, *, username: str, full_name: str, password: str
) -> User:
    username = username.strip()
    full_name = full_name.strip()
    if db.get_bind().dialect.name == "postgresql":
        db.execute(
            text(
                "SELECT pg_advisory_xact_lock("
                "hashtextextended('BLS_TRACK_BOOTSTRAP_ADMIN', 0))"
            )
        )
    if not username or not full_name:
        raise ValidationError("اسم المستخدم والاسم الكامل مطلوبان")
    if len(username) < 3 or len(username) > 80:
        raise ValidationError("اسم المستخدم يجب أن يكون بين 3 و80 محرفاً")
    if len(full_name) > 180:
        raise ValidationError("الاسم الكامل يتجاوز الحد المسموح")
    if db.query(User).filter(User.role == "admin").first():
        raise ConflictError("يوجد حساب مدير مسبقاً؛ لا يمكن تشغيل التهيئة الأولية مرة أخرى")
    if db.query(User).filter(User.username == username).first():
        raise ConflictError("اسم المستخدم مستخدم مسبقاً")
    password_error = validate_password_strength(password)
    if password_error:
        raise ValidationError(password_error)
    user = User(
        username=username,
        full_name=full_name,
        password_hash=hash_password(password),
        role="admin",
        status="active",
        must_change_password=True,
        organization_id=None,
    )
    db.add(user)
    db.flush()
    log_audit(
        user_id=str(user.id),
        action_type="admin_bootstrapped",
        details=f"تم إنشاء مدير النظام الأول: {username}",
        db=db,
    )
    audit_row = db.query(AuditLog.id).filter(
        AuditLog.user_id == str(user.id),
        AuditLog.action_type == "admin_bootstrapped",
    ).first()
    if audit_row is None:
        raise RuntimeError("Initial administrator audit record was not committed")
    db.refresh(user)
    return user


def main() -> int:
    username = os.environ.get("BLS_BOOTSTRAP_USERNAME", "")
    full_name = os.environ.get("BLS_BOOTSTRAP_FULL_NAME", "")
    password = os.environ.get("BLS_BOOTSTRAP_PASSWORD", "")
    if not username or not full_name or not password:
        print(
            "Set BLS_BOOTSTRAP_USERNAME, BLS_BOOTSTRAP_FULL_NAME and "
            "BLS_BOOTSTRAP_PASSWORD in the command environment.",
            file=sys.stderr,
        )
        return 2
    db = SessionLocal()
    try:
        user = bootstrap_admin(
            db, username=username, full_name=full_name, password=password
        )
        print(f"Initial administrator created: {user.username} ({user.id})")
        return 0
    except (ConflictError, ValidationError) as exc:
        db.rollback()
        print(str(exc), file=sys.stderr)
        return 1
    except Exception:
        db.rollback()
        print("Administrator bootstrap failed; inspect protected server logs.", file=sys.stderr)
        return 1
    finally:
        db.close()


if __name__ == "__main__":
    raise SystemExit(main())
