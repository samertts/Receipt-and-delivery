import pytest

from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from app.models.organization import Organization
from app.models.specimen import SpecimenRoute, SpecimenType


def _unwrap(response):
    body = response.json()
    return body.get("data", body)


def _headers(token):
    return {"Authorization": f"Bearer {token}"}


def _test_root_organization(db):
    root = db.query(Organization).filter(Organization.code == "BLS-TEST-ROOT").first()
    if root is None:
        root = Organization(
            name="BLS Test Directorate",
            code="BLS-TEST-ROOT",
            org_type="directorate",
            facility_level="directorate",
            status="active",
        )
        db.add(root)
        db.flush()
    return root


def _create_orgs_and_type(db):
    root_id = str(_test_root_organization(db).id)
    sender = Organization(
        name="مركز صحي تجريبي",
        code="BLS-CENTER-01",
        parent_organization_id=root_id,
        org_type="health_center",
        facility_level="primary",
        status="active",
    )
    receiver = Organization(
        name="مختبر صحة عامة تجريبي",
        code="BLS-PHL-01",
        parent_organization_id=root_id,
        org_type="public_health_laboratory",
        facility_level="laboratory",
        status="active",
    )
    db.add_all([sender, receiver])
    db.flush()
    specimen_type = SpecimenType(
        code="BLS-BLOOD-01",
        name="دم كامل EDTA",
        category="blood",
        matrix="whole_blood",
        container_type="EDTA tube",
        transport_temp_min_c=2.0,
        transport_temp_max_c=8.0,
        max_transport_minutes=240,
        requires_temperature_record=True,
        is_active=True,
    )
    db.add(specimen_type)
    db.flush()
    db.add(
        SpecimenRoute(
            sender_organization_id=str(sender.id),
            receiver_organization_id=str(receiver.id),
            specimen_type_id=str(specimen_type.id),
            program_code="",
            is_active=True,
        )
    )
    db.commit()
    return sender, receiver, specimen_type


def test_facility_retains_access_to_specimens_in_its_custody_history(
    client, supervisor_token, db
):
    from app.models.user import User
    from app.services.security import hash_password

    sender, sector, specimen_type = _create_orgs_and_type(db)
    sector.org_type = "primary_health_care_sector"
    sector.facility_level = "sector"
    destination = Organization(
        name="مختبر وجهة تاريخية",
        code="BLS-HISTORY-LAB",
        parent_organization_id=str(_test_root_organization(db).id),
        org_type="public_health_laboratory",
        facility_level="laboratory",
        status="active",
    )
    db.add(destination)
    db.flush()
    db.add(SpecimenRoute(
        sender_organization_id=str(sector.id),
        receiver_organization_id=str(destination.id),
        specimen_type_id=str(specimen_type.id),
        program_code="PHC",
        is_active=True,
    ))
    db.commit()
    now = datetime.now(timezone.utc)
    created = client.post(
        "/api/bls/specimens",
        json={
            "specimen_type_id": str(specimen_type.id),
            "origin_organization_id": str(sender.id),
            "patient_ref": "LOCAL-REF-A17F3C9D-82E6-4B10-95A7-C3D9E2B6A401",
            "order_ref": "ORDER-HISTORY-01",
            "program_code": "PHC",
            "collected_at": (now - timedelta(minutes=5)).isoformat(),
            "collected_by": "COLLECTOR-HISTORY",
            "priority": "routine",
            "metadata": {},
            "origin_device_id": "DEVICE-HISTORY",
            "idempotency_key": "registration-history-01",
        },
        headers=_headers(supervisor_token),
    )
    assert created.status_code == 201
    specimen = _unwrap(created)

    first_shipment = client.post(
        "/api/bls/shipments",
        json={
            "sender_organization_id": str(sender.id),
            "receiver_organization_id": str(sector.id),
            "specimen_ids": [specimen["id"]],
            "transport_mode": "courier",
            "courier_name": "COURIER-HISTORY-1",
            "seal_code": "SEAL-HISTORY-1",
            "temperature_at_dispatch_c": 4.0,
            "dispatched_at": (now - timedelta(minutes=3)).isoformat(),
            "idempotency_key": "shipment-history-01",
            "notes": "",
        },
        headers=_headers(supervisor_token),
    )
    assert first_shipment.status_code == 201
    first_data = _unwrap(first_shipment)
    first_receipt = client.post(
        f"/api/bls/shipments/{first_data['id']}/receive",
        json={
            "items": [{
                "specimen_id": specimen["id"],
                "outcome": "received",
                "temperature_c": 4.0,
                "condition_note": "",
                "reason": "",
            }],
            "received_at": (now - timedelta(minutes=2)).isoformat(),
            "temperature_at_receipt_c": 4.0,
        },
        headers=_headers(supervisor_token),
    )
    assert first_receipt.status_code == 200

    second_shipment = client.post(
        "/api/bls/shipments",
        json={
            "sender_organization_id": str(sector.id),
            "receiver_organization_id": str(destination.id),
            "specimen_ids": [specimen["id"]],
            "transport_mode": "courier",
            "courier_name": "COURIER-HISTORY-2",
            "seal_code": "SEAL-HISTORY-2",
            "temperature_at_dispatch_c": 4.0,
            "dispatched_at": (now - timedelta(minutes=1)).isoformat(),
            "idempotency_key": "shipment-history-02",
            "notes": "",
        },
        headers=_headers(supervisor_token),
    )
    assert second_shipment.status_code == 201
    second_data = _unwrap(second_shipment)
    second_receipt = client.post(
        f"/api/bls/shipments/{second_data['id']}/receive",
        json={
            "items": [{
                "specimen_id": specimen["id"],
                "outcome": "received",
                "temperature_c": 4.0,
                "condition_note": "",
                "reason": "",
            }],
            "received_at": now.isoformat(),
            "temperature_at_receipt_c": 4.0,
        },
        headers=_headers(supervisor_token),
    )
    assert second_receipt.status_code == 200

    supervisor = User(
        username="history_supervisor",
        full_name="History Supervisor",
        password_hash=hash_password("History@123"),
        role="supervisor",
        status="active",
        organization_id=str(sector.id),
    )
    db.add(supervisor)
    db.commit()
    login = client.post(
        "/api/v1/auth/login",
        json={"username": "history_supervisor", "password": "History@123"},
    )
    assert login.status_code == 200
    token = login.json()["data"]["access_token"]

    listing = client.get("/api/bls/specimens", headers=_headers(token))
    assert listing.status_code == 200
    assert any(x["id"] == specimen["id"] for x in _unwrap(listing)["items"])
    detail = client.get(
        f"/api/bls/specimens/{specimen['id']}", headers=_headers(token)
    )
    assert detail.status_code == 200
    assert len(_unwrap(detail)["custody_events"]) >= 5
    barcode = client.get(
        f"/api/bls/specimens/by-barcode/{specimen['barcode_token']}",
        headers=_headers(token),
    )
    assert barcode.status_code == 200
    label = client.get(
        f"/api/bls/specimens/{specimen['id']}/label.pdf",
        headers=_headers(token),
    )
    assert label.status_code == 200
    assert label.headers["content-type"] == "application/pdf"
    assert label.headers["cache-control"] == "no-store"


def test_custody_event_idempotency_rejects_payload_changes(db):
    from app.api.v1.specimens import _append_event
    from app.core.exceptions import ConflictError
    from app.models.specimen import Specimen
    from app.models.user import User

    sender, receiver, specimen_type = _create_orgs_and_type(db)
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    specimen = Specimen(
        specimen_no="SP-IDEMPOTENCY-001",
        barcode_token="BLS-IDEMPOTENCY-001",
        registration_idempotency_key="registration-idempotency-001",
        specimen_type_id=str(specimen_type.id),
        origin_organization_id=str(sender.id),
        current_organization_id=str(sender.id),
        collected_at=now,
        status="collected",
    )
    actor = User(
        username="event_actor",
        full_name="Event Actor",
        password_hash="test-hash",
        role="admin",
        status="active",
    )
    db.add_all([specimen, actor])
    db.flush()
    event_args = {
        "db": db,
        "specimen": specimen,
        "actor": actor,
        "event_type": "test_handover",
        "from_state": "collected",
        "to_state": "received",
        "idempotency_key": "custody-idempotency-unique-001",
        "occurred_at": now,
        "from_org_id": str(sender.id),
        "to_org_id": str(receiver.id),
        "reason": "استلام موثق",
        "metadata": {"temperature_c": 4.0},
    }
    first = _append_event(**event_args)
    replay = _append_event(**event_args)
    assert replay.id == first.id
    with pytest.raises(ConflictError, match="مفتاح العملية"):
        _append_event(**{**event_args, "reason": "سبب مختلف"})
    db.rollback()


def test_bls_fails_closed_for_unassigned_field_user(client, user_token):
    response = client.get("/api/bls/specimens", headers=_headers(user_token))
    assert response.status_code == 403


def test_specimen_registration_is_individual_and_idempotent(client, supervisor_token, db):
    sender, _, specimen_type = _create_orgs_and_type(db)
    now = datetime.now(timezone.utc)
    payload = {
        "specimen_type_id": str(specimen_type.id),
        "origin_organization_id": str(sender.id),
        "patient_ref": "LOCAL-REF-B28A4D6E-91F0-43C5-A8D2-E4F6B1C30975",
        "order_ref": "ORDER-0021",
        "program_code": "PHC",
        "collected_at": (now - timedelta(minutes=10)).isoformat(),
        "collected_by": "COLLECTOR-01",
        "priority": "routine",
        "metadata": {"collection_site": "health_center"},
        "origin_device_id": "DEVICE-01",
        "idempotency_key": "registration-key-000021",
    }
    first = client.post("/api/bls/specimens", json=payload, headers=_headers(supervisor_token))
    second = client.post("/api/bls/specimens", json=payload, headers=_headers(supervisor_token))

    assert first.status_code == 201
    assert second.status_code == 201
    first_data = _unwrap(first)
    second_data = _unwrap(second)
    assert first_data["id"] == second_data["id"]
    assert first_data["specimen_no"] == second_data["specimen_no"]

    changed = {**payload, "order_ref": "ORDER-CHANGED"}
    conflict = client.post("/api/bls/specimens", json=changed, headers=_headers(supervisor_token))
    assert conflict.status_code == 409


def test_shipment_requires_approved_route_and_receipt_is_idempotent(
    client, supervisor_token, db
):
    sender, receiver, specimen_type = _create_orgs_and_type(db)
    now = datetime.now(timezone.utc)
    collected_at = now - timedelta(minutes=20)
    specimen_payload = {
        "specimen_type_id": str(specimen_type.id),
        "origin_organization_id": str(sender.id),
        "patient_ref": "LOCAL-REF-C39B5E7F-02A1-42D6-B9E3-F5A7C2D41086",
        "order_ref": "ORDER-0031",
        "program_code": "",
        "collected_at": collected_at.isoformat(),
        "collected_by": "COLLECTOR-02",
        "priority": "routine",
        "metadata": {},
        "origin_device_id": "DEVICE-02",
        "idempotency_key": "registration-key-000031",
    }
    created = client.post(
        "/api/bls/specimens",
        json=specimen_payload,
        headers=_headers(supervisor_token),
    )
    assert created.status_code == 201
    specimen = _unwrap(created)

    dispatch_at = now - timedelta(minutes=5)
    shipment_payload = {
        "sender_organization_id": str(sender.id),
        "receiver_organization_id": str(receiver.id),
        "specimen_ids": [specimen["id"]],
        "transport_mode": "approved_courier",
        "courier_name": "COURIER-01",
        "seal_code": "SEAL-010",
        "temperature_at_dispatch_c": 4.0,
        "dispatched_at": dispatch_at.isoformat(),
        "idempotency_key": "shipment-key-00000031",
        "notes": "",
    }
    dispatched = client.post(
        "/api/bls/shipments",
        json=shipment_payload,
        headers=_headers(supervisor_token),
    )
    assert dispatched.status_code == 201
    shipment = _unwrap(dispatched)

    altered_replay = dict(shipment_payload)
    altered_replay["temperature_at_dispatch_c"] = 5.0
    rejected_replay = client.post(
        "/api/bls/shipments",
        json=altered_replay,
        headers=_headers(supervisor_token),
    )
    assert rejected_replay.status_code == 409

    received_at = now - timedelta(seconds=2)
    receipt_payload = {
        "items": [{
            "specimen_id": specimen["id"],
            "outcome": "received",
            "temperature_c": 4.5,
            "condition_note": "intact",
            "reason": "",
        }],
        "received_at": received_at.isoformat(),
        "temperature_at_receipt_c": 4.5,
    }
    first_receipt = client.post(
        f"/api/bls/shipments/{shipment['id']}/receive",
        json=receipt_payload,
        headers=_headers(supervisor_token),
    )
    duplicate_receipt = client.post(
        f"/api/bls/shipments/{shipment['id']}/receive",
        json=receipt_payload,
        headers=_headers(supervisor_token),
    )

    assert first_receipt.status_code == 200
    assert duplicate_receipt.status_code == 200
    assert _unwrap(first_receipt)["status"] == "received"
    assert _unwrap(duplicate_receipt)["status"] == "received"

    specimen_detail = client.get(
        f"/api/bls/specimens/{specimen['id']}",
        headers=_headers(supervisor_token),
    )
    assert specimen_detail.status_code == 200
    detail = _unwrap(specimen_detail)
    assert detail["status"] == "received"
    assert len(detail["custody_events"]) >= 4


def test_form_templates_are_versioned_and_submissions_are_idempotent(
    client, supervisor_token, db
):
    org = Organization(
        name="مركز صحة للنماذج",
        code="BLS-FORM-01",
        parent_organization_id=str(_test_root_organization(db).id),
        org_type="health_center",
        status="active",
    )
    db.add(org)
    db.commit()
    from app.models.user import User
    from app.services.security import hash_password

    creator = User(
        username="form_template_creator",
        full_name="Form Template Creator",
        password_hash=hash_password("FormCreator@123"),
        role="supervisor",
        status="active",
        organization_id=str(org.id),
    )
    db.add(creator)
    db.commit()
    creator_login = client.post(
        "/api/v1/auth/login",
        json={"username": "form_template_creator", "password": "FormCreator@123"},
    )
    assert creator_login.status_code == 200
    creator_token = creator_login.json()["data"]["access_token"]
    template_payload = {
        "code": "PHC-TEST-001",
        "title": "نموذج تجريبي",
        "category": "primary_health_care",
        "organization_scope_id": str(org.id),
        "schema": {
            "fields": [
                {"key": "local_ref", "label": "المعرف المحلي", "type": "text", "required": True}
            ]
        },
    }
    created = client.post(
        "/api/bls/form-templates",
        json=template_payload,
        headers=_headers(creator_token),
    )
    assert created.status_code == 201
    template = _unwrap(created)
    self_approval = client.post(
        f"/api/bls/form-templates/{template['id']}/publish",
        headers=_headers(creator_token),
    )
    assert self_approval.status_code == 403
    published = client.post(
        f"/api/bls/form-templates/{template['id']}/publish",
        headers=_headers(supervisor_token),
    )
    assert published.status_code == 200

    submission_payload = {
        "template_id": template["id"],
        "organization_id": str(org.id),
        "idempotency_key": "form-submit-key-000001",
        "payload": {"local_ref": "LOCAL-0001"},
    }
    first = client.post(
        "/api/bls/form-submissions",
        json=submission_payload,
        headers=_headers(supervisor_token),
    )
    second = client.post(
        "/api/bls/form-submissions",
        json=submission_payload,
        headers=_headers(supervisor_token),
    )
    assert first.status_code == 201
    assert second.status_code == 201

    assert _unwrap(first)["id"] == _unwrap(second)["id"]

    history = client.get(
        "/api/bls/form-submissions",
        params={"organization_id": str(org.id), "template_id": template["id"]},
        headers=_headers(supervisor_token),
    )
    assert history.status_code == 200
    history_data = _unwrap(history)
    assert history_data["total"] == 1
    assert history_data["items"][0]["payload"] == {"local_ref": "LOCAL-0001"}
    assert history_data["items"][0]["template_version"] == 1

    retired = client.post(
        f"/api/bls/form-templates/{template['id']}/retire",
        headers=_headers(supervisor_token),
    )
    assert retired.status_code == 200
    assert _unwrap(retired)["status"] == "retired"

    retired_list = client.get(
        "/api/bls/form-templates",
        params={"status": "retired"},
        headers=_headers(supervisor_token),
    )
    assert retired_list.status_code == 200
    assert any(row["id"] == template["id"] for row in _unwrap(retired_list))

    next_version = client.post(
        "/api/bls/form-templates",
        json=template_payload,
        headers=_headers(supervisor_token),
    )
    assert next_version.status_code == 201
    assert _unwrap(next_version)["version"] == 2



def test_late_specimen_is_quarantined_at_laboratory_receipt_not_registration(
    client, supervisor_token, db
):
    sender, receiver, specimen_type = _create_orgs_and_type(db)
    receiver.org_type = "public_health_laboratory"
    receiver.facility_level = "laboratory"
    specimen_type.max_transport_minutes = 10
    db.commit()

    now = datetime.now(timezone.utc)
    payload = {
        "specimen_type_id": str(specimen_type.id),
        "origin_organization_id": str(sender.id),
        "patient_ref": "LOCAL-REF-D40C6F80-13B2-45E7-8A04-F6B8D3E52197",
        "order_ref": "ORDER-LAB-LATE-01",
        "program_code": "PHC",
        "collected_at": (now - timedelta(minutes=30)).isoformat(),
        "collected_by": "COLLECTOR-LATE",
        "priority": "routine",
        "metadata": {},
        "origin_device_id": "OFFLINE-LAB-DEVICE",
        "idempotency_key": "registration-lab-late-key-01",
    }
    created = client.post("/api/bls/specimens", json=payload, headers=_headers(supervisor_token))
    assert created.status_code == 201
    specimen = _unwrap(created)
    assert specimen["status"] == "collected"

    route = client.post(
        "/api/bls/routes",
        json={
            "sender_organization_id": str(sender.id),
            "receiver_organization_id": str(receiver.id),
            "specimen_type_id": str(specimen_type.id),
            "program_code": "PHC",
        },
        headers=_headers(supervisor_token),
    )
    assert route.status_code == 201

    shipment = client.post(
        "/api/bls/shipments",
        json={
            "sender_organization_id": str(sender.id),
            "receiver_organization_id": str(receiver.id),
            "specimen_ids": [specimen["id"]],
            "transport_mode": "courier",
            "courier_name": "COURIER-LATE",
            "seal_code": "SEAL-LATE",
            "temperature_at_dispatch_c": 4.0,
            "dispatched_at": (now - timedelta(minutes=1)).isoformat(),
            "idempotency_key": "shipment-lab-late-key-01",
            "notes": "",
        },
        headers=_headers(supervisor_token),
    )
    assert shipment.status_code == 201
    shipment_data = _unwrap(shipment)

    receipt = client.post(
        f"/api/bls/shipments/{shipment_data['id']}/receive",
        json={
            "items": [{
                "specimen_id": specimen["id"],
                "outcome": "received",
                "temperature_c": 4.0,
                "condition_note": "وصلت سليمة ظاهرياً",
                "reason": "",
            }],
            "received_at": now.isoformat(),
            "temperature_at_receipt_c": 4.0,
        },
        headers=_headers(supervisor_token),
    )
    assert receipt.status_code == 200
    assert _unwrap(receipt)["status"] == "exception"
    detail = client.get(
        f"/api/bls/specimens/{specimen['id']}",
        headers=_headers(supervisor_token),
    )
    assert _unwrap(detail)["status"] == "quarantined"

    decision = client.post(
        f"/api/bls/specimens/{specimen['id']}/decision",
        json={"decision": "accepted", "reason": "مراجعة مختبرية موثقة بعد تقييم التأخير", "idempotency_key": "decision-late-specimen-01"},
        headers=_headers(supervisor_token),
    )
    assert decision.status_code == 200
    assert _unwrap(decision)["status"] == "accepted"
    replay_decision = client.post(
        f"/api/bls/specimens/{specimen['id']}/decision",
        json={
            "decision": "accepted",
            "reason": "مراجعة مختبرية موثقة بعد تقييم التأخير",
            "idempotency_key": "decision-late-specimen-01",
        },
        headers=_headers(supervisor_token),
    )
    assert replay_decision.status_code == 200
    assert _unwrap(replay_decision)["status"] == "accepted"


def test_quarantined_specimen_can_only_be_forwarded_to_lab_for_review(
    client, supervisor_token, db
):
    sender, sector, specimen_type = _create_orgs_and_type(db)
    sector.org_type = "primary_health_care_sector"
    sector.facility_level = "sector"
    specimen_type.max_transport_minutes = 240
    laboratory = Organization(
        name="مختبر مركزي للتقييم",
        code="BLS-QUARANTINE-LAB",
        parent_organization_id=str(_test_root_organization(db).id),
        org_type="public_health_laboratory",
        facility_level="laboratory",
        status="active",
    )
    db.add(laboratory)
    db.flush()
    db.add_all([
        SpecimenRoute(
            sender_organization_id=str(sector.id),
            receiver_organization_id=str(laboratory.id),
            specimen_type_id=str(specimen_type.id),
            program_code="PHC",
            is_active=True,
        ),
        SpecimenRoute(
            sender_organization_id=str(sector.id),
            receiver_organization_id=str(sender.id),
            specimen_type_id=str(specimen_type.id),
            program_code="PHC",
            is_active=True,
        ),
    ])
    db.commit()
    now = datetime.now(timezone.utc)
    created = client.post(
        "/api/bls/specimens",
        json={
            "specimen_type_id": str(specimen_type.id),
            "origin_organization_id": str(sender.id),
            "patient_ref": "LOCAL-REF-E51D7091-24C3-46F8-9B15-A7C9E4F63208",
            "order_ref": "ORDER-QUAR-01",
            "program_code": "PHC",
            "collected_at": (now - timedelta(minutes=5)).isoformat(),
            "collected_by": "COLLECTOR-QUAR",
            "priority": "routine",
            "metadata": {},
            "origin_device_id": "DEVICE-QUAR",
            "idempotency_key": "registration-quar-forward-01",
        },
        headers=_headers(supervisor_token),
    )
    assert created.status_code == 201
    specimen = _unwrap(created)

    first_shipment = client.post(
        "/api/bls/shipments",
        json={
            "sender_organization_id": str(sender.id),
            "receiver_organization_id": str(sector.id),
            "specimen_ids": [specimen["id"]],
            "transport_mode": "courier",
            "courier_name": "COURIER-TO-SECTOR",
            "seal_code": "SEAL-TO-SECTOR",
            "temperature_at_dispatch_c": 4.0,
            "dispatched_at": (now - timedelta(minutes=1)).isoformat(),
            "idempotency_key": "shipment-quar-sector-01",
            "notes": "",
        },
        headers=_headers(supervisor_token),
    )
    assert first_shipment.status_code == 201
    first_data = _unwrap(first_shipment)
    first_receipt = client.post(
        f"/api/bls/shipments/{first_data['id']}/receive",
        json={
            "items": [{
                "specimen_id": specimen["id"],
                "outcome": "received",
                "temperature_c": 20.0,
                "condition_note": "انحراف حراري",
                "reason": "",
            }],
            "received_at": now.isoformat(),
            "temperature_at_receipt_c": 20.0,
        },
        headers=_headers(supervisor_token),
    )
    assert first_receipt.status_code == 200
    assert _unwrap(first_receipt)["status"] == "exception"

    forbidden_forward = client.post(
        "/api/bls/shipments",
        json={
            "sender_organization_id": str(sector.id),
            "receiver_organization_id": str(sender.id),
            "specimen_ids": [specimen["id"]],
            "transport_mode": "courier",
            "courier_name": "COURIER-WRONG",
            "seal_code": "SEAL-WRONG",
            "temperature_at_dispatch_c": 20.0,
            "dispatched_at": now.isoformat(),
            "idempotency_key": "shipment-quar-wrong-01",
            "notes": "",
        },
        headers=_headers(supervisor_token),
    )
    assert forbidden_forward.status_code == 422

    second_shipment = client.post(
        "/api/bls/shipments",
        json={
            "sender_organization_id": str(sector.id),
            "receiver_organization_id": str(laboratory.id),
            "specimen_ids": [specimen["id"]],
            "transport_mode": "courier",
            "courier_name": "COURIER-TO-LAB",
            "seal_code": "SEAL-TO-LAB",
            "temperature_at_dispatch_c": 20.0,
            "dispatched_at": now.isoformat(),
            "idempotency_key": "shipment-quar-lab-01",
            "notes": "إحالة مختبرية لعينة محجورة",
        },
        headers=_headers(supervisor_token),
    )
    assert second_shipment.status_code == 201
    second_data = _unwrap(second_shipment)
    second_receipt = client.post(
        f"/api/bls/shipments/{second_data['id']}/receive",
        json={
            "items": [{
                "specimen_id": specimen["id"],
                "outcome": "received",
                "temperature_c": 4.0,
                "condition_note": "وصلت إلى المختبر",
                "reason": "",
            }],
            "received_at": now.isoformat(),
            "temperature_at_receipt_c": 4.0,
        },
        headers=_headers(supervisor_token),
    )
    assert second_receipt.status_code == 200
    assert _unwrap(second_receipt)["status"] == "exception"
    detail = client.get(
        f"/api/bls/specimens/{specimen['id']}",
        headers=_headers(supervisor_token),
    )
    assert _unwrap(detail)["status"] == "quarantined"
    decision = client.post(
        f"/api/bls/specimens/{specimen['id']}/decision",
        json={"decision": "accepted", "reason": "قرار مختبري بعد التقييم"},
        headers=_headers(supervisor_token),
    )
    assert decision.status_code == 200
    assert _unwrap(decision)["status"] == "accepted"


def test_intermediate_sector_cannot_make_final_laboratory_rejection(
    client, supervisor_token, db
):
    sender, sector, specimen_type = _create_orgs_and_type(db)
    sector.org_type = "primary_health_care_sector"
    sector.facility_level = "sector"
    db.commit()
    now = datetime.now(timezone.utc)
    created = client.post(
        "/api/bls/specimens",
        json={
            "specimen_type_id": str(specimen_type.id),
            "origin_organization_id": str(sender.id),
            "patient_ref": "LOCAL-REF-F62E81A2-35D4-4709-AC26-B8D0F5A74319",
            "order_ref": "ORDER-SECTOR-REJECT-01",
            "program_code": "PHC",
            "collected_at": (now - timedelta(minutes=1)).isoformat(),
            "collected_by": "COLLECTOR-SECTOR",
            "priority": "routine",
            "metadata": {},
            "origin_device_id": "DEVICE-SECTOR-REJECT",
            "idempotency_key": "registration-sector-reject-01",
        },
        headers=_headers(supervisor_token),
    )
    assert created.status_code == 201
    specimen = _unwrap(created)
    shipment = client.post(
        "/api/bls/shipments",
        json={
            "sender_organization_id": str(sender.id),
            "receiver_organization_id": str(sector.id),
            "specimen_ids": [specimen["id"]],
            "transport_mode": "courier",
            "courier_name": "COURIER-SECTOR-REJECT",
            "seal_code": "SEAL-SECTOR-REJECT",
            "temperature_at_dispatch_c": 4.0,
            "dispatched_at": now.isoformat(),
            "idempotency_key": "shipment-sector-reject-01",
            "notes": "",
        },
        headers=_headers(supervisor_token),
    )
    assert shipment.status_code == 201
    shipment_data = _unwrap(shipment)
    receipt = client.post(
        f"/api/bls/shipments/{shipment_data['id']}/receive",
        json={
            "items": [{
                "specimen_id": specimen["id"],
                "outcome": "rejected",
                "temperature_c": 4.0,
                "condition_note": "رفض تجريبي",
                "reason": "اختبار منع الرفض النهائي خارج المختبر",
            }],
            "received_at": now.isoformat(),
            "temperature_at_receipt_c": 4.0,
        },
        headers=_headers(supervisor_token),
    )
    assert receipt.status_code == 422
    detail = client.get(
        f"/api/bls/specimens/{specimen['id']}",
        headers=_headers(supervisor_token),
    )
    assert _unwrap(detail)["status"] == "in_transit"


def test_collection_to_lab_limit_is_not_applied_at_intermediate_sector(
    client, supervisor_token, db
):
    sender, receiver, specimen_type = _create_orgs_and_type(db)
    receiver.org_type = "primary_health_care_sector"
    receiver.facility_level = "sector"
    specimen_type.max_transport_minutes = 10
    db.commit()
    now = datetime.now(timezone.utc)
    created = client.post(
        "/api/bls/specimens",
        json={
            "specimen_type_id": str(specimen_type.id),
            "origin_organization_id": str(sender.id),
            "patient_ref": "LOCAL-REF-073F92B3-46E5-481A-BB37-C9E10B6A8542",
            "order_ref": "ORDER-SECTOR-01",
            "program_code": "PHC",
            "collected_at": (now - timedelta(minutes=30)).isoformat(),
            "collected_by": "COLLECTOR-SECTOR",
            "priority": "routine",
            "metadata": {},
            "origin_device_id": "DEVICE-SECTOR",
            "idempotency_key": "registration-sector-time-01",
        },
        headers=_headers(supervisor_token),
    )
    assert created.status_code == 201
    specimen = _unwrap(created)
    assert specimen["status"] == "collected"

    shipment = client.post(
        "/api/bls/shipments",
        json={
            "sender_organization_id": str(sender.id),
            "receiver_organization_id": str(receiver.id),
            "specimen_ids": [specimen["id"]],
            "transport_mode": "courier",
            "courier_name": "COURIER-SECTOR",
            "seal_code": "SEAL-SECTOR",
            "temperature_at_dispatch_c": 4.0,
            "dispatched_at": (now - timedelta(minutes=1)).isoformat(),
            "idempotency_key": "shipment-sector-time-01",
            "notes": "",
        },
        headers=_headers(supervisor_token),
    )
    assert shipment.status_code == 201
    shipment_data = _unwrap(shipment)
    receipt = client.post(
        f"/api/bls/shipments/{shipment_data['id']}/receive",
        json={
            "items": [{
                "specimen_id": specimen["id"],
                "outcome": "received",
                "temperature_c": 4.0,
                "condition_note": "استلام قطاعي",
                "reason": "",
            }],
            "received_at": now.isoformat(),
            "temperature_at_receipt_c": 4.0,
        },
        headers=_headers(supervisor_token),
    )
    assert receipt.status_code == 200
    assert _unwrap(receipt)["status"] == "received"
    detail = client.get(
        f"/api/bls/specimens/{specimen['id']}",
        headers=_headers(supervisor_token),
    )
    assert _unwrap(detail)["status"] == "received"
    rejected_sector_decision = client.post(
        f"/api/bls/specimens/{specimen['id']}/decision",
        json={"decision": "accepted", "reason": "قرار تجريبي"},
        headers=_headers(supervisor_token),
    )
    assert rejected_sector_decision.status_code == 403


def test_global_specimen_catalog_is_readable_but_only_admin_writable(
    client, supervisor_token, admin_token, db
):
    payload = {
        "code": "BLS-CULTURE-01",
        "name": "عينة زرع تجريبية",
        "category": "microbiology",
        "matrix": "clinical_specimen",
        "container_type": "sterile_container",
        "handling_instructions": "تطبق تعليمات المختبر المعتمدة",
        "acceptance_rules": {"policy_reference": "LAB-SOP-001", "version": "1"},
    }
    supervisor_write = client.post(
        "/api/bls/specimen-types",
        json=payload,
        headers=_headers(supervisor_token),
    )
    assert supervisor_write.status_code == 403

    created = client.post(
        "/api/bls/specimen-types",
        json=payload,
        headers=_headers(admin_token),
    )
    assert created.status_code == 201
    from app.models.audit_log import AuditLog
    creation_audit = db.query(AuditLog).filter(
        AuditLog.action_type == "specimen_type_created"
    ).first()
    assert creation_audit is not None
    assert creation_audit.user_id is not None
    assert "BLS-CULTURE-01" in creation_audit.changes_json

    listed = client.get("/api/bls/specimen-types", headers=_headers(supervisor_token))
    assert listed.status_code == 200
    row = next(x for x in _unwrap(listed) if x["code"] == "BLS-CULTURE-01")
    assert row["acceptance_rules"] == {
        "policy_reference": "LAB-SOP-001",
        "version": "1",
    }


def test_missing_specimen_can_be_recovered_with_audited_handover(
    client, supervisor_token, db
):
    sender, receiver, specimen_type = _create_orgs_and_type(db)
    now = datetime.now(timezone.utc)
    created = client.post(
        "/api/bls/specimens",
        json={
            "specimen_type_id": str(specimen_type.id),
            "origin_organization_id": str(sender.id),
            "patient_ref": "LOCAL-REF-1840A3C4-57F6-492B-8048-DAF21C7B9653",
            "order_ref": "ORDER-RECOVER-01",
            "program_code": "PHC",
            "collected_at": (now - timedelta(minutes=2)).isoformat(),
            "collected_by": "COLLECTOR-RECOVER",
            "priority": "routine",
            "metadata": {},
            "origin_device_id": "DEVICE-RECOVER",
            "idempotency_key": "registration-recover-01",
        },
        headers=_headers(supervisor_token),
    )
    assert created.status_code == 201
    specimen = _unwrap(created)
    shipment = client.post(
        "/api/bls/shipments",
        json={
            "sender_organization_id": str(sender.id),
            "receiver_organization_id": str(receiver.id),
            "specimen_ids": [specimen["id"]],
            "transport_mode": "courier",
            "courier_name": "COURIER-RECOVER",
            "seal_code": "SEAL-RECOVER",
            "temperature_at_dispatch_c": 4.0,
            "dispatched_at": (now - timedelta(minutes=1)).isoformat(),
            "idempotency_key": "shipment-recover-01",
            "notes": "",
        },
        headers=_headers(supervisor_token),
    )
    assert shipment.status_code == 201
    shipment_data = _unwrap(shipment)
    receipt = client.post(
        f"/api/bls/shipments/{shipment_data['id']}/receive",
        json={
            "items": [{
                "specimen_id": specimen["id"],
                "outcome": "missing",
                "temperature_c": None,
                "condition_note": "لم تصل مع الشحنة",
                "reason": "تعذر العثور على العينة عند الاستلام",
            }],
            "received_at": now.isoformat(),
            "temperature_at_receipt_c": 4.0,
        },
        headers=_headers(supervisor_token),
    )
    assert receipt.status_code == 200
    missing = client.get(
        f"/api/bls/specimens/{specimen['id']}",
        headers=_headers(supervisor_token),
    )
    assert _unwrap(missing)["status"] == "missing"

    from app.models.user import User
    from app.services.security import hash_password
    recovery_user = User(
        username="sector_recovery_user",
        full_name="Sector Recovery User",
        password_hash=hash_password("Sector@123"),
        role="supervisor",
        status="active",
        organization_id=str(receiver.id),
    )
    db.add(recovery_user)
    db.commit()
    recovery_login = client.post(
        "/api/v1/auth/login",
        json={"username": "sector_recovery_user", "password": "Sector@123"},
    )
    assert recovery_login.status_code == 200
    recovery_token = recovery_login.json()["data"]["access_token"]

    recovered = client.post(
        f"/api/bls/specimens/{specimen['id']}/recover",
        json={
            "found_at_organization_id": str(receiver.id),
            "reason": "تم العثور على العينة والتحقق من هويتها وسلامة ملصقها",
            "idempotency_key": "specimen-recovery-01",
        },
        headers=_headers(recovery_token),
    )
    assert recovered.status_code == 200
    recovered_data = _unwrap(recovered)
    assert recovered_data["status"] == "quarantined"
    assert recovered_data["current_organization_id"] == str(receiver.id)
    replay = client.post(
        f"/api/bls/specimens/{specimen['id']}/recover",
        json={
            "found_at_organization_id": str(receiver.id),
            "reason": "تم العثور على العينة والتحقق من هويتها وسلامة ملصقها",
            "idempotency_key": "specimen-recovery-01",
        },
        headers=_headers(recovery_token),
    )
    assert replay.status_code == 200
    assert _unwrap(replay)["status"] == "quarantined"


def test_global_specimen_type_status_changes_require_central_admin(
    client, supervisor_token, admin_token, db
):
    created = client.post(
        "/api/bls/specimen-types",
        json={
            "code": "BLS-URINE-STATUS",
            "name": "بول تجريبي",
            "category": "urine",
            "matrix": "urine",
            "container_type": "sterile cup",
            "handling_instructions": "تعليمات معتمدة للاختبار",
            "acceptance_rules": {"policy_reference": "SOP-URINE-01"},
        },
        headers=_headers(admin_token),
    )
    assert created.status_code == 201
    type_id = _unwrap(created)["id"]

    denied = client.patch(
        f"/api/bls/specimen-types/{type_id}/status",
        json={"is_active": False},
        headers=_headers(supervisor_token),
    )
    assert denied.status_code == 403

    deactivated = client.patch(
        f"/api/bls/specimen-types/{type_id}/status",
        json={"is_active": False},
        headers=_headers(admin_token),
    )
    assert deactivated.status_code == 200
    assert _unwrap(deactivated)["is_active"] is False
    from app.models.audit_log import AuditLog
    status_audit = db.query(AuditLog).filter(
        AuditLog.action_type == "specimen_type_status_changed"
    ).first()
    assert status_audit is not None
    assert '"is_active_before": true' in status_audit.changes_json
    assert '"is_active_after": false' in status_audit.changes_json
    listed = client.get("/api/bls/specimen-types", headers=_headers(supervisor_token))
    row = next(x for x in _unwrap(listed) if x["id"] == type_id)
    assert row["is_active"] is False
    reactivated = client.patch(
        f"/api/bls/specimen-types/{type_id}/status",
        json={"is_active": True},
        headers=_headers(admin_token),
    )
    assert reactivated.status_code == 200
    assert _unwrap(reactivated)["is_active"] is True


def test_specimen_reference_must_be_a_pseudonymous_code(client, supervisor_token, db):
    sender, _, specimen_type = _create_orgs_and_type(db)
    base_payload = {
        "specimen_type_id": str(specimen_type.id),
        "origin_organization_id": str(sender.id),
        "patient_ref": "Samer",
        "order_ref": "ORDER-REF-PII-01",
        "program_code": "PHC",
        "collected_at": datetime.now(timezone.utc).isoformat(),
        "collected_by": "COLLECTOR",
        "priority": "routine",
        "metadata": {},
        "origin_device_id": "DEVICE-PII",
        "idempotency_key": "registration-pii-ref-key-01",
    }
    rejected_name = client.post(
        "/api/bls/specimens", json=base_payload, headers=_headers(supervisor_token)
    )
    assert rejected_name.status_code == 422

    base_payload["patient_ref"] = "NID-123456789012"
    base_payload["idempotency_key"] = "registration-pii-ref-key-02"
    rejected_national_id = client.post(
        "/api/bls/specimens", json=base_payload, headers=_headers(supervisor_token)
    )
    assert rejected_national_id.status_code == 422

    base_payload["patient_ref"] = "PATIENT-JaneDoe"
    base_payload["idempotency_key"] = "registration-pii-ref-key-03"
    rejected_patient_name = client.post(
        "/api/bls/specimens", json=base_payload, headers=_headers(supervisor_token)
    )
    assert rejected_patient_name.status_code == 422

    base_payload["patient_ref"] = "LOCAL-REF-JaneDoe"
    base_payload["idempotency_key"] = "registration-pii-ref-key-04"
    rejected_name_like_local_ref = client.post(
        "/api/bls/specimens", json=base_payload, headers=_headers(supervisor_token)
    )
    assert rejected_name_like_local_ref.status_code == 422

    base_payload["patient_ref"] = "SITE-123456789012"
    base_payload["idempotency_key"] = "registration-pii-ref-key-05"
    rejected_direct_numeric_identifier = client.post(
        "/api/bls/specimens", json=base_payload, headers=_headers(supervisor_token)
    )
    assert rejected_direct_numeric_identifier.status_code == 422

    base_payload["patient_ref"] = "LOCAL-JaneDoe1984"
    base_payload["idempotency_key"] = "registration-pii-ref-key-06"
    rejected_name_with_year = client.post(
        "/api/bls/specimens", json=base_payload, headers=_headers(supervisor_token)
    )
    assert rejected_name_with_year.status_code == 422


def test_system_admin_cannot_access_patient_level_specimen_data(client, admin_token, db):
    sender, _, specimen_type = _create_orgs_and_type(db)
    now = datetime.now(timezone.utc)
    headers = _headers(admin_token)

    listing = client.get("/api/bls/specimens", headers=headers)
    assert listing.status_code == 403

    creation = client.post(
        "/api/bls/specimens",
        json={
            "specimen_type_id": str(specimen_type.id),
            "origin_organization_id": str(sender.id),
            "patient_ref": "LOCAL-REF-2951B4D5-6807-4A3C-B159-EB032D8C4A76",
            "order_ref": "ORDER-ADMIN-01",
            "program_code": "PHC",
            "collected_at": (now - timedelta(minutes=1)).isoformat(),
            "collected_by": "COLLECTOR-ADMIN",
            "priority": "routine",
            "metadata": {},
            "origin_device_id": "DEVICE-ADMIN",
            "idempotency_key": "registration-admin-denied-01",
        },
        headers=headers,
    )
    assert creation.status_code == 403


def test_bls_report_summary_is_aggregated_and_contains_no_patient_reference(
    client, supervisor_token, db
):
    sender, _, specimen_type = _create_orgs_and_type(db)
    now = datetime.now(timezone.utc)
    payload = {
        "specimen_type_id": str(specimen_type.id),
        "origin_organization_id": str(sender.id),
        "patient_ref": "LOCAL-REF-3A62C5E6-7918-4B4D-826A-FCD143E9B587",
        "order_ref": "ORDER-REPORT-01",
        "program_code": "NBS",
        "collected_at": (now - timedelta(minutes=2)).isoformat(),
        "collected_by": "COLLECTOR-REPORT",
        "priority": "routine",
        "metadata": {},
        "origin_device_id": "DEVICE-REPORT",
        "idempotency_key": "registration-report-key-01",
    }
    local_start_utc = datetime.combine(
        now.astimezone(ZoneInfo("Asia/Baghdad")).date(),
        datetime.min.time(),
        tzinfo=ZoneInfo("Asia/Baghdad"),
    ).astimezone(timezone.utc)
    previous_day_payload = {
        **payload,
        "patient_ref": "LOCAL-REF-4B73D6F7-8029-4C5E-937B-0DE254FAC698",
        "order_ref": "ORDER-REPORT-PREV",
        "program_code": "PHC",
        "collected_at": (local_start_utc - timedelta(seconds=10)).isoformat(),
        "idempotency_key": "registration-report-prev-day-01",
    }
    previous_day = client.post(
        "/api/bls/specimens",
        json=previous_day_payload,
        headers=_headers(supervisor_token),
    )
    assert previous_day.status_code == 201

    created = client.post(
        "/api/bls/specimens", json=payload, headers=_headers(supervisor_token)
    )
    assert created.status_code == 201

    report = client.get(
        "/api/bls/reports/summary",
        params={"start_date": now.astimezone(ZoneInfo("Asia/Baghdad")).date().isoformat(), "end_date": now.astimezone(ZoneInfo("Asia/Baghdad")).date().isoformat()},
        headers=_headers(supervisor_token),
    )
    assert report.status_code == 200
    data = _unwrap(report)
    assert data["summary"]["specimens_total"] == 1
    assert data["summary"]["nbs_total"] == 1
    assert data["summary"]["nbs_coverage_rate"] is None
    assert "LOCAL-REF-3A62C5E6-7918-4B4D-826A-FCD143E9B587" not in report.text



def test_organization_scope_uses_parent_and_descendant_boundaries(db):
    from app.models.user import User
    from app.services.organization_access import (
        organization_descendants,
        organization_scope,
        require_organization_access,
    )

    parent = Organization(name="قطاع تجريبي", code="SCOPE-SECTOR")
    child = Organization(
        name="مركز تابع", code="SCOPE-CENTER", parent=parent
    )
    grandchild = Organization(
        name="وحدة تابعة", code="SCOPE-UNIT", parent=child
    )
    sibling = Organization(name="قطاع آخر", code="SCOPE-OTHER")
    db.add_all([parent, child, grandchild, sibling])
    db.flush()
    user = User(
        username="scope-test-user",
        full_name="Scope Test",
        password_hash="not-used",
        role="supervisor",
        status="active",
        organization_id=str(parent.id),
    )
    db.add(user)
    db.commit()

    expected = {str(parent.id), str(child.id), str(grandchild.id)}
    assert organization_scope(db, user) == expected
    assert organization_descendants(db, str(parent.id)) == expected
    assert str(sibling.id) not in expected

    ordinary_user = User(
        username="facility-only-user",
        full_name="Facility User",
        password_hash="not-used",
        role="user",
        status="active",
        organization_id=str(parent.id),
    )
    db.add(ordinary_user)
    db.commit()
    assert organization_scope(db, ordinary_user) == {str(parent.id)}
    from app.core.exceptions import ForbiddenError
    import pytest
    with pytest.raises(ForbiddenError):
        require_organization_access(db, ordinary_user, str(child.id))



def test_organization_ancestor_scope_is_visible_for_template_inheritance(db):
    from app.services.organization_access import organization_ancestors

    directorate = Organization(name="دائرة اختبار", code="ANCESTOR-DIR")
    sector = Organization(
        name="قطاع اختبار", code="ANCESTOR-SEC", parent=directorate
    )
    center = Organization(
        name="مركز اختبار", code="ANCESTOR-CENTER", parent=sector
    )
    db.add(directorate)
    db.flush()
    expected = {str(directorate.id), str(sector.id), str(center.id)}
    assert organization_ancestors(db, str(center.id)) == expected



def test_specimen_time_helpers_normalize_offsets_and_legacy_event_storage():
    from datetime import timedelta
    from app.api.v1.specimens import _as_utc_aware, _iso_utc, _utc_aware, _utc_naive

    local_time = datetime(2026, 12, 23, 12, 0, tzinfo=timezone(timedelta(hours=3)))
    expected = datetime(2026, 12, 23, 9, 0, tzinfo=timezone.utc)
    assert _utc_aware(local_time) == expected
    assert _utc_naive(local_time) == expected.replace(tzinfo=None)
    assert _as_utc_aware(expected.replace(tzinfo=None)) == expected
    assert _iso_utc(expected.replace(tzinfo=None)) == "2026-12-23T09:00:00+00:00"


def test_specimen_detail_barcode_label_and_routes_respect_tenant_scope(
    client, supervisor_token, db
):
    from app.models.user import User
    from app.services.security import hash_password

    sender, receiver, specimen_type = _create_orgs_and_type(db)
    now = datetime.now(timezone.utc)
    created = client.post(
        "/api/bls/specimens",
        json={
            "specimen_type_id": str(specimen_type.id),
            "origin_organization_id": str(sender.id),
            "patient_ref": "LOCAL-REF-5C84E7A8-913A-4D6F-A48C-1EF3650BD7A9",
            "order_ref": "TENANT-ORDER-01",
            "program_code": "PHC",
            "collected_at": (now - timedelta(minutes=5)).isoformat(),
            "collected_by": "TENANT-COLLECTOR",
            "priority": "routine",
            "metadata": {},
            "origin_device_id": "TENANT-DEVICE",
            "idempotency_key": "tenant-isolation-specimen-001",
        },
        headers=_headers(supervisor_token),
    )
    assert created.status_code == 201
    specimen = _unwrap(created)

    supervisor = User(
        username="tenant-boundary-supervisor",
        full_name="Tenant Boundary Supervisor",
        password_hash=hash_password("TenantBoundary@123"),
        role="supervisor",
        status="active",
        organization_id=str(receiver.id),
    )
    db.add(supervisor)
    db.commit()
    login = client.post(
        "/api/v1/auth/login",
        json={
            "username": "tenant-boundary-supervisor",
            "password": "TenantBoundary@123",
        },
    )
    assert login.status_code == 200
    token = login.json().get("data", login.json())["access_token"]
    headers = _headers(token)

    listing = client.get("/api/bls/specimens", headers=headers)
    assert listing.status_code == 200
    assert all(row["id"] != specimen["id"] for row in _unwrap(listing)["items"])

    detail = client.get(
        f"/api/bls/specimens/{specimen['id']}", headers=headers
    )
    assert detail.status_code == 404
    barcode = client.get(
        f"/api/bls/specimens/by-barcode/{specimen['barcode_token']}",
        headers=headers,
    )
    assert barcode.status_code == 404
    label = client.get(
        f"/api/bls/specimens/{specimen['id']}/label.pdf", headers=headers
    )
    assert label.status_code == 404

    routes = client.get("/api/bls/routes", headers=headers)
    assert routes.status_code == 200
    assert all(
        row["sender_organization_id"] != str(sender.id)
        for row in _unwrap(routes)
    )


@pytest.mark.parametrize(
    "patient_ref",
    [
        "PATIENT-JaneDoe",
        "SITE-123456789012",
        "LOCAL-JaneDoe1984",
        "LOCAL-REF-A17F3C9D-82E6-1B10-95A7-C3D9E2B6A401",
    ],
)
def test_specimen_schema_rejects_non_opaque_patient_references(patient_ref):
    """Names and identifiers must not be smuggled through a human-readable prefix."""
    from pydantic import ValidationError as PydanticValidationError

    from app.schemas.specimens import SpecimenCreate

    valid_payload = {
        "specimen_type_id": "00000000-0000-4000-8000-000000000001",
        "origin_organization_id": "00000000-0000-4000-8000-000000000002",
        "patient_ref": patient_ref,
        "order_ref": "SYNTHETIC-ORDER-001",
        "program_code": "PHC",
        "collected_at": datetime.now(timezone.utc).isoformat(),
        "collected_by": "SYNTHETIC-COLLECTOR",
        "priority": "routine",
        "metadata": {},
        "origin_device_id": "SYNTHETIC-DEVICE",
        "idempotency_key": "synthetic-reference-regression-001",
    }

    with pytest.raises(PydanticValidationError):
        SpecimenCreate.model_validate(valid_payload)
