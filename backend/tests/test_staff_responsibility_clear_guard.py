from app.models.organization import Organization
from app.models.user import User


def test_current_responsible_admin_cannot_unlink_before_replacement(
    client, admin_token, db
):
    organization = Organization(
        name="Admin Responsible Org",
        code="ADMIN-RESP-UNLINK",
        status="active",
    )
    destination_staff = User(
        username="replacement-staff-unlink",
        full_name="Replacement Staff",
        password_hash="not-used-in-this-test",
        role="user",
        status="active",
        employment_status="active",
        organization_id=None,
    )
    responsible_admin = User(
        username="responsible-admin-unlink",
        full_name="Responsible Admin",
        password_hash="not-used-in-this-test",
        role="admin",
        status="active",
        employment_status="active",
    )
    db.add(organization)
    db.flush()
    destination_staff.organization_id = str(organization.id)
    responsible_admin.organization_id = str(organization.id)
    db.add_all([destination_staff, responsible_admin])
    db.flush()
    organization.responsible_user_id = str(responsible_admin.id)
    db.commit()

    headers = {"Authorization": f"Bearer {admin_token}"}
    blocked = client.put(
        f"/api/users/{responsible_admin.id}",
        json={"organization_id": ""},
        headers=headers,
    )
    assert blocked.status_code == 422
    db.refresh(responsible_admin)
    db.refresh(organization)
    assert responsible_admin.organization_id == str(organization.id)
    assert organization.responsible_user_id == str(responsible_admin.id)

    replacement = client.put(
        f"/api/organizations/{organization.id}",
        json={
            "responsible_user_id": str(destination_staff.id),
            "administrative_order_number": "BLS-UNLINK-2026-001",
            "administrative_order_date": "2026-12-24",
            "administrative_issuing_authority": "دائرة صحة بابل",
        },
        headers=headers,
    )
    assert replacement.status_code == 200

    allowed = client.put(
        f"/api/users/{responsible_admin.id}",
        json={
            "organization_id": "",
            "administrative_order_number": "BLS-UNLINK-2026-002",
            "administrative_order_date": "2026-12-24",
            "administrative_issuing_authority": "دائرة صحة بابل",
        },
        headers=headers,
    )
    assert allowed.status_code == 200
    db.refresh(responsible_admin)
    assert responsible_admin.organization_id is None
