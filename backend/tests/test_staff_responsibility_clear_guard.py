from app.models.organization import Organization
from app.models.user import User


def test_current_responsible_employee_cannot_transfer_before_replacement(
    client, supervisor_token, db
):
    root = db.query(Organization).filter(Organization.code == "BLS-TEST-ROOT").one()
    organization = Organization(
        name="Responsible Org",
        code="RESP-TRANSFER-ORG",
        status="active",
        parent_organization_id=str(root.id),
    )
    destination = Organization(
        name="Destination Org",
        code="RESP-TRANSFER-DEST",
        status="active",
        parent_organization_id=str(root.id),
    )
    db.add_all([organization, destination])
    db.flush()
    replacement_staff = User(
        username="replacement-staff-transfer",
        full_name="Replacement Staff",
        password_hash="not-used-in-this-test",
        role="user",
        status="active",
        employment_status="active",
        organization_id=str(organization.id),
    )
    responsible_staff = User(
        username="responsible-staff-transfer",
        full_name="Responsible Staff",
        password_hash="not-used-in-this-test",
        role="user",
        status="active",
        employment_status="active",
        organization_id=str(organization.id),
    )
    db.add_all([replacement_staff, responsible_staff])
    db.flush()
    organization.responsible_user_id = str(responsible_staff.id)
    db.commit()

    headers = {"Authorization": f"Bearer {supervisor_token}"}
    blocked = client.put(
        f"/api/users/{responsible_staff.id}",
        json={"organization_id": str(destination.id)},
        headers=headers,
    )
    assert blocked.status_code == 422
    db.refresh(responsible_staff)
    db.refresh(organization)
    assert responsible_staff.organization_id == str(organization.id)
    assert organization.responsible_user_id == str(responsible_staff.id)

    replacement = client.put(
        f"/api/organizations/{organization.id}",
        json={
            "responsible_user_id": str(replacement_staff.id),
            "administrative_order_number": "BLS-TRANSFER-2026-001",
            "administrative_order_date": "2026-12-24",
            "administrative_issuing_authority": "دائرة صحة بابل",
        },
        headers=headers,
    )
    assert replacement.status_code == 200

    allowed = client.put(
        f"/api/users/{responsible_staff.id}",
        json={
            "organization_id": str(destination.id),
            "administrative_order_number": "BLS-TRANSFER-2026-002",
            "administrative_order_date": "2026-12-24",
            "administrative_issuing_authority": "دائرة صحة بابل",
        },
        headers=headers,
    )
    assert allowed.status_code == 200
    db.refresh(responsible_staff)
    assert responsible_staff.organization_id == str(destination.id)
