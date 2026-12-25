from __future__ import annotations

import pytest

from app.core.exceptions import ConflictError, ValidationError
from app.models.audit_log import AuditLog
from app.models.user import User
from scripts.bootstrap_admin import bootstrap_admin


def test_bootstrap_creates_one_admin_and_audits(db):
    user = bootstrap_admin(
        db,
        username="first_admin",
        full_name="First Administrator",
        password="Strong-BLS-Admin-2026!",
    )
    assert user.role == "admin"
    assert user.status == "active"
    assert user.organization_id is None
    assert user.must_change_password is True
    assert db.query(User).filter(User.role == "admin").count() == 1
    audit = db.query(AuditLog).filter(
        AuditLog.user_id == str(user.id),
        AuditLog.action_type == "admin_bootstrapped",
    ).one()
    assert "Strong-BLS-Admin-2026!" not in (audit.details or "")
    assert "Strong-BLS-Admin-2026!" not in (audit.changes_json or "")


def test_bootstrap_refuses_second_admin(db):
    bootstrap_admin(
        db,
        username="first_admin",
        full_name="First Administrator",
        password="Strong-BLS-Admin-2026!",
    )
    with pytest.raises(ConflictError, match="مدير مسبقاً"):
        bootstrap_admin(
            db,
            username="second_admin",
            full_name="Second Administrator",
            password="Another-Strong-BLS-Admin-2026!",
        )


def test_bootstrap_rejects_weak_password(db):
    with pytest.raises(ValidationError):
        bootstrap_admin(
            db,
            username="first_admin",
            full_name="First Administrator",
            password="weak",
        )
    assert db.query(User).count() == 0
