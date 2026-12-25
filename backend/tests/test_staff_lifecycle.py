import json

from app.models.audit_log import AuditLog
from app.models.organization import Organization
from app.models.user import User


def test_staff_profile_update_is_audited(client, admin_token, db):
    organization = Organization(name="Staff Profile Org", code="STAFF-PROFILE-ORG", status="active")
    db.add(organization)
    db.flush()
    staff = User(
        username="staff-profile-user",
        full_name="Staff Profile User",
        password_hash="not-used-in-this-test",
        role="user",
        status="active",
        organization_id=str(organization.id),
    )
    db.add(staff)
    db.commit()

    response = client.put(
        f"/api/users/{staff.id}",
        json={
            "employee_code": "BAB-EMP-001",
            "job_title": "مسؤول مختبر",
            "grade": "السابعة / المرحلة 3",
            "employment_status": "active",
            "administrative_order_number": "BLS-2026-001",
            "administrative_order_date": "2026-12-24",
            "administrative_issuing_authority": "دائرة صحة بابل",
            "administrative_effective_date": "2026-12-25",
        },
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert response.status_code == 200
    payload = response.json().get("data", response.json())
    assert payload["employee_code"] == "BAB-EMP-001"
    assert payload["job_title"] == "مسؤول مختبر"
    assert payload["grade"] == "السابعة / المرحلة 3"

    audit = (
        db.query(AuditLog)
        .filter(AuditLog.action_type == "user_updated")
        .order_by(AuditLog.created_at.desc())
        .first()
    )
    assert audit is not None
    changes = json.loads(audit.changes_json)
    assert changes["employee_code"]["new"] == "BAB-EMP-001"
    assert changes["job_title"]["new"] == "مسؤول مختبر"
    assert changes["grade"]["new"] == "السابعة / المرحلة 3"
    assert changes["administrative_order"]["number"] == "BLS-2026-001"
    assert changes["administrative_order"]["issuing_authority"] == "دائرة صحة بابل"
    assert "BLS-2026-001" in audit.details


def test_organization_responsible_can_be_replaced_and_transfer_is_guarded(client, supervisor_token, db):
    root = db.query(Organization).filter(Organization.code == "BLS-TEST-ROOT").one()
    organization = Organization(
        name="Responsible Org", code="RESP-ORG", status="active",
        parent_organization_id=str(root.id),
    )
    destination = Organization(
        name="Destination Org", code="DEST-ORG", status="active",
        parent_organization_id=str(root.id),
    )
    db.add_all([organization, destination])
    db.flush()
    first = User(
        username="responsible-first",
        full_name="First Responsible",
        password_hash="not-used-in-this-test",
        role="user",
        status="active",
        organization_id=str(organization.id),
    )
    second = User(
        username="responsible-second",
        full_name="Second Responsible",
        password_hash="not-used-in-this-test",
        role="user",
        status="active",
        organization_id=str(organization.id),
    )
    db.add_all([first, second])
    db.commit()
    headers = {"Authorization": f"Bearer {supervisor_token}"}

    assigned = client.put(
        f"/api/organizations/{organization.id}",
        json={"responsible_user_id": str(first.id), "administrative_order_number": "BLS-RESP-2026-001",
            "administrative_order_date": "2026-12-24",
            "administrative_issuing_authority": "دائرة صحة بابل",
            "administrative_effective_date": "2026-12-25",},
        headers=headers,
    )
    assert assigned.status_code == 200

    blocked_deactivation = client.delete(
        f"/api/users/{first.id}",
        headers=headers,
    )
    assert blocked_deactivation.status_code == 422

    blocked_transfer = client.put(
        f"/api/users/{first.id}",
        json={"organization_id": str(destination.id)},
        headers=headers,
    )
    assert blocked_transfer.status_code == 422

    replaced = client.put(
        f"/api/organizations/{organization.id}",
        json={"responsible_user_id": str(second.id), "administrative_order_number": "BLS-RESP-2026-001",
            "administrative_order_date": "2026-12-24",
            "administrative_issuing_authority": "دائرة صحة بابل",
            "administrative_effective_date": "2026-12-25",},
        headers=headers,
    )
    assert replaced.status_code == 200

    allowed_transfer = client.put(
        f"/api/users/{first.id}",
        json={"organization_id": str(destination.id), "administrative_order_number": "BLS-2026-001",
            "administrative_order_date": "2026-12-24",
            "administrative_issuing_authority": "دائرة صحة بابل",
            "administrative_effective_date": "2026-12-25",},
        headers=headers,
    )
    assert allowed_transfer.status_code == 200


def test_responsible_must_belong_to_same_organization(client, admin_token, db):
    organization = Organization(name="Local Org", code="LOCAL-RESP-ORG", status="active")
    outside = Organization(name="Outside Org", code="OUTSIDE-RESP-ORG", status="active")
    db.add_all([organization, outside])
    db.flush()
    outsider = User(
        username="outside-responsible",
        full_name="Outside Employee",
        password_hash="not-used-in-this-test",
        role="user",
        status="active",
        organization_id=str(outside.id),
    )
    db.add(outsider)
    db.commit()

    response = client.put(
        f"/api/organizations/{organization.id}",
        json={"responsible_user_id": str(outsider.id)},
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert response.status_code == 422


def test_retirement_disables_login(client, admin_token, db):
    organization = Organization(name="Retirement Org", code="RETIRE-ORG", status="active")
    db.add(organization)
    db.flush()
    staff = User(
        username="retirement-user",
        full_name="Retirement User",
        password_hash="not-used-in-this-test",
        role="user",
        status="active",
        organization_id=str(organization.id),
    )
    db.add(staff)
    db.commit()

    response = client.put(
        f"/api/users/{staff.id}",
        json={"employment_status": "retired", "administrative_order_number": "BLS-2026-001",
            "administrative_order_date": "2026-12-24",
            "administrative_issuing_authority": "دائرة صحة بابل",
            "administrative_effective_date": "2026-12-25",},
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert response.status_code == 200
    db.refresh(staff)
    assert staff.employment_status == "retired"
    assert staff.status == "inactive"



def test_staff_change_requires_official_order_metadata(client, admin_token, db):
    organization = Organization(name="Order Required Org", code="ORDER-REQUIRED-ORG", status="active")
    db.add(organization)
    db.flush()
    staff = User(
        username="order-required-user",
        full_name="Order Required User",
        password_hash="not-used-in-this-test",
        role="user",
        status="active",
        organization_id=str(organization.id),
    )
    db.add(staff)
    db.commit()

    response = client.put(
        f"/api/users/{staff.id}",
        json={"job_title": "مسؤول مختبر"},
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert response.status_code == 422
    db.refresh(staff)
    assert staff.job_title == ""



def test_responsible_change_requires_official_order_metadata(client, admin_token, db):
    organization = Organization(name="Order Responsible Org", code="ORDER-RESP-ORG", status="active")
    db.add(organization)
    db.flush()
    staff = User(
        username="order-responsible-user",
        full_name="Order Responsible User",
        password_hash="not-used-in-this-test",
        role="user",
        status="active",
        organization_id=str(organization.id),
    )
    db.add(staff)
    db.commit()

    response = client.put(
        f"/api/organizations/{organization.id}",
        json={"responsible_user_id": str(staff.id)},
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert response.status_code == 422
