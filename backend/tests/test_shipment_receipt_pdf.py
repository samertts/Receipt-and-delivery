from datetime import datetime, timezone
from io import BytesIO

from pypdf import PdfReader

from app.models.organization import Organization
from app.models.specimen import ShipmentItem, Specimen, SpecimenShipment, SpecimenType
from app.models.user import User
from app.models.audit_log import AuditLog


def test_shipment_receipt_pdf_download_is_scoped_and_uses_a5(client, supervisor_token, db):
    supervisor = db.query(User).filter(User.username == "bls_supervisor").one()
    sender = Organization(
        name="دائرة صحة بابل", code="PDF-SENDER", status="active",
        parent_organization_id=supervisor.organization_id,
    )
    receiver = Organization(
        name="مختبر الصحة العامة", code="PDF-RECEIVER", status="active",
        parent_organization_id=supervisor.organization_id,
    )
    db.add_all([sender, receiver])
    db.flush()

    shipment = SpecimenShipment(
        shipment_no="BLS-PDF-0001",
        sender_organization_id=str(sender.id),
        receiver_organization_id=str(receiver.id),
        status="dispatched",
        transport_mode="courier",
        courier_name="سائق الاختبار",
        seal_code="SEAL-001",
        dispatched_at=datetime(2026, 12, 24, 8, 0, tzinfo=timezone.utc),
        dispatched_by=str(supervisor.id),
        idempotency_key="receipt-pdf-test-key-0001",
        notes="اختبار وصل دون بيانات مرضى",
    )
    db.add(shipment)
    db.commit()

    response = client.get(
        f"/api/bls/shipments/{shipment.id}/receipt.pdf?paper_size=a5",
        headers={"Authorization": f"Bearer {supervisor_token}"},
    )
    assert response.status_code == 200
    assert response.headers["content-type"] == "application/pdf"
    assert "attachment" in response.headers["content-disposition"].lower()
    assert response.content.startswith(b"%PDF")
    audit = (
        db.query(AuditLog)
        .filter(
            AuditLog.user_id == str(supervisor.id),
            AuditLog.action_type == "shipment_receipt_downloaded",
        )
        .order_by(AuditLog.created_at.desc(), AuditLog.id.desc())
        .first()
    )
    assert audit is not None
    assert str(shipment.id) in audit.details
    assert '"paper_size": "a5"' in audit.details
    assert "LOCAL-REF" not in audit.details

    document = PdfReader(BytesIO(response.content))
    assert len(document.pages) >= 1
    page = document.pages[0]
    assert abs(float(page.mediabox.width) - 419.53) < 1
    assert abs(float(page.mediabox.height) - 595.28) < 1
    extracted = " ".join(page.extract_text().split())
    assert "BLS-PDF-0001" in extracted or "0001" in extracted


def test_shipment_receipt_pdf_rejects_unsupported_paper_size(client, supervisor_token):
    response = client.get(
        "/api/bls/shipments/not-used/receipt.pdf?paper_size=a4",
        headers={"Authorization": f"Bearer {supervisor_token}"},
    )
    assert response.status_code == 422


def test_partial_shipment_receipt_shows_actual_item_receiver_and_temperature(client, supervisor_token, db):
    receiver_user = User(
        username="partial-receiver",
        full_name="Public Lab Receiver",
        password_hash="not-used-in-this-test",
        role="user",
        status="active",
    )
    supervisor = db.query(User).filter(User.username == "bls_supervisor").one()
    sender = Organization(
        name="Sender Lab", code="PDF-PARTIAL-SENDER", status="active",
        parent_organization_id=supervisor.organization_id,
    )
    receiver = Organization(
        name="Receiver Lab", code="PDF-PARTIAL-RECEIVER", status="active",
        parent_organization_id=supervisor.organization_id,
    )
    db.add_all([receiver_user, sender, receiver])
    db.flush()

    specimen_type = SpecimenType(code="PDF-BLOOD", name="Blood sample", category="blood")
    db.add(specimen_type)
    db.flush()
    specimen = Specimen(
        specimen_no="SP-PARTIAL-RECEIVED-01",
        barcode_token="PDF-PARTIAL-BARCODE-01",
        registration_idempotency_key="pdf-partial-specimen-key-01",
        specimen_type_id=str(specimen_type.id),
        origin_organization_id=str(sender.id),
        current_organization_id=str(receiver.id),
        patient_ref="LOCAL-REF-01",
        collected_at=datetime(2026, 12, 24, 7, 0, tzinfo=timezone.utc),
        status="received",
    )
    db.add(specimen)
    db.flush()
    shipment = SpecimenShipment(
        shipment_no="BLS-PDF-PARTIAL-0001",
        sender_organization_id=str(sender.id),
        receiver_organization_id=str(receiver.id),
        status="partially_received",
        dispatched_at=datetime(2026, 12, 24, 8, 0, tzinfo=timezone.utc),
        dispatched_by="",
        received_by="",
        idempotency_key="receipt-pdf-partial-key-0001",
    )
    db.add(shipment)
    db.flush()
    db.add(ShipmentItem(
        shipment_id=str(shipment.id),
        specimen_id=str(specimen.id),
        receipt_status="received",
        receipt_temperature_c=4.2,
        condition_note="Condition documented",
        received_at=datetime(2026, 12, 24, 9, 0, tzinfo=timezone.utc),
        received_by=str(receiver_user.id),
    ))
    db.commit()

    response = client.get(
        f"/api/bls/shipments/{shipment.id}/receipt.pdf?paper_size=a5",
        headers={"Authorization": f"Bearer {supervisor_token}"},
    )
    assert response.status_code == 200
    extracted = " ".join(" ".join(page.extract_text() or "" for page in PdfReader(BytesIO(response.content)).pages).split())
    assert "Public Lab Receiver" in extracted
    assert "4.2" in extracted
    assert "Condition documented" in extracted
    assert "12:00" in extracted
    assert "LOCAL-REF-01" not in extracted
