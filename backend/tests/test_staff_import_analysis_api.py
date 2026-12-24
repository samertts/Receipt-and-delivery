from io import BytesIO

from openpyxl import Workbook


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


def test_admin_can_analyze_staff_xlsx_without_returning_staff_rows(client, admin_token):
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
