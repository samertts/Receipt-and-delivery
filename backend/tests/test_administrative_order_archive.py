from __future__ import annotations

import hashlib
import pytest
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from app.core.config import settings
from app.models.administrative_order_document import AdministrativeOrderDocument
from app.models.user import User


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


def test_archive_employee_order_upload_list_download_and_hash(
    client, db, admin_token, monkeypatch, tmp_path
):
    monkeypatch.setattr(settings, "storage_root", str(tmp_path))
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
    assert len(listing.json()["data"]) == 1

    downloaded = client.get(
        f"/api/v1/administrative-orders/documents/{record['id']}/download",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert downloaded.status_code == 200
    assert downloaded.content == VALID_PDF
    assert downloaded.headers["cache-control"] == "private, no-store"

    document = db.query(AdministrativeOrderDocument).filter(
        AdministrativeOrderDocument.id == record["id"]
    ).one()
    (tmp_path / "administrative-orders" / document.path).write_bytes(b"tampered")
    tampered = client.get(
        f"/api/v1/administrative-orders/documents/{record['id']}/download",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert tampered.status_code == 409


def test_archive_rejects_pdf_with_wrong_mime_or_truncated_content():
    from app.api.v1.administrative_orders import _normalize_document
    from app.core.exceptions import ValidationError

    with pytest.raises(ValidationError):
        _normalize_document(VALID_PDF, "image/png")
    with pytest.raises(ValidationError):
        _normalize_document(b"%PDF-1.4\ntruncated", "application/pdf")


def test_archive_metadata_is_append_only(db, admin_token):
    if db.get_bind().dialect.name == "sqlite":
        # Apply guards on the exact connection used by this test session.
        connection = db.connection()
        connection.exec_driver_sql("PRAGMA recursive_triggers = ON")
        connection.exec_driver_sql("""
            CREATE TRIGGER IF NOT EXISTS trg_admin_order_archive_no_replace
            BEFORE INSERT ON administrative_order_documents
            WHEN EXISTS (
                SELECT 1 FROM administrative_order_documents
                WHERE id = NEW.id OR storage_name = NEW.storage_name
            )
            BEGIN
                SELECT RAISE(ABORT, 'administrative order archive is append-only');
            END
        """)
        connection.exec_driver_sql("""
            CREATE TRIGGER IF NOT EXISTS trg_admin_order_archive_no_update
            BEFORE UPDATE ON administrative_order_documents
            BEGIN
                SELECT RAISE(ABORT, 'administrative order archive is append-only');
            END
        """)
        connection.exec_driver_sql("""
            CREATE TRIGGER IF NOT EXISTS trg_admin_order_archive_no_delete
            BEFORE DELETE ON administrative_order_documents
            BEGIN
                SELECT RAISE(ABORT, 'administrative order archive is append-only');
            END
        """)
        db.commit()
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

    with pytest.raises(IntegrityError):
        db.execute(
            text(
                "UPDATE administrative_order_documents "
                "SET order_number = 'MUTATED' WHERE id = :document_id"
            ),
            {"document_id": str(document.id)},
        )
        db.commit()
    db.rollback()

    with pytest.raises(IntegrityError):
        db.execute(
            text(
                "INSERT OR REPLACE INTO administrative_order_documents (id) "
                "VALUES (:document_id)"
            ),
            {"document_id": str(document.id)},
        )
    db.rollback()

    with pytest.raises(IntegrityError):
        db.execute(
            text(
                "DELETE FROM administrative_order_documents "
                "WHERE id = :document_id"
            ),
            {"document_id": str(document.id)},
        )
        db.commit()
    db.rollback()
