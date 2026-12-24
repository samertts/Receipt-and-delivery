from __future__ import annotations

import base64
import hashlib
import json
import pytest
from sqlalchemy import delete, text, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from datetime import UTC, datetime

from app.core.config import settings
from app.models.administrative_order_document import AdministrativeOrderDocument
from app.models.audit_log import AuditLog
from app.models.organization import Organization
from app.models.user import User
from app.services.malware_scanner import MalwareDetected, ScanResult, ScannerUnavailable


VALID_PDF = b"%PDF-1.4\n1 0 obj<</Type/Catalog>>endobj\n%%EOF"


def _employee(db):
    employee = User(
        username="archive-employee",
        full_name="Archive Employee",
        password_hash="not-used",
        role="user",
        status="active",
    )
    db.add(employee)
    db.commit()
    return employee


def _configure_test_archive_security(monkeypatch, *, scan_required=True):
    keyring = json.dumps(
        {"test-v1": base64.b64encode(b"t" * 32).decode("ascii")}
    )
    monkeypatch.setattr(settings, "admin_order_encryption_keys", keyring)
    monkeypatch.setattr(settings, "admin_order_encryption_active_key_id", "test-v1")
    monkeypatch.setattr(settings, "malware_scan_required", scan_required)
    monkeypatch.setattr(settings, "clamav_host", "clamav")
    monkeypatch.setattr(settings, "clamav_port", 3310)


def test_archive_employee_order_upload_list_download_and_hash(
    client, db, admin_token, monkeypatch, tmp_path
):
    monkeypatch.setattr(settings, "storage_root", str(tmp_path))
    _configure_test_archive_security(monkeypatch, scan_required=True)
    from app.api.v1 import administrative_orders

    clean_result = ScanResult(
        engine_version="1.5.5",
        signature_database_version=30000,
        signature_database_date=datetime(2026, 12, 24, 11, 0, tzinfo=UTC),
        scanned_bytes=len(VALID_PDF),
    )
    monkeypatch.setattr(
        administrative_orders,
        "scan_payload",
        lambda payload, **kwargs: clean_result,
    )
    employee = _employee(db)
    response = client.post(
        f"/api/v1/administrative-orders/employees/{employee.id}",
        headers={"Authorization": f"Bearer {admin_token}"},
        data={
            "order_number": "123/2026",
            "order_date": "2026-12-24",
            "issuing_authority": "دائرة صحة بابل",
            "effective_date": "2026-12-25",
            "notes": "قرار نقل إداري",
        },
        files={"file": ("order.pdf", VALID_PDF, "application/pdf")},
    )
    assert response.status_code == 201
    record = response.json()["data"]
    assert record["order_number"] == "123/2026"
    assert record["sha256_hash"] == hashlib.sha256(VALID_PDF).hexdigest()

    listing = client.get(
        f"/api/v1/administrative-orders/employees/{employee.id}",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert listing.status_code == 200
    assert listing.headers["cache-control"] == "private, no-store"
    assert len(listing.json()["data"]) == 1
    employee_list_audit = db.query(AuditLog).filter(
        AuditLog.action_type == "administrative_order_employee_archive_listed"
    ).one()
    assert employee_list_audit.user_id == str(db.query(User).filter(User.username == "admin").one().id)
    assert str(employee.id) in employee_list_audit.changes_json

    downloaded = client.get(
        f"/api/v1/administrative-orders/documents/{record['id']}/download",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert downloaded.status_code == 200
    assert downloaded.content == VALID_PDF
    assert downloaded.headers["cache-control"] == "private, no-store"
    assert downloaded.headers["content-disposition"].startswith("attachment;")
    stored_document = db.query(AdministrativeOrderDocument).filter(
        AdministrativeOrderDocument.id == record["id"]
    ).one()
    encrypted_bytes = (tmp_path / "administrative-orders" / stored_document.path).read_bytes()
    assert encrypted_bytes.startswith(b"BLSA")
    assert encrypted_bytes != VALID_PDF
    assert db.query(AuditLog).filter(
        AuditLog.action_type == "administrative_order_downloaded"
    ).count() == 1

    document = db.query(AdministrativeOrderDocument).filter(
        AdministrativeOrderDocument.id == record["id"]
    ).one()
    (tmp_path / "administrative-orders" / document.path).write_bytes(b"tampered")
    tampered = client.get(
        f"/api/v1/administrative-orders/documents/{record['id']}/download",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert tampered.status_code == 409
    # Integrity failures are not recorded as successful downloads.
    assert db.query(AuditLog).filter(
        AuditLog.action_type == "administrative_order_downloaded"
    ).count() == 1


def test_organization_archive_list_read_is_audited(client, db, admin_token):
    organization = Organization(
        name="Archive Test Organization",
        code="ARCHIVE-TEST-ORG",
        org_type="health_center",
        status="active",
    )
    db.add(organization)
    db.commit()

    response = client.get(
        f"/api/v1/administrative-orders/organizations/{organization.id}",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert response.status_code == 200
    assert response.headers["cache-control"] == "private, no-store"
    assert response.json()["data"] == []

    admin = db.query(User).filter(User.username == "admin").one()
    audit = db.query(AuditLog).filter(
        AuditLog.action_type == "administrative_order_organization_archive_listed"
    ).one()
    assert audit.user_id == str(admin.id)
    assert str(organization.id) in audit.changes_json
    assert '"document_count": 0' in audit.changes_json



def test_archive_upload_rejects_malware_without_persisting_file(
    client, db, admin_token, monkeypatch, tmp_path
):
    from app.api.v1 import administrative_orders

    monkeypatch.setattr(settings, "storage_root", str(tmp_path))
    _configure_test_archive_security(monkeypatch, scan_required=True)
    employee = _employee(db)

    def infected_scan(payload, **kwargs):
        raise MalwareDetected("Eicar-Test-Signature")

    monkeypatch.setattr(administrative_orders, "scan_payload", infected_scan)
    response = client.post(
        f"/api/v1/administrative-orders/employees/{employee.id}",
        headers={"Authorization": f"Bearer {admin_token}"},
        data={
            "order_number": "MALWARE/2026",
            "order_date": "2026-12-24",
            "issuing_authority": "دائرة صحة بابل",
        },
        files={"file": ("order.pdf", VALID_PDF, "application/pdf")},
    )

    assert response.status_code == 422
    assert db.query(AdministrativeOrderDocument).count() == 0
    assert not (tmp_path / "administrative-orders").exists()
    assert db.query(AuditLog).filter(
        AuditLog.action_type == "administrative_order_upload_blocked_malware"
    ).count() == 1


def test_archive_upload_fails_closed_when_scanner_unavailable(
    client, db, admin_token, monkeypatch, tmp_path
):
    from app.api.v1 import administrative_orders

    monkeypatch.setattr(settings, "storage_root", str(tmp_path))
    _configure_test_archive_security(monkeypatch, scan_required=True)
    employee = _employee(db)

    def unavailable_scan(payload, **kwargs):
        raise ScannerUnavailable("ClamAV service is unreachable")

    monkeypatch.setattr(administrative_orders, "scan_payload", unavailable_scan)
    response = client.post(
        f"/api/v1/administrative-orders/employees/{employee.id}",
        headers={"Authorization": f"Bearer {admin_token}"},
        data={
            "order_number": "OFFLINE/2026",
            "order_date": "2026-12-24",
            "issuing_authority": "دائرة صحة بابل",
        },
        files={"file": ("order.pdf", VALID_PDF, "application/pdf")},
    )

    assert response.status_code == 503
    assert db.query(AdministrativeOrderDocument).count() == 0
    assert not (tmp_path / "administrative-orders").exists()
    assert db.query(AuditLog).filter(
        AuditLog.action_type == "administrative_order_upload_blocked_scanner_unavailable"
    ).count() == 1


def test_archive_upload_fails_closed_without_encryption_keyring(
    client, db, admin_token, monkeypatch, tmp_path
):
    monkeypatch.setattr(settings, "storage_root", str(tmp_path))
    monkeypatch.setattr(settings, "admin_order_encryption_keys", "")
    monkeypatch.setattr(settings, "admin_order_encryption_active_key_id", "")
    employee = _employee(db)
    response = client.post(
        f"/api/v1/administrative-orders/employees/{employee.id}",
        headers={"Authorization": f"Bearer {admin_token}"},
        data={
            "order_number": "NO-KEY/2026",
            "order_date": "2026-12-24",
            "issuing_authority": "دائرة صحة بابل",
        },
        files={"file": ("order.pdf", VALID_PDF, "application/pdf")},
    )
    assert response.status_code == 503
    assert db.query(AdministrativeOrderDocument).count() == 0
    assert not (tmp_path / "administrative-orders").exists()


def test_archive_rejects_pdf_with_wrong_mime_or_truncated_content():
    from app.api.v1.administrative_orders import _normalize_document
    from app.core.exceptions import ValidationError

    with pytest.raises(ValidationError):
        _normalize_document(VALID_PDF, "image/png")
    with pytest.raises(ValidationError):
        _normalize_document(b"%PDF-1.4\ntruncated", "application/pdf")


def test_archive_metadata_is_append_only(db, admin_token):
    if db.get_bind().dialect.name == "sqlite":
        # Assert the model's create_all hooks installed the guards; do not
        # create them here, otherwise this test could mask a broken schema.
        trigger_names = {
            row[0]
            for row in db.execute(
                text("SELECT name FROM sqlite_master WHERE type = 'trigger' "
                     "AND tbl_name = 'administrative_order_documents'")
            ).all()
        }
        assert {
            "trg_admin_order_archive_no_update",
            "trg_admin_order_archive_no_delete",
            "trg_admin_order_archive_no_replace",
        }.issubset(trigger_names)

    employee = _employee(db)
    from datetime import date

    document = AdministrativeOrderDocument(
        target_type="employee",
        employee_id=str(employee.id),
        organization_id=None,
        order_number="LOCK/1",
        order_date=date(2026, 12, 24),
        issuing_authority="Test Authority",
        effective_date=None,
        notes="",
        original_name="order.pdf",
        storage_name="append-only-test.pdf",
        content_type="application/pdf",
        sha256_hash="a" * 64,
        size_bytes=len(VALID_PDF),
        path="/tmp/append-only-test.pdf",
        uploaded_by_user_id="",
    )
    admin = db.query(User).filter(User.username == "admin").one()
    document.uploaded_by_user_id = str(admin.id)
    db.add(document)
    db.commit()

    # Use typed SQLAlchemy expressions so UUID values are bound using the
    # dialect's UUID processor rather than raw DBAPI string formatting.
    assert db.query(AdministrativeOrderDocument).filter(
        AdministrativeOrderDocument.id == str(document.id)
    ).one_or_none() is not None

    with pytest.raises(IntegrityError):
        db.execute(
            update(AdministrativeOrderDocument)
            .where(AdministrativeOrderDocument.id == str(document.id))
            .values(order_number="MUTATED")
        )
    db.rollback()

    if db.get_bind().dialect.name == "sqlite":
        # Verify the conflict guard with SQLite's default recursive-trigger mode.
        db.connection().exec_driver_sql("PRAGMA recursive_triggers = OFF")
        with pytest.raises(IntegrityError):
            db.execute(
                sqlite_insert(AdministrativeOrderDocument.__table__)
                .values(
                    id=str(document.id),
                    created_at=document.created_at,
                    updated_at=document.updated_at,
                    target_type=document.target_type,
                    employee_id=document.employee_id,
                    organization_id=document.organization_id,
                    order_number="REPLACEMENT",
                    order_date=document.order_date,
                    issuing_authority=document.issuing_authority,
                    effective_date=document.effective_date,
                    notes=document.notes,
                    original_name=document.original_name,
                    storage_name=document.storage_name,
                    content_type=document.content_type,
                    sha256_hash=document.sha256_hash,
                    size_bytes=document.size_bytes,
                    path=document.path,
                    uploaded_by_user_id=document.uploaded_by_user_id,
                )
                .prefix_with("OR REPLACE")
            )
        db.rollback()
        preserved = db.get(AdministrativeOrderDocument, str(document.id))
        assert preserved is not None
        assert preserved.order_number == "LOCK/1"

    with pytest.raises(IntegrityError):
        db.execute(
            delete(AdministrativeOrderDocument).where(
                AdministrativeOrderDocument.id == str(document.id)
            )
        )
    db.rollback()

def test_archive_upload_fails_closed_in_deployed_environment_without_scanner(
    monkeypatch,
):
    from fastapi import HTTPException

    from app.api.v1.administrative_orders import _assert_archive_security_ready

    monkeypatch.setattr(settings, "environment", "production")
    with pytest.raises(HTTPException) as error:
        _assert_archive_security_ready()
    assert error.value.status_code == 503

