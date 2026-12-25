import pytest

from app.core.exceptions import ForbiddenError
from app.models.organization import Organization
from app.models.user import User
from app.services.organization_access import organization_scope
from app.services.security import hash_password


def _organization(
    db,
    code: str,
    *,
    parent_id: str | None = None,
    status: str = "active",
):
    organization = Organization(
        name=f"Organization {code}",
        code=code,
        org_type="health_center",
        facility_level="primary",
        status=status,
        parent_organization_id=parent_id,
    )
    db.add(organization)
    db.flush()
    return organization


def test_inactive_assigned_organization_denies_user_scope(db):
    organization = _organization(db, "INACTIVE-ORG", status="inactive")
    user = User(
        username="inactive_org_user",
        full_name="Inactive Organization User",
        password_hash="not-used",
        role="user",
        status="active",
        organization_id=str(organization.id),
    )
    db.add(user)
    db.commit()

    with pytest.raises(ForbiddenError, match="غير فعالة"):
        organization_scope(db, user)


def test_supervisor_scope_excludes_inactive_descendants(db):
    root = _organization(db, "ACTIVE-ROOT")
    active_child = _organization(db, "ACTIVE-CHILD", parent_id=str(root.id))
    _organization(db, "INACTIVE-CHILD", parent_id=str(root.id), status="inactive")
    user = User(
        username="active_scope_supervisor",
        full_name="Active Scope Supervisor",
        password_hash="not-used",
        role="supervisor",
        status="active",
        organization_id=str(root.id),
    )
    db.add(user)
    db.commit()

    assert organization_scope(db, user) == {str(root.id), str(active_child.id)}


def test_browser_logout_revokes_refresh_cookie(client, db):
    user = User(
        username="logout_cookie_user",
        full_name="Logout Cookie User",
        password_hash=hash_password("Logout@1234"),
        role="admin",
        status="active",
    )
    db.add(user)
    db.commit()

    login = client.post(
        "/api/auth/login",
        json={"username": "logout_cookie_user", "password": "Logout@1234"},
    )
    assert login.status_code == 200
    refresh_token = client.cookies.get("lab_refresh_token")
    access_token = client.cookies.get("lab_access_token")
    csrf_token = client.cookies.get("lab_csrf_token")
    assert refresh_token
    assert access_token
    assert csrf_token

    logout = client.post(
        "/api/auth/logout",
        headers={"X-CSRF-Token": csrf_token},
    )
    assert logout.status_code == 200

    # Simulate copied credentials being replayed after browser logout.
    client.cookies.set("lab_access_token", access_token, path="/api")
    client.cookies.set("lab_refresh_token", refresh_token, path="/api")
    access_replay = client.get("/api/auth/me")
    assert access_replay.status_code == 401

    client.cookies.set("lab_refresh_token", refresh_token, path="/api")
    client.cookies.set("lab_csrf_token", csrf_token, path="/api")
    replay = client.post(
        "/api/auth/refresh",
        headers={"X-CSRF-Token": csrf_token},
    )
    assert replay.status_code == 401



def test_browser_password_change_revokes_refresh_cookie(client, db):
    user = User(
        username="password_change_user",
        full_name="Password Change User",
        password_hash=hash_password("Original@1234"),
        role="admin",
        status="active",
    )
    db.add(user)
    db.commit()

    login = client.post(
        "/api/auth/login",
        json={"username": "password_change_user", "password": "Original@1234"},
    )
    assert login.status_code == 200
    refresh_token = client.cookies.get("lab_refresh_token")
    csrf_token = client.cookies.get("lab_csrf_token")
    assert refresh_token
    assert csrf_token

    changed = client.post(
        "/api/auth/change-password",
        json={
            "current_password": "Original@1234",
            "new_password": "Changed@1234",
        },
        headers={"X-CSRF-Token": csrf_token},
    )
    assert changed.status_code == 200

    # A copied refresh token from the pre-change session must not be reusable.
    client.cookies.set("lab_refresh_token", refresh_token, path="/api")
    client.cookies.set("lab_csrf_token", csrf_token, path="/api")
    replay = client.post(
        "/api/auth/refresh",
        headers={"X-CSRF-Token": csrf_token},
    )
    assert replay.status_code == 401
