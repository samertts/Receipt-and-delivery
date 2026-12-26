from app.api.v1 import attachments


def _unwrap(body):
    return body.get("data", body)


def _create_transaction(client, token, organization_id):
    response = client.post(
        "/api/transactions",
        json={
            "transaction_type": "Sample Receipt",
            "sender_organization_id": organization_id,
            "receiver_organization_id": organization_id,
            "sender_name": "Sender",
            "receiver_name": "Receiver",
            "transaction_date": "2026-08-26",
            "status": "draft",
            "items": [{
                "sample_type": "Serum",
                "total_count": 1,
                "valid_count": 1,
                "damaged_count": 0,
                "rejected_count": 0,
                "nonconforming_count": 0,
                "transport_condition": "Good",
            }],
        },
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 201
    return _unwrap(response.json())["id"]


def test_upload_and_download_attachment_uses_validated_private_path(client, supervisor_token, db, tmp_path, monkeypatch):
    monkeypatch.setattr(attachments, "UPLOAD_DIR", tmp_path / "attachments")
    from app.models.organization import Organization
    root = db.query(Organization).filter(Organization.code == "BLS-TEST-ROOT").one()
    transaction_id = _create_transaction(client, supervisor_token, str(root.id))
    content = b"%PDF-1.7\nsecure test"

    upload = client.post(
        "/api/attachments/upload",
        params={"transaction_id": transaction_id},
        files={"file": ("report.pdf", content, "application/pdf")},
        headers={"Authorization": f"Bearer {supervisor_token}"},
    )

    assert upload.status_code == 200
    attachment_id = _unwrap(upload.json())["id"]
    downloaded = client.get(
        f"/api/attachments/{attachment_id}/download",
        headers={"Authorization": f"Bearer {supervisor_token}"},
    )
    assert downloaded.status_code == 200
    assert downloaded.content == content
    assert list((tmp_path / "attachments").glob("*.pdf"))


def test_upload_rejects_oversized_content_without_leaving_file(client, supervisor_token, db, tmp_path, monkeypatch):
    monkeypatch.setattr(attachments, "UPLOAD_DIR", tmp_path / "attachments")
    monkeypatch.setattr(attachments, "MAX_FILE_SIZE", 8)
    from app.models.organization import Organization
    root = db.query(Organization).filter(Organization.code == "BLS-TEST-ROOT").one()
    transaction_id = _create_transaction(client, supervisor_token, str(root.id))

    response = client.post(
        "/api/attachments/upload",
        params={"transaction_id": transaction_id},
        files={"file": ("large.pdf", b"%PDF-1.7\nX", "application/pdf")},
        headers={"Authorization": f"Bearer {supervisor_token}"},
    )

    assert response.status_code == 400
    assert not list((tmp_path / "attachments").glob("*"))



def test_attachment_upload_and_download_are_organization_scoped(
    client, db, tmp_path, monkeypatch
):
    from app.models.attachment import Attachment
    from app.models.organization import Organization
    from app.models.transaction import Transaction
    from app.models.user import User
    from app.services.security import hash_password

    monkeypatch.setattr(attachments, "UPLOAD_DIR", tmp_path / "attachments")
    permitted = Organization(
        name="Attachment Permitted Facility",
        code="ATTACH-PERMITTED",
        status="active",
    )
    outside = Organization(
        name="Attachment Outside Facility",
        code="ATTACH-OUTSIDE",
        status="active",
    )
    db.add_all([permitted, outside])
    db.flush()
    outside_transaction = Transaction(
        transaction_no="ATTACH-OUTSIDE-001",
        transaction_type="Specimen",
        sender_organization_id=str(outside.id),
        receiver_organization_id=str(outside.id),
        sender_name="Outside Sender",
        receiver_name="Outside Receiver",
        transaction_date="2026-12-24",
        status="draft",
    )
    db.add(outside_transaction)
    db.flush()

    stored_file = tmp_path / "attachments" / "outside.pdf"
    stored_file.parent.mkdir(parents=True)
    stored_file.write_bytes(b"%PDF-1.7\nprivate")
    attachment = Attachment(
        transaction_id=str(outside_transaction.id),
        original_name="outside.pdf",
        storage_name="outside.pdf",
        content_type="application/pdf",
        sha256_hash="0" * 64,
        size_bytes=16,
        path=str(stored_file),
    )
    supervisor = User(
        username="attachment-scope-supervisor",
        full_name="Attachment Scope Supervisor",
        password_hash=hash_password("AttachmentScope@123"),
        role="supervisor",
        status="active",
        organization_id=str(permitted.id),
    )
    db.add_all([attachment, supervisor])
    db.commit()

    login = client.post(
        "/api/v1/auth/login",
        json={
            "username": "attachment-scope-supervisor",
            "password": "AttachmentScope@123",
        },
    )
    assert login.status_code == 200
    token = login.json().get("data", login.json())["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    download = client.get(
        f"/api/attachments/{attachment.id}/download",
        headers=headers,
    )
    assert download.status_code == 404

    upload = client.post(
        "/api/attachments/upload",
        params={"transaction_id": str(outside_transaction.id)},
        files={"file": ("attempt.pdf", b"%PDF-1.7\nblocked", "application/pdf")},
        headers=headers,
    )
    assert upload.status_code == 404
    assert not list(attachments.UPLOAD_DIR.glob("upload-*"))


def test_system_admin_has_no_operational_attachment_scope(
    client, admin_token, db, tmp_path, monkeypatch
):
    from app.models.attachment import Attachment
    from app.models.organization import Organization
    from app.models.transaction import Transaction

    monkeypatch.setattr(attachments, "UPLOAD_DIR", tmp_path / "attachments")
    organization = Organization(
        name="Admin Isolation Facility",
        code="ADMIN-ATTACH-ISOLATION",
        status="active",
    )
    db.add(organization)
    db.flush()
    transaction = Transaction(
        transaction_no="ADMIN-ATTACH-ISOLATION-001",
        transaction_type="Specimen",
        sender_organization_id=str(organization.id),
        receiver_organization_id=str(organization.id),
        sender_name="Sender",
        receiver_name="Receiver",
        transaction_date="2026-12-25",
        status="draft",
    )
    db.add(transaction)
    db.flush()
    stored_file = tmp_path / "attachments" / "admin-scope.pdf"
    stored_file.parent.mkdir(parents=True)
    stored_file.write_bytes(b"%PDF-1.7\\nprivate")
    attachment = Attachment(
        transaction_id=str(transaction.id),
        original_name="admin-scope.pdf",
        storage_name="admin-scope.pdf",
        content_type="application/pdf",
        sha256_hash="0" * 64,
        size_bytes=16,
        path=str(stored_file),
    )
    db.add(attachment)
    db.commit()

    headers = {"Authorization": f"Bearer {admin_token}"}
    download = client.get(f"/api/attachments/{attachment.id}/download", headers=headers)
    upload = client.post(
        "/api/attachments/upload",
        params={"transaction_id": str(transaction.id)},
        files={"file": ("attempt.pdf", b"%PDF-1.7\\nblocked", "application/pdf")},
        headers=headers,
    )
    assert download.status_code == 404
    assert upload.status_code == 404
