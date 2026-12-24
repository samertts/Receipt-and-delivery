from io import BytesIO

import pytest
from openpyxl import Workbook

from app.services.staff_excel_assistant import (
    analyze_staff_workbook,
    normalize_header,
    suggest_column_mapping,
)


def test_arabic_header_normalization_is_stable():
    assert normalize_header("  أسم الموظف ـ ") == "اسم الموظف"
    assert normalize_header("الاختصاصُ المختبري") == "الاختصاص المختبري"


def test_assistant_maps_staff_headers_and_ignores_sensitive_columns():
    result = suggest_column_mapping([
        "اسم المختبري",
        "الرقم الوظيفي",
        "رمز المؤسسة",
        "رقم الهاتف",
    ])
    by_header = {item["source_header"]: item for item in result["columns"]}
    assert by_header["اسم المختبري"]["suggested_field"] == "full_name"
    assert by_header["الرقم الوظيفي"]["suggested_field"] == "employee_code"
    assert by_header["رمز المؤسسة"]["suggested_field"] == "organization_code"
    assert by_header["رقم الهاتف"]["status"] == "ignored_sensitive"
    assert result["requires_human_confirmation"] is True


def test_assistant_flags_duplicate_column_mapping_for_manual_review():
    result = suggest_column_mapping(["الاسم الكامل", "اسم الموظف"])
    assert all(item["status"] == "ambiguous_duplicate" for item in result["columns"])
    assert "full_name" in result["missing_required_fields"]


def test_workbook_analysis_returns_structure_not_staff_rows():
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "الملاكات"
    sheet.append(["الاسم الكامل", "الرقم الوظيفي", "رمز المؤسسة"])
    sheet.append(["موظف اختبار", "EMP-001", "LAB-001"])
    sheet.append(["موظف ثان", "EMP-002", "LAB-001"])
    stream = BytesIO()
    workbook.save(stream)
    stream.seek(0)

    result = analyze_staff_workbook(stream)

    assert result["sheet_name"] == "الملاكات"
    assert result["header_row"] == 1
    assert result["data_rows"] == 2
    assert result["staff_data_returned"] is False
    assert result["account_creation_performed"] is False
    assert result["mapping"]["missing_required_fields"] == []


def test_workbook_analysis_enforces_maximum_row_limit():
    workbook = Workbook()
    sheet = workbook.active
    sheet.append(["الاسم الكامل", "الرقم الوظيفي", "رمز المؤسسة"])
    sheet.append(["موظف اختبار", "EMP-001", "LAB-001"])
    sheet.append(["موظف ثان", "EMP-002", "LAB-001"])
    stream = BytesIO()
    workbook.save(stream)
    stream.seek(0)

    with pytest.raises(ValueError, match="الحد المسموح"):
        analyze_staff_workbook(stream, max_rows=1)
