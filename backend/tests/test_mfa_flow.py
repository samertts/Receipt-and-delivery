import time
from datetime import timedelta

from app.models.user import User
from app.models.user_mfa import UserMFA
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
    return user


def _enroll(client, username, token):
    started = client.post("/api/v1/auth/mfa/enroll/start", json={"current_password": "Admin@123"}, headers=_bearer(token))
    assert started.status_code == 200, started.text
    assert started.headers["cache-control"] == "no-store"
    assert _data(started)["qr_data_url"].startswith("data:image/png;base64,")
    secret = _data(started)["secret"]
    step = int(time.time() // 30)
    code = _totp_at(secret, step)
    verified = client.post(
        "/api/v1/auth/mfa/enroll/verify",
        json={"code": code},
        headers=_bearer(token),
    )
    assert verified.status_code == 200, verified.text
    stale = client.get("/api/v1/auth/me", headers=_bearer(token))
    assert stale.status_code == 401
    refreshed_token = _data(verified).get("session", {}).get("access_token") or client.cookies.get("lab_access_token")
    return secret, step, _data(verified)["recovery_codes"], refreshed_token



def test_mfa_enrollment_requires_current_password_reauthentication(client, db):
    _create_admin(db, "mfa-reauth")
    login = client.post(
        "/api/v1/auth/login",
        json={"username": "mfa-reauth", "password": "Admin@123"},
    )
    token = _data(login).get("access_token") or client.cookies.get("lab_access_token")

    rejected = client.post(
        "/api/v1/auth/mfa/enroll/start",
        json={"current_password": "Wrong@123"},
        headers=_bearer(token),
    )
    assert rejected.status_code == 401

    accepted = client.post(
        "/api/v1/auth/mfa/enroll/start",
        json={"current_password": "Admin@123"},
        headers=_bearer(token),
    )
    assert accepted.status_code == 200, accepted.text


def test_admin_mfa_enrollment_then_login_requires_totp(client, db):
    _create_admin(db, "mfa-admin")
    first_login = client.post(
        "/api/v1/auth/login",
        json={"username": "mfa-admin", "password": "Admin@123"},
    )
    assert first_login.status_code == 200
    first_data = _data(first_login)
    assert first_data.get("mfa_enrollment_required") is True
    access_token = first_data.get("access_token") or client.cookies.get("lab_access_token")
    assert access_token

    secret, enrolled_step, recovery_codes, access_token = _enroll(client, "mfa-admin", access_token)
    assert len(recovery_codes) == 10
    status = client.get("/api/v1/auth/mfa/status", headers=_bearer(access_token))
    assert _data(status)["enabled"] is True

    second_login = client.post(
        "/api/v1/auth/login",
        json={"username": "mfa-admin", "password": "Admin@123"},
    )
    assert second_login.status_code == 200
    challenge = _data(second_login)
    assert challenge["mfa_required"] is True
    assert second_login.headers["cache-control"] == "no-store"
    assert challenge["challenge_token"]
    assert "access_token" not in challenge

    next_step = enrolled_step + 1
    verified = client.post(
        "/api/v1/auth/mfa/verify-login",
        json={
            "challenge_token": challenge["challenge_token"],
            "code": _totp_at(secret, next_step),
        },
    )
    assert verified.status_code == 200, verified.text
    assert _data(verified).get("authenticated") is True or _data(verified).get("access_token")

    replay = client.post(
        "/api/v1/auth/mfa/verify-login",
        json={
            "challenge_token": challenge["challenge_token"],
            "code": _totp_at(secret, next_step),
        },
    )
    assert replay.status_code == 401


def test_recovery_code_is_one_time_and_challenge_has_limited_attempts(client, db):
    _create_admin(db, "mfa-recovery")
    first_login = client.post(
        "/api/v1/auth/login",
        json={"username": "mfa-recovery", "password": "Admin@123"},
    )
    first_data = _data(first_login)
    token = first_data.get("access_token") or client.cookies.get("lab_access_token")
    _, _, recovery_codes, _ = _enroll(client, "mfa-recovery", token)

    login = client.post(
        "/api/v1/auth/login",
        json={"username": "mfa-recovery", "password": "Admin@123"},
    )
    challenge = _data(login)["challenge_token"]
    accepted = client.post(
        "/api/v1/auth/mfa/verify-login",
        json={"challenge_token": challenge, "recovery_code": recovery_codes[0]},
    )
    assert accepted.status_code == 200, accepted.text

    next_login = client.post(
        "/api/v1/auth/login",
        json={"username": "mfa-recovery", "password": "Admin@123"},
    )
    next_challenge = _data(next_login)["challenge_token"]
    rejected = client.post(
        "/api/v1/auth/mfa/verify-login",
        json={"challenge_token": next_challenge, "recovery_code": recovery_codes[0]},
    )
    assert rejected.status_code == 401

def test_mfa_challenge_is_revoked_when_account_security_version_changes(client, db):
    user = _create_admin(db, "mfa-version")
    login = client.post(
        "/api/v1/auth/login",
        json={"username": "mfa-version", "password": "Admin@123"},
    )
    token = _data(login).get("access_token") or client.cookies.get("lab_access_token")
    secret, enrolled_step, _, _ = _enroll(client, "mfa-version", token)
    next_login = client.post(
        "/api/v1/auth/login",
        json={"username": "mfa-version", "password": "Admin@123"},
    )
    challenge = _data(next_login)["challenge_token"]
    user.token_version += 1
    db.commit()
    rejected = client.post(
        "/api/v1/auth/mfa/verify-login",
        json={
            "challenge_token": challenge,
            "code": _totp_at(secret, enrolled_step + 1),
        },
    )
    assert rejected.status_code == 401


def test_mfa_enrollment_verification_is_temporarily_locked_after_five_failures(client, db):
    _create_admin(db, "mfa-lockout")
    login = client.post(
        "/api/v1/auth/login",
        json={"username": "mfa-lockout", "password": "Admin@123"},
    )
    token = _data(login).get("access_token") or client.cookies.get("lab_access_token")
    started = client.post("/api/v1/auth/mfa/enroll/start", json={"current_password": "Admin@123"}, headers=_bearer(token))
    assert started.status_code == 200
    for _ in range(5):
        failed = client.post(
            "/api/v1/auth/mfa/enroll/verify",
            json={"code": "abcdef"},
            headers=_bearer(token),
        )
        assert failed.status_code == 401
    secret = _data(started)["secret"]
    current_code = _totp_at(secret, int(time.time() // 30))
    locked = client.post(
        "/api/v1/auth/mfa/enroll/verify",
        json={"code": current_code},
        headers=_bearer(token),
    )
    assert locked.status_code == 401

def test_login_mfa_challenge_locks_after_five_invalid_codes(client, db):
    _create_admin(db, "mfa-attempts")
    first = client.post(
        "/api/v1/auth/login",
        json={"username": "mfa-attempts", "password": "Admin@123"},
    )
    token = _data(first)["access_token"]
    _enroll(client, "mfa-attempts", token)
    login = client.post(
        "/api/v1/auth/login",
        json={"username": "mfa-attempts", "password": "Admin@123"},
    )
    challenge = _data(login)["challenge_token"]
    for _ in range(5):
        failed = client.post(
            "/api/v1/auth/mfa/verify-login",
            json={"challenge_token": challenge, "code": "abcdef"},
        )
        assert failed.status_code == 401
    locked = client.post(
        "/api/v1/auth/mfa/verify-login",
        json={"challenge_token": challenge, "code": "abcdef"},
    )
    assert locked.status_code == 401


def test_mfa_account_lockout_persists_across_new_challenges(client, db):
    _create_admin(db, "mfa-account-lock")
    first = client.post(
        "/api/v1/auth/login",
        json={"username": "mfa-account-lock", "password": "Admin@123"},
    )
    token = _data(first)["access_token"]
    _enroll(client, "mfa-account-lock", token)

    login = client.post(
        "/api/v1/auth/login",
        json={"username": "mfa-account-lock", "password": "Admin@123"},
    )
    challenge = _data(login)["challenge_token"]
    for _ in range(5):
        failed = client.post(
            "/api/v1/auth/mfa/verify-login",
            json={"challenge_token": challenge, "code": "000000"},
        )
        assert failed.status_code == 401

    # A correct password must not mint a fresh five-attempt MFA budget.
    blocked = client.post(
        "/api/v1/auth/login",
        json={"username": "mfa-account-lock", "password": "Admin@123"},
    )
    assert blocked.status_code == 401
    assert "مؤقتاً" in blocked.text


def test_mfa_pending_enrollment_expires_after_ten_minutes(client, db):
    _create_admin(db, "mfa-enrollment-expiry")
    login = client.post(
        "/api/v1/auth/login",
        json={"username": "mfa-enrollment-expiry", "password": "Admin@123"},
    )
    token = _data(login)["access_token"]
    started = client.post(
        "/api/v1/auth/mfa/enroll/start",
        json={"current_password": "Admin@123"},
        headers=_bearer(token),
    )
    assert started.status_code == 200, started.text

    credential = (
        db.query(UserMFA)
        .filter(UserMFA.user_id == str(db.query(User).filter(User.username == "mfa-enrollment-expiry").one().id))
        .first()
    )
    assert credential is not None
    assert credential.pending_enrollment_expires_at is not None
    credential.pending_enrollment_expires_at -= timedelta(minutes=11)
    db.commit()

    expired = client.post(
        "/api/v1/auth/mfa/enroll/verify",
        json={"code": "123456"},
        headers=_bearer(token),
    )
    assert expired.status_code == 409, expired.text
    db.refresh(credential)
    assert credential.secret_encrypted is None
    assert credential.pending_enrollment_expires_at is None


def test_recovery_code_rotation_invalidates_previous_codes_and_sessions(client, db):
    _create_admin(db, "mfa-rotate-codes")
    first = client.post(
        "/api/v1/auth/login",
        json={"username": "mfa-rotate-codes", "password": "Admin@123"},
    )
    token = _data(first)["access_token"]
    secret, enrolled_step, old_codes, fresh_token = _enroll(client, "mfa-rotate-codes", token)

    rotated = client.post(
        "/api/v1/auth/mfa/recovery-codes/rotate",
        json={
            "current_password": "Admin@123",
            "code": _totp_at(secret, enrolled_step + 1),
        },
        headers=_bearer(fresh_token),
    )
    assert rotated.status_code == 200, rotated.text
    new_codes = _data(rotated)["recovery_codes"]
    assert len(new_codes) == 10
    assert len(set(new_codes)) == 10

    stale = client.get("/api/v1/auth/me", headers=_bearer(token))
    assert stale.status_code == 401

    login = client.post(
        "/api/v1/auth/login",
        json={"username": "mfa-rotate-codes", "password": "Admin@123"},
    )
    old_code = client.post(
        "/api/v1/auth/mfa/verify-login",
        json={"challenge_token": _data(login)["challenge_token"], "recovery_code": old_codes[0]},
    )
    assert old_code.status_code == 401

    fresh_login = client.post(
        "/api/v1/auth/login",
        json={"username": "mfa-rotate-codes", "password": "Admin@123"},
    )
    new_code = client.post(
        "/api/v1/auth/mfa/verify-login",
        json={"challenge_token": _data(fresh_login)["challenge_token"], "recovery_code": new_codes[0]},
    )
    assert new_code.status_code == 200, new_code.text


def test_recovery_code_rotation_requires_current_password_and_factor(client, db):
    _create_admin(db, "mfa-rotate-reauth")
    first = client.post(
        "/api/v1/auth/login",
        json={"username": "mfa-rotate-reauth", "password": "Admin@123"},
    )
    token = _data(first)["access_token"]
    secret, enrolled_step, _, fresh_token = _enroll(client, "mfa-rotate-reauth", token)

    wrong_password = client.post(
        "/api/v1/auth/mfa/recovery-codes/rotate",
        json={"current_password": "Wrong@123", "code": _totp_at(secret, enrolled_step + 1)},
        headers=_bearer(fresh_token),
    )
    assert wrong_password.status_code == 401

    no_factor = client.post(
        "/api/v1/auth/mfa/recovery-codes/rotate",
        json={"current_password": "Admin@123"},
        headers=_bearer(fresh_token),
    )
    assert no_factor.status_code == 422
