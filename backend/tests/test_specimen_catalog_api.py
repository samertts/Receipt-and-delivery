from __future__ import annotations

from app.models.audit_log import AuditLog


def _catalog_payload(code: str = "BLS-CATALOG-001") -> dict:
    return {
        "code": code,
        "name": "دم كامل EDTA",
        "category": "blood",
        "matrix": "whole_blood",
        "container_type": "EDTA tube",
        "transport_temp_min_c": 2.0,
        "transport_temp_max_c": 8.0,
        "max_transport_minutes": 240,
        "requires_temperature_record": True,
        "handling_instructions": "يحفظ مبرداً وينقل خلال أربع ساعات",
        "acceptance_rules": {"temperature_c": {"min": 2.0, "max": 8.0}},
    }


def _headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _unwrap(response) -> dict | list:
    body = response.json()
    return body.get("data", body)


def test_specimen_catalog_create_duplicate_status_and_audit(client, admin_token, db):
    headers = _headers(admin_token)

    created = client.post(
        "/api/bls/specimen-types",
        json=_catalog_payload(),
        headers=headers,
    )
    assert created.status_code == 201
    created_data = _unwrap(created)
    assert created_data["code"] == "BLS-CATALOG-001"
    type_id = created_data["id"]

    duplicate = client.post(
        "/api/bls/specimen-types",
        json=_catalog_payload(),
        headers=headers,
    )
    assert duplicate.status_code == 409

    listed = client.get("/api/bls/specimen-types", headers=headers)
    assert listed.status_code == 200
    row = next(item for item in _unwrap(listed) if item["id"] == type_id)
    assert row["acceptance_rules"] == {"temperature_c": {"min": 2.0, "max": 8.0}}
    assert row["is_active"] is True

    deactivated = client.patch(
        f"/api/bls/specimen-types/{type_id}/status",
        json={"is_active": False},
        headers=headers,
    )
    assert deactivated.status_code == 200
    assert _unwrap(deactivated)["is_active"] is False

    # Repeating the same status is idempotent and does not create a second audit entry.
    audit_before_noop = db.query(AuditLog).filter(
        AuditLog.action_type == "specimen_type_status_changed"
    ).count()
    repeated = client.patch(
        f"/api/bls/specimen-types/{type_id}/status",
        json={"is_active": False},
        headers=headers,
    )
    assert repeated.status_code == 200
    assert _unwrap(repeated)["is_active"] is False
    audit_after_noop = db.query(AuditLog).filter(
        AuditLog.action_type == "specimen_type_status_changed"
    ).count()
    assert audit_after_noop == audit_before_noop

    assert db.query(AuditLog).filter(
        AuditLog.action_type == "specimen_type_created"
    ).count() == 1
    assert audit_after_noop == 1
