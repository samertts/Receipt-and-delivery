from io import BytesIO
import zipfile

from openpyxl import Workbook

from app.models.audit_log import AuditLog
from app.models.user import User


def _workbook_bytes():
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "الملاكات"
    sheet.append(["الاسم الكامل", "الرقم الوظيفي", "رمز المؤسسة", "العنوان الوظيفي"])
    sheet.append(["اسم تجريبي لا يجب إرجاعه", "EMP-100", "LAB-01", "مختبري"])
    stream = BytesIO()
    workbook.save(stream)
    stream.seek(0)
    return stream.getvalue()


def _workbook_with_external_link():
    source = BytesIO(_workbook_bytes())
    target = BytesIO()
    with zipfile.ZipFile(source, "r") as original, zipfile.ZipFile(target, "w") as modified:
        for entry in original.infolist():
            modified.writestr(entry.filename, original.read(entry.filename))
        modified.writestr(
            "xl/externalLinks/externalLink1.xml",
            b'<externalLink xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"/>',
        )
    target.seek(0)
    return target.getvalue()


def test_admin_can_analyze_staff_xlsx_without_returning_staff_rows(client, admin_token, db):
    response = client.post(
        "/api/users/import/analysis",
        files={"file": ("staff.xlsx", _workbook_bytes(), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")},
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert response.status_code == 200
    payload = response.json()["data"]
    assert payload["sheet_name"] == "الملاكات"
    assert payload["data_rows"] == 1
    assert payload["staff_data_returned"] is False
    assert payload["account_creation_performed"] is False
    assert "اسم تجريبي لا يجب إرجاعه" not in str(payload)
    assert "filename" not in payload

    admin = db.query(User).filter(User.username == "admin").one()
    audit = (
        db.query(AuditLog)
        .filter(
            AuditLog.user_id == str(admin.id),
            AuditLog.action_type == "staff_workbook_analysis",
        )
        .order_by(AuditLog.created_at.desc(), AuditLog.id.desc())
        .first()
    )
    assert audit is not None
    assert '"file_size_bytes":' in audit.details
    assert '"sha256":' in audit.details
    assert "اسم تجريبي لا يجب إرجاعه" not in audit.details


def test_staff_xlsx_analysis_fails_closed_when_audit_write_fails(
    client, admin_token, monkeypatch
):
    import pytest
    from app.api.v1 import users as users_api

    def fail_audit(**kwargs):
        raise RuntimeError("audit store unavailable")

    monkeypatch.setattr(users_api, "log_audit", fail_audit)
    with pytest.raises(RuntimeError, match="audit store unavailable"):
        client.post(
            "/api/users/import/analysis",
            files={"file": ("staff.xlsx", _workbook_bytes(), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")},
            headers={"Authorization": f"Bearer {admin_token}"},
        )


def test_staff_xlsx_analysis_requires_management_permission(client, user_token):
    response = client.post(
        "/api/users/import/analysis",
        files={"file": ("staff.xlsx", _workbook_bytes(), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")},
        headers={"Authorization": f"Bearer {user_token}"},
    )
    assert response.status_code == 403


def test_staff_xlsx_analysis_rejects_macro_and_legacy_extensions(client, admin_token):
    response = client.post(
        "/api/users/import/analysis",
        files={"file": ("staff.xlsm", _workbook_bytes(), "application/vnd.ms-excel.sheet.macroEnabled.12")},
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert response.status_code == 422


def test_staff_xlsx_analysis_rejects_external_workbook_links(client, admin_token):
    response = client.post(
        "/api/users/import/analysis",
        files={"file": ("staff.xlsx", _workbook_with_external_link(), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")},
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert response.status_code == 422


def _workbook_with_malformed_xml():
    source = BytesIO(_workbook_bytes())
    target = BytesIO()
    with zipfile.ZipFile(source, "r") as original, zipfile.ZipFile(target, "w") as modified:
        for entry in original.infolist():
            payload = original.read(entry.filename)
            if entry.filename == "xl/workbook.xml":
                payload = b"<workbook><sheets><sheet></workbook>"
            modified.writestr(entry, payload)
    target.seek(0)
    return target.getvalue()


def test_staff_xlsx_analysis_rejects_malformed_workbook_xml(client, admin_token):
    response = client.post(
        "/api/users/import/analysis",
        files={"file": ("staff.xlsx", _workbook_with_malformed_xml(), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")},
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert response.status_code == 422


def test_staff_xlsx_analysis_rejects_invalid_xlsx_package(client, admin_token):
    response = client.post(
        "/api/users/import/analysis",
        files={"file": ("staff.xlsx", b"not an xlsx archive", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")},
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert response.status_code == 422
