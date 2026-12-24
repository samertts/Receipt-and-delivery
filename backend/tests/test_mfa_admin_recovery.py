import time

from app.models.audit_log import AuditLog
from app.models.user import User
from app.models.user_mfa import (
    MFAAdminRecoveryRequest,
    MFAChallenge,
    MFARecoveryCode,
    UserMFA,
)
from app.services.mfa_crypto import _totp_at
from app.services.security import hash_password


def _data(response):
    body = response.json()
    return body.get("data", body)


def _bearer(token):
    return {"Authorization": f"Bearer {token}"}


def _create_admin(db, username):
    user = User(
        username=username,
        full_name=username,
        password_hash=hash_password("Admin@123"),
        role="admin",
        status="active",
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def _enroll_admin(client, db, username):
    user = _create_admin(db, username)
    login = client.post(
        "/api/v1/auth/login",
        json={"username": username, "password": "Admin@123"},
    )
    assert login.status_code == 200, login.text
    token = _data(login)["access_token"]
    started = client.post(
        "/api/v1/auth/mfa/enroll/start",
        json={"current_password": "Admin@123"},
        headers=_bearer(token),
    )
    assert started.status_code == 200, started.text
    secret = _data(started)["secret"]
    step = int(time.time() // 30)
    verified = client.post(
        "/api/v1/auth/mfa/enroll/verify",
        json={"code": _totp_at(secret, step)},
        headers=_bearer(token),
    )
    assert verified.status_code == 200, verified.text
    session = _data(verified)["session"]
    assert session["access_token"]
    return user, secret, session["access_token"], step, _data(verified)["recovery_codes"]


def _fresh_code(secret, last_step):
    step = max(int(time.time() // 30), last_step + 1)
    return _totp_at(secret, step)


def _request_payload(target, secret, step):
    return {
        "target_user_id": str(target.id),
        "current_password": "Admin@123",
        "code": _fresh_code(secret, step),
        "reason": "Authenticator device was lost and cannot be recovered.",
        "ticket_reference": "INC-IRAQ-2026-0042",
    }


def _decision_payload(secret, step):
    return {
        "current_password": "Admin@123",
        "code": _fresh_code(secret, step),
    }


def test_two_person_admin_mfa_recovery_revokes_target_and_requires_reenrollment(client, db):
    _, requester_secret, requester_token, requester_step, _ = _enroll_admin(
        client, db, "recovery-requester"
    )
    target, _, target_token, _, _ = _enroll_admin(client, db, "recovery-target")
    approver, approver_secret, approver_token, approver_step, approver_codes = _enroll_admin(
        client, db, "recovery-approver"
    )

    target_login = client.post(
        "/api/v1/auth/login",
        json={"username": target.username, "password": "Admin@123"},
    )
    assert target_login.status_code == 200
    challenge_token = _data(target_login)["challenge_token"]
    assert challenge_token

    requested = client.post(
        "/api/v1/auth/mfa/admin-recovery/requests",
        json=_request_payload(target, requester_secret, requester_step),
        headers=_bearer(requester_token),
    )
    assert requested.status_code == 201, requested.text
    request_id = _data(requested)["id"]
    assert "secret" not in requested.text.lower()
    assert "recovery_codes" not in requested.text.lower()

    pending = client.get(
        "/api/v1/auth/mfa/admin-recovery/requests?status=pending",
        headers=_bearer(approver_token),
    )
    assert pending.status_code == 200, pending.text
    assert any(item["id"] == request_id for item in _data(pending))

    approved = client.post(
        f"/api/v1/auth/mfa/admin-recovery/requests/{request_id}/approve",
        json=_decision_payload(approver_secret, approver_step),
        headers=_bearer(approver_token),
    )
    assert approved.status_code == 200, approved.text
    assert _data(approved)["target_must_reenroll_mfa"] is True
    assert _data(approved)["notification_status"] == "manual_required"

    db.refresh(target)
    credential = db.query(UserMFA).filter(UserMFA.user_id == str(target.id)).one()
    assert target.token_version == 2
    assert credential.enabled is False
    assert credential.secret_encrypted is None
    assert credential.pending_enrollment_expires_at is None
    assert db.query(MFARecoveryCode).filter(MFARecoveryCode.user_id == str(target.id)).count() == 0
    challenge = (
        db.query(MFAChallenge)
        .filter(MFAChallenge.token_hash.is_not(None))
        .filter(MFAChallenge.user_id == str(target.id))
        .one()
    )
    assert challenge.consumed_at is not None

    revoked = client.get("/api/v1/auth/me", headers=_bearer(target_token))
    assert revoked.status_code == 401

    relogin = client.post(
        "/api/v1/auth/login",
        json={"username": target.username, "password": "Admin@123"},
    )
    assert relogin.status_code == 200
    assert _data(relogin)["mfa_enrollment_required"] is True

    notification = client.post(
        f"/api/v1/auth/mfa/admin-recovery/requests/{request_id}/notification-outcome",
        json={
            "current_password": "Admin@123",
            "recovery_code": approver_codes[0],
            "outcome": "delivered",
            "note": "Target was contacted using the approved Directorate channel.",
        },
        headers=_bearer(approver_token),
    )
    assert notification.status_code == 200, notification.text
    assert _data(notification)["notification_status"] == "delivered"

    db.refresh(requested_row := db.query(MFAAdminRecoveryRequest).filter_by(id=request_id).one())
    assert requested_row.status == "approved"
    assert requested_row.notification_status == "delivered"
    assert requested_row.notification_attempts == 1
    assert db.query(MFARecoveryCode).filter(
        MFARecoveryCode.user_id == str(approver.id),
        MFARecoveryCode.used_at.is_not(None),
    ).count() == 1
    assert db.query(AuditLog).filter(
        AuditLog.action_type == "mfa_admin_recovery_approved"
    ).count() == 1
    assert db.query(AuditLog).filter(
        AuditLog.action_type == "mfa_admin_recovery_notification_outcome"
    ).count() == 1


def test_requester_cannot_self_approve_and_reject_keeps_target_mfa(client, db):
    _, requester_secret, requester_token, requester_step, _ = _enroll_admin(
        client, db, "recovery-self-requester"
    )
    target, _, _, _, _ = _enroll_admin(client, db, "recovery-reject-target")

    requested = client.post(
        "/api/v1/auth/mfa/admin-recovery/requests",
        json=_request_payload(target, requester_secret, requester_step),
        headers=_bearer(requester_token),
    )
    assert requested.status_code == 201, requested.text
    request_id = _data(requested)["id"]

    self_approval = client.post(
        f"/api/v1/auth/mfa/admin-recovery/requests/{request_id}/approve",
        json=_decision_payload(requester_secret, requester_step + 1),
        headers=_bearer(requester_token),
    )
    assert self_approval.status_code == 403

    _, approver_secret, approver_token, approver_step, _ = _enroll_admin(
        client, db, "recovery-reject-approver"
    )
    rejected = client.post(
        f"/api/v1/auth/mfa/admin-recovery/requests/{request_id}/reject",
        json={
            **_decision_payload(approver_secret, approver_step),
            "decision_reason": "The submitted incident evidence is insufficient.",
        },
        headers=_bearer(approver_token),
    )
    assert rejected.status_code == 200, rejected.text
    assert _data(rejected)["status"] == "rejected"

    target_credential = db.query(UserMFA).filter(
        UserMFA.user_id == str(target.id)
    ).one()
    assert target_credential.enabled is True
    assert target_credential.secret_encrypted is not None
    assert db.query(MFAAdminRecoveryRequest).filter_by(id=request_id).one().status == "rejected"


def test_target_cannot_approve_and_requester_cannot_target_self(client, db):
    requester, requester_secret, requester_token, requester_step, _ = _enroll_admin(
        client, db, "recovery-self-target"
    )
    self_target = client.post(
        "/api/v1/auth/mfa/admin-recovery/requests",
        json=_request_payload(requester, requester_secret, requester_step),
        headers=_bearer(requester_token),
    )
    assert self_target.status_code == 400

    target, target_secret, target_token, target_step, _ = _enroll_admin(client, db, "recovery-target-approval")
    requested = client.post(
        "/api/v1/auth/mfa/admin-recovery/requests",
        json=_request_payload(target, requester_secret, requester_step),
        headers=_bearer(requester_token),
    )
    assert requested.status_code == 201, requested.text
    request_id = _data(requested)["id"]

    denied = client.post(
        f"/api/v1/auth/mfa/admin-recovery/requests/{request_id}/approve",
        json=_decision_payload(target_secret, target_step),
        headers=_bearer(target_token),
    )
    assert denied.status_code == 403


def test_duplicate_pending_request_and_expired_request_are_rejected(client, db, monkeypatch):
    _, requester_secret, requester_token, requester_step, _ = _enroll_admin(
        client, db, "recovery-expiry-requester"
    )
    target, _, _, _, _ = _enroll_admin(client, db, "recovery-expiry-target")
    _, approver_secret, approver_token, approver_step, _ = _enroll_admin(
        client, db, "recovery-expiry-approver"
    )

    payload = _request_payload(target, requester_secret, requester_step)
    requested = client.post(
        "/api/v1/auth/mfa/admin-recovery/requests",
        json=payload,
        headers=_bearer(requester_token),
    )
    assert requested.status_code == 201, requested.text
    request_id = _data(requested)["id"]

    duplicate = client.post(
        "/api/v1/auth/mfa/admin-recovery/requests",
        json={**payload, "reason": "Duplicate request should be rejected."},
        headers=_bearer(requester_token),
    )
    assert duplicate.status_code == 409

    row = db.query(MFAAdminRecoveryRequest).filter_by(id=request_id).one()
    from datetime import timedelta, timezone
    from app.services import mfa_admin_recovery_service

    row.expires_at = row.created_at + timedelta(seconds=1)
    db.commit()
    simulated_now = (
        row.created_at.replace(tzinfo=timezone.utc)
        if row.created_at.tzinfo is None
        else row.created_at
    ) + timedelta(seconds=2)
    monkeypatch.setattr(
        mfa_admin_recovery_service,
        "_utcnow",
        lambda: simulated_now,
    )

    expired = client.post(
        f"/api/v1/auth/mfa/admin-recovery/requests/{request_id}/approve",
        json=_decision_payload(approver_secret, approver_step),
        headers=_bearer(approver_token),
    )
    assert expired.status_code == 409
    db.refresh(row)
    assert row.status == "expired"


def test_admin_recovery_requires_mfa_and_reauthentication(client, db):
    requester = _create_admin(db, "recovery-no-mfa")
    target, _, _, _, _ = _enroll_admin(client, db, "recovery-no-mfa-target")
    login = client.post(
        "/api/v1/auth/login",
        json={"username": requester.username, "password": "Admin@123"},
    )
    token = _data(login)["access_token"]

    rejected = client.post(
        "/api/v1/auth/mfa/admin-recovery/requests",
        json={
            "target_user_id": str(target.id),
            "current_password": "Wrong@123",
            "code": "000000",
            "reason": "Authenticator device was lost and cannot be recovered.",
        },
        headers=_bearer(token),
    )
    assert rejected.status_code == 403


def test_admin_recovery_requires_fresh_password_and_preserves_target_factor(client, db):
    requester, requester_secret, requester_token, requester_step, _ = _enroll_admin(
        client, db, "recovery-bad-password"
    )
    target, _, _, _, _ = _enroll_admin(client, db, "recovery-bad-password-target")

    payload = _request_payload(target, requester_secret, requester_step)
    payload["current_password"] = "Wrong@123"
    response = client.post(
        "/api/v1/auth/mfa/admin-recovery/requests",
        json=payload,
        headers=_bearer(requester_token),
    )

    assert response.status_code == 401
    credential = db.query(UserMFA).filter(UserMFA.user_id == str(requester.id)).one()
    target_credential = db.query(UserMFA).filter(UserMFA.user_id == str(target.id)).one()
    assert credential.login_failed_attempts == 1
    assert target_credential.enabled is True
    assert db.query(MFAAdminRecoveryRequest).count() == 0
