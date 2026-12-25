from app.models.organization import Organization
from app.models.user import User
from app.services.security import hash_password


def _unwrap(body: dict) -> dict:
    return body.get("data", body)


class TestOrganizations:
    def test_supervisor_search_only_returns_organizations_in_scope(self, client, db):
        root = Organization(name="Search Root", code="SEARCH-ROOT", status="active")
        outside = Organization(name="Search Outside", code="SEARCH-OUT", status="active")
        db.add_all([root, outside])
        db.flush()
        supervisor = User(
            username="search-supervisor",
            full_name="Search Supervisor",
            password_hash=hash_password("Search@123"),
            role="supervisor",
            status="active",
            organization_id=str(root.id),
        )
        db.add(supervisor)
        db.commit()
        login = client.post(
            "/api/v1/auth/login",
            json={"username": "search-supervisor", "password": "Search@123"},
        )
        assert login.status_code == 200
        body = login.json().get("data", login.json())
        headers = {"Authorization": "Bearer " + body["access_token"]}

        allowed = client.get("/api/organizations?q=Search%20Root", headers=headers)
        denied = client.get("/api/organizations?q=Search%20Outside", headers=headers)
        assert allowed.status_code == 200
        assert denied.status_code == 200
        assert any(item["code"] == "SEARCH-ROOT" for item in allowed.json()["data"])
        assert not any(item["code"] == "SEARCH-OUT" for item in denied.json()["data"])

    def test_create_organization(self, client, admin_token):
        response = client.post(
            "/api/organizations",
            json={
                "name": "مختبر بغداد المركزي",
                "code": "BGD-001",
                "address": "بغداد",
                "phone": "+964-771234567",
                "email": "bgd@lab.iq",
            },
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert response.status_code == 201
        data = _unwrap(response.json())
        assert data["name"] == "مختبر بغداد المركزي"
        assert data["code"] == "BGD-001"

    def test_create_organization_duplicate_code(self, client, admin_token):
        client.post(
            "/api/organizations",
            json={"name": "Org1", "code": "ORG-001"},
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        response = client.post(
            "/api/organizations",
            json={"name": "Org2", "code": "ORG-001"},
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert response.status_code == 409

    def test_list_organizations(self, client, admin_token):
        response = client.get(
            "/api/organizations",
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert response.status_code == 200


def test_organization_scope_returns_only_descendants(db):
    from types import SimpleNamespace

    from app.models.organization import Organization
    from app.services.organization_access import organization_scope

    root = Organization(name="Scope Root", code="SCOPE-ROOT", status="active")
    other = Organization(name="Other Root", code="SCOPE-OTHER", status="active")
    db.add_all([root, other])
    db.flush()
    child = Organization(
        name="Scope Child", code="SCOPE-CHILD", status="active",
        parent_organization_id=str(root.id),
    )
    sibling = Organization(
        name="Other Child", code="SCOPE-OTHER-CHILD", status="active",
        parent_organization_id=str(other.id),
    )
    db.add_all([child, sibling])
    db.flush()
    grandchild = Organization(
        name="Scope Grandchild", code="SCOPE-GRANDCHILD", status="active",
        parent_organization_id=str(child.id),
    )
    db.add(grandchild)
    db.flush()

    user = SimpleNamespace(role="supervisor", organization_id=str(root.id))
    assert organization_scope(db, user) == {
        str(root.id), str(child.id), str(grandchild.id)
    }
    assert organization_scope(db, SimpleNamespace(role="admin", organization_id=None)) is None



def test_cannot_deactivate_parent_with_active_grandchild_under_inactive_child(db):
    import pytest

    from app.core.exceptions import ConflictError
    from app.models.organization import Organization
    from app.services.organization_service import OrganizationService

    root = Organization(name="Hierarchy Root", code="HIER-ROOT", status="active")
    db.add(root)
    db.flush()
    child = Organization(
        name="Hierarchy Child",
        code="HIER-CHILD",
        status="inactive",
        parent_organization_id=str(root.id),
    )
    db.add(child)
    db.flush()
    grandchild = Organization(
        name="Hierarchy Grandchild",
        code="HIER-GRANDCHILD",
        status="active",
        parent_organization_id=str(child.id),
    )
    db.add(grandchild)
    db.commit()

    with pytest.raises(ConflictError, match="مؤسسات تابعة نشطة"):
        OrganizationService(db).update_organization(
            str(root.id), status="inactive"
        )
    db.refresh(root)
    assert root.status == "active"


def test_admin_can_upload_and_retrieve_organization_logo(client, admin_token, db):
    import io
    from pathlib import Path

    from PIL import Image

    from app.core.config import settings
    from app.models.organization import Organization

    organization = Organization(name="مختبر تجريبي", code="LOGO-TEST", status="active")
    db.add(organization)
    db.commit()
    admin = db.query(User).filter(User.username == "admin").one()
    org_id = str(organization.id)

    image_buffer = io.BytesIO()
    Image.new("RGB", (48, 32), color=(20, 80, 140)).save(image_buffer, format="PNG")
    image_buffer.seek(0)
    headers = {"Authorization": f"Bearer {admin_token}"}

    uploaded = client.post(
        f"/api/organizations/{org_id}/logo",
        files={"file": ("official-logo.png", image_buffer.getvalue(), "image/png")},
        headers=headers,
    )
    assert uploaded.status_code == 200
    assert uploaded.json()["data"]["content_type"] == "image/png"

    db.refresh(organization)
    assert organization.logo_path.startswith("organization-logos/")
    assert organization.logo_path.endswith(".png")

    downloaded = client.get(f"/api/organizations/{org_id}/logo", headers=headers)
    assert downloaded.status_code == 200
    assert downloaded.headers["content-type"].startswith("image/png")
    assert downloaded.content.startswith(b"\x89PNG\r\n\x1a\n")
    assert downloaded.headers["cache-control"] == "private, no-store"

    from app.models.audit_log import AuditLog

    audit = (
        db.query(AuditLog)
        .filter(
            AuditLog.action_type == "organization_logo_downloaded",
            AuditLog.user_id == str(admin.id),
        )
        .order_by(AuditLog.created_at.desc(), AuditLog.id.desc())
        .first()
    )
    assert audit is not None
    assert f"organization_id={org_id}" in audit.details

    stored_file = Path(settings.storage_root) / organization.logo_path
    stored_file.unlink(missing_ok=True)


def test_organization_logo_rolls_back_when_audit_write_fails(
    client, admin_token, db, monkeypatch
):
    import io
    from pathlib import Path

    import pytest
    from PIL import Image

    from app.core.config import settings
    import app.services.organization_service as organization_service_module

    organization = Organization(
        name="مختبر اختبار فشل التدقيق",
        code="LOGO-AUDIT-FAIL",
        status="active",
    )
    db.add(organization)
    db.commit()

    storage_dir = Path(settings.storage_root) / "organization-logos"
    before = set(storage_dir.glob("org-*.png")) if storage_dir.exists() else set()

    def fail_audit(**kwargs):
        raise RuntimeError("audit store unavailable")

    monkeypatch.setattr(organization_service_module, "log_audit", fail_audit)
    image_buffer = io.BytesIO()
    Image.new("RGB", (24, 24), color=(20, 80, 140)).save(image_buffer, format="PNG")

    with pytest.raises(RuntimeError, match="audit store unavailable"):
        client.post(
            f"/api/organizations/{organization.id}/logo",
            files={"file": ("logo.png", image_buffer.getvalue(), "image/png")},
            headers={"Authorization": f"Bearer {admin_token}"},
        )

    db.refresh(organization)
    assert organization.logo_path == ""
    after = set(storage_dir.glob("org-*.png")) if storage_dir.exists() else set()
    assert after == before


def test_replacing_logo_preserves_asset_referenced_by_another_organization(
    client, admin_token, db
):
    import io
    from pathlib import Path

    from PIL import Image

    from app.core.config import settings

    first = Organization(name="مختبر الشعار الأول", code="LOGO-SHARED-A", status="active")
    second = Organization(name="مختبر الشعار الثاني", code="LOGO-SHARED-B", status="active")
    db.add_all([first, second])
    db.commit()
    headers = {"Authorization": f"Bearer {admin_token}"}

    def image_bytes(color):
        buffer = io.BytesIO()
        Image.new("RGB", (24, 24), color=color).save(buffer, format="PNG")
        return buffer.getvalue()

    initial = client.post(
        f"/api/organizations/{first.id}/logo",
        files={"file": ("first.png", image_bytes((20, 80, 140)), "image/png")},
        headers=headers,
    )
    assert initial.status_code == 200
    db.refresh(first)
    shared_key = first.logo_path
    second.logo_path = shared_key
    db.commit()

    replacement = client.post(
        f"/api/organizations/{first.id}/logo",
        files={"file": ("replacement.png", image_bytes((80, 120, 160)), "image/png")},
        headers=headers,
    )
    assert replacement.status_code == 200
    db.refresh(first)
    db.refresh(second)
    assert second.logo_path == shared_key
    assert (Path(settings.storage_root) / shared_key).is_file()

    (Path(settings.storage_root) / shared_key).unlink(missing_ok=True)
    (Path(settings.storage_root) / first.logo_path).unlink(missing_ok=True)


def test_organization_logo_rejects_non_image_upload(client, admin_token, db):
    organization = Organization(name="مختبر تجريبي", code="LOGO-BAD", status="active")
    db.add(organization)
    db.commit()

    response = client.post(
        f"/api/organizations/{organization.id}/logo",
        files={"file": ("not-image.png", b"not an image", "image/png")},
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert response.status_code == 422


def test_supervisor_cannot_upload_logo_outside_organization_scope(client, db):
    from io import BytesIO

    from PIL import Image

    root = Organization(name="نطاق المشرف", code="LOGO-SCOPE-ROOT", status="active")
    outside = Organization(name="مؤسسة خارج النطاق", code="LOGO-SCOPE-OUT", status="active")
    db.add_all([root, outside])
    db.flush()
    supervisor = User(
        username="logo-scope-supervisor",
        full_name="مشرف اختبار",
        password_hash=hash_password("LogoScope@123"),
        role="supervisor",
        status="active",
        organization_id=str(root.id),
    )
    db.add(supervisor)
    db.commit()
    login = client.post(
        "/api/v1/auth/login",
        json={"username": supervisor.username, "password": "LogoScope@123"},
    )
    token = login.json()["data"]["access_token"]

    image = BytesIO()
    Image.new("RGB", (24, 24), color=(50, 90, 120)).save(image, format="PNG")
    response = client.post(
        f"/api/organizations/{outside.id}/logo",
        files={"file": ("outside.png", image.getvalue(), "image/png")},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 403
