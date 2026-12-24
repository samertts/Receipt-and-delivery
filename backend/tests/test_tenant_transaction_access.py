import pytest
from app.core.exceptions import NotFoundError
from app.models.attachment import Attachment
from app.models.organization import Organization
from app.models.transaction import Transaction
from app.models.user import User
from app.services.security import hash_password
from app.services.transaction_service import TransactionService
from app.api.v1 import attachments


def _org(db, code):
    organization = Organization(
        name=f"Facility {code}",
        code=code,
        org_type="health_center",
        facility_level="primary",
        status="active",
    )
    db.add(organization)
    db.flush()
    return organization


def _transaction(db, sender, receiver, number):
    transaction = Transaction(
        transaction_no=number,
        transaction_type="specimen_transfer",
        sender_organization_id=str(sender.id),
        receiver_organization_id=str(receiver.id),
        sender_name="Sender",
        receiver_name="Receiver",
        transaction_date="2026-12-24",
        status="draft",
    )
    db.add(transaction)
    db.flush()
    return transaction


def _field_user(db, organization):
    user = User(
        username="facility_operator_scope",
        full_name="Facility Operator",
        password_hash=hash_password("Facility@123"),
        role="user",
        status="active",
        organization_id=str(organization.id),
    )
    db.add(user)
    db.commit()
    return user


def test_transaction_list_and_detail_are_scoped_to_assigned_facility(db):
    facility_a = _org(db, "SCOPE-A")
    facility_b = _org(db, "SCOPE-B")
    facility_c = _org(db, "SCOPE-C")
    facility_d = _org(db, "SCOPE-D")
    visible = _transaction(db, facility_a, facility_b, "SCOPE-TX-001")
    hidden = _transaction(db, facility_c, facility_d, "SCOPE-TX-002")
    user = _field_user(db, facility_a)

    service = TransactionService(db)
    items, total = service.list_transactions(current_user=user)

    assert total == 1
    assert [str(item.id) for item in items] == [str(visible.id)]
    with pytest.raises(NotFoundError):
        service.get_transaction(str(hidden.id), current_user=user)


def test_transaction_update_and_delete_reject_cross_facility_ids(db):
    facility_a = _org(db, "MUT-A")
    facility_c = _org(db, "MUT-C")
    facility_d = _org(db, "MUT-D")
    hidden = _transaction(db, facility_c, facility_d, "MUT-TX-001")
    user = _field_user(db, facility_a)
    service = TransactionService(db)

    with pytest.raises(NotFoundError):
        service.update_transaction(
            str(hidden.id), {"notes": "unauthorized mutation"}, current_user=user
        )
    with pytest.raises(NotFoundError):
        service.delete_transaction(str(hidden.id), current_user=user)

    db.refresh(hidden)
    assert hidden.notes == ""
    assert db.get(Transaction, hidden.id) is not None


def test_attachment_upload_and_download_reject_cross_facility_transaction(
    client, db, tmp_path, monkeypatch
):
    monkeypatch.setattr(attachments, "UPLOAD_DIR", tmp_path / "private-attachments")
    facility_a = _org(db, "ATT-A")
    facility_c = _org(db, "ATT-C")
    facility_d = _org(db, "ATT-D")
    hidden = _transaction(db, facility_c, facility_d, "ATT-TX-001")
    user = _field_user(db, facility_a)

    login = client.post(
        "/api/v1/auth/login",
        json={"username": user.username, "password": "Facility@123"},
    )
    assert login.status_code == 200
    token = login.json()["data"]["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    upload = client.post(
        "/api/attachments/upload",
        params={"transaction_id": str(hidden.id)},
        files={"file": ("secret.pdf", b"%PDF-1.7\\nsecret", "application/pdf")},
        headers=headers,
    )
    assert upload.status_code == 404
    assert db.query(Attachment).count() == 0

    private_dir = tmp_path / "private-attachments"
    private_dir.mkdir(parents=True, exist_ok=True)
    secret_file = private_dir / "existing-secret.pdf"
    secret_file.write_bytes(b"%PDF-1.7\\nsecret")
    attachment = Attachment(
        transaction_id=str(hidden.id),
        original_name="secret.pdf",
        storage_name="existing-secret.pdf",
        content_type="application/pdf",
        sha256_hash="0" * 64,
        size_bytes=secret_file.stat().st_size,
        path=str(secret_file.resolve()),
    )
    db.add(attachment)
    db.commit()

    download = client.get(
        f"/api/attachments/{attachment.id}/download", headers=headers
    )
    assert download.status_code == 404
    assert b"secret" not in download.content

def test_transaction_notifications_exclude_system_admin_and_include_scoped_users(db):
    from app.services.notification_service import transaction_notification_recipients

    root = _org(db, "NOTIFY-ROOT")
    sender = Organization(
        name="Notification sender",
        code="NOTIFY-SENDER",
        org_type="health_center",
        facility_level="primary",
        status="active",
        parent_organization_id=str(root.id),
    )
    receiver = Organization(
        name="Notification receiver",
        code="NOTIFY-RECEIVER",
        org_type="public_health_laboratory",
        facility_level="laboratory",
        status="active",
        parent_organization_id=str(root.id),
    )
    db.add_all([sender, receiver])
    db.flush()

    system_admin = User(
        username="notify-system-admin",
        full_name="System Admin",
        password_hash="not-used",
        role="admin",
        status="active",
    )
    facility_user = User(
        username="notify-facility-user",
        full_name="Facility User",
        password_hash="not-used",
        role="user",
        status="active",
        organization_id=str(sender.id),
    )
    supervisor = User(
        username="notify-supervisor",
        full_name="Supervisor",
        password_hash="not-used",
        role="supervisor",
        status="active",
        organization_id=str(root.id),
    )
    db.add_all([system_admin, facility_user, supervisor])
    db.flush()

    transaction = Transaction(
        transaction_no="TXN-NOTIFY-001",
        transaction_type="Sample Receipt",
        sender_organization_id=str(sender.id),
        receiver_organization_id=str(receiver.id),
        sender_name="Sender",
        receiver_name="Receiver",
        transaction_date="2026-06-01",
        status="draft",
    )
    db.add(transaction)
    db.flush()

    recipients = transaction_notification_recipients(db, transaction)
    assert str(system_admin.id) not in recipients
    assert str(facility_user.id) in recipients
    assert str(supervisor.id) in recipients

