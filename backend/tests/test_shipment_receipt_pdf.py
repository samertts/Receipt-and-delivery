from datetime import datetime, timezone
from io import BytesIO

from pypdf import PdfReader

from app.models.organization import Organization
from app.models.specimen import SpecimenShipment
from app.models.user import User


def test_shipment_receipt_pdf_download_is_scoped_and_uses_a5(client, admin_token, db):
    admin = db.query(User).filter(User.username == "admin").first()
    sender = Organization(name="دائرة صحة بابل", code="PDF-SENDER", status="active")
    receiver = Organization(name="مختبر الصحة العامة", code="PDF-RECEIVER", status="active")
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
        dispatched_by=str(admin.id),
        idempotency_key="receipt-pdf-test-key-0001",
        notes="اختبار وصل دون بيانات مرضى",
    )
    db.add(shipment)
    db.commit()

    response = client.get(
        f"/api/bls/shipments/{shipment.id}/receipt.pdf?paper_size=a5",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert response.status_code == 200
    assert response.headers["content-type"] == "application/pdf"
    assert "attachment" in response.headers["content-disposition"].lower()
    assert response.content.startswith(b"%PDF")

    document = PdfReader(BytesIO(response.content))
    assert len(document.pages) >= 1
    page = document.pages[0]
    assert abs(float(page.mediabox.width) - 419.53) < 1
    assert abs(float(page.mediabox.height) - 595.28) < 1
    extracted = " ".join(page.extract_text().split())
    assert "BLS-PDF-0001" in extracted or "0001" in extracted


def test_shipment_receipt_pdf_rejects_unsupported_paper_size(client, admin_token):
    response = client.get(
        "/api/bls/shipments/not-used/receipt.pdf?paper_size=a4",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert response.status_code == 422
