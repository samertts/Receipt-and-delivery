"""Lightweight, offline-first staff spreadsheet column assistant.

This module suggests column mappings only. It never creates accounts, changes
permissions, or approves staff identities.
"""
from __future__ import annotations

import re
import unicodedata
from difflib import SequenceMatcher
from typing import Any, BinaryIO

from openpyxl import load_workbook

FIELD_SYNONYMS: dict[str, tuple[str, ...]] = {
    "full_name": (
        "الاسم الكامل", "اسم الموظف", "اسم المختبري", "الاسم الثلاثي",
        "اسم المنتسب", "full name", "employee name", "staff name",
    ),
    "employee_code": (
        "الرقم الوظيفي", "رقم الموظف", "كود الموظف", "رمز الموظف",
        "رقم الملاك", "employee code", "employee number", "staff number",
    ),
    "designation": (
        "العنوان الوظيفي", "المسمى الوظيفي", "الدرجة الوظيفية",
        "job title", "designation",
    ),
    "specialty": (
        "الاختصاص", "التخصص", "الاختصاص المختبري", "specialty",
        "laboratory specialty", "profession",
    ),
    "organization_code": (
        "رمز المؤسسة", "رمز الدائرة", "رمز المختبر", "رمز المركز",
        "كود المؤسسة", "organization code", "facility code", "lab code",
    ),
    "username": (
        "اسم المستخدم", "اسم الدخول", "username", "login name",
    ),
}

SENSITIVE_HEADER_TERMS = (
    "الرقم الوطني", "رقم البطاقة الوطنية", "رقم الهوية",
    "رقم الهاتف", "الهاتف الشخصي", "mobile", "phone",
    "البريد الالكتروني", "email", "e-mail", "العنوان الشخصي",
    "عنوان السكن", "مكان السكن", "home address", "address",
    "national id", "identity number", "date of birth", "تاريخ الميلاد",
)
REQUIRED_FIELDS = ("full_name", "employee_code", "organization_code")
MAX_WORKBOOK_ROWS = 20_000
HEADER_SCAN_ROWS = 10
HIGH_CONFIDENCE = 0.94


def normalize_header(value: Any) -> str:
    """Normalize Arabic/English headings without changing the source workbook."""
    raw = str(value or "").strip().casefold()
    raw = raw.replace("ـ", "")
    raw = raw.translate(str.maketrans({
        "أ": "ا", "إ": "ا", "آ": "ا", "ى": "ي",
        "ؤ": "و", "ئ": "ي", "ة": "ه",
    }))
    raw = "".join(
        char for char in raw
        if unicodedata.category(char) not in {"Mn", "Me", "Cf"}
    )
    raw = re.sub(r"[^0-9a-z\u0600-\u06ff]+", " ", raw)
    return " ".join(raw.split())


_NORMALIZED_SYNONYMS = {
    field: tuple(normalize_header(alias) for alias in aliases)
    for field, aliases in FIELD_SYNONYMS.items()
}
_NORMALIZED_SENSITIVE = tuple(normalize_header(term) for term in SENSITIVE_HEADER_TERMS)


def _is_sensitive_header(normalized: str) -> bool:
    return any(term and term in normalized for term in _NORMALIZED_SENSITIVE)


def _field_score(normalized: str, aliases: tuple[str, ...]) -> float:
    if not normalized:
        return 0.0
    best = 0.0
    for alias in aliases:
        if normalized == alias:
            return 1.0
        if len(alias) >= 6 and (alias in normalized or normalized in alias):
            best = max(best, 0.91)
        best = max(best, SequenceMatcher(None, normalized, alias).ratio())
    return best


def suggest_column_mapping(headers: list[Any]) -> dict[str, Any]:
    """Return conservative mapping suggestions with explicit review confidence."""
    candidates: list[dict[str, Any]] = []
    for index, header in enumerate(headers):
        raw = str(header or "").strip()
        normalized = normalize_header(raw)
        if not normalized:
            candidates.append({
                "column_index": index, "source_header": raw,
                "suggested_field": None, "confidence": 0.0,
                "status": "empty",
            })
            continue
        if _is_sensitive_header(normalized):
            candidates.append({
                "column_index": index, "source_header": raw,
                "suggested_field": None, "confidence": 1.0,
                "status": "ignored_sensitive",
            })
            continue
        ranked = sorted(
            (
                (_field_score(normalized, aliases), field)
                for field, aliases in _NORMALIZED_SYNONYMS.items()
            ),
            reverse=True,
        )
        confidence, field = ranked[0]
        runner_up = ranked[1][0] if len(ranked) > 1 else 0.0
        if confidence < 0.72 or confidence - runner_up < 0.06:
            candidates.append({
                "column_index": index, "source_header": raw,
                "suggested_field": field if confidence >= 0.72 else None,
                "confidence": round(confidence, 3),
                "status": "needs_review" if confidence >= 0.72 else "unmapped",
            })
        else:
            candidates.append({
                "column_index": index, "source_header": raw,
                "suggested_field": field,
                "confidence": round(confidence, 3),
                "status": "matched" if confidence >= HIGH_CONFIDENCE else "needs_review",
            })

    field_columns: dict[str, list[int]] = {}
    for item in candidates:
        field = item.get("suggested_field")
        if field and item["status"] in {"matched", "needs_review"}:
            field_columns.setdefault(field, []).append(item["column_index"])
    for field, indexes in field_columns.items():
        if len(indexes) > 1:
            for item in candidates:
                if item["column_index"] in indexes:
                    item["status"] = "ambiguous_duplicate"
                    item["confidence"] = min(item["confidence"], 0.5)

    confident_fields = {
        item["suggested_field"]
        for item in candidates
        if item["status"] == "matched"
    }
    return {
        "columns": candidates,
        "required_fields": list(REQUIRED_FIELDS),
        "missing_required_fields": [
            field for field in REQUIRED_FIELDS if field not in confident_fields
        ],
        "requires_human_confirmation": True,
        "engine": "offline-rules-and-fuzzy-header-match",
    }


def analyze_staff_workbook(
    source: BinaryIO,
    *,
    sheet_name: str | None = None,
    max_rows: int = MAX_WORKBOOK_ROWS,
) -> dict[str, Any]:
    """Analyze workbook shape and suggest mapping without returning staff row data."""
    workbook = load_workbook(source, read_only=True, data_only=True, keep_links=False)
    try:
        if not workbook.sheetnames:
            raise ValueError("ملف Excel لا يحتوي على أوراق عمل")
        worksheet = workbook[sheet_name] if sheet_name in workbook.sheetnames else workbook.active
        best: tuple[int, int, list[Any]] | None = None
        for row_number, row in enumerate(
            worksheet.iter_rows(min_row=1, max_row=HEADER_SCAN_ROWS, values_only=True),
            start=1,
        ):
            headers = list(row)
            mapping = suggest_column_mapping(headers)
            matched = sum(
                1 for column in mapping["columns"]
                if column["status"] == "matched"
            )
            if best is None or matched > best[0]:
                best = (matched, row_number, headers)
        if best is None or best[0] < 2:
            raise ValueError("لم يتم التعرف على صف عناوين واضح؛ حدد عناوين الأعمدة أولاً")

        matched_count, header_row, headers = best
        mapping = suggest_column_mapping(headers)
        non_empty_rows = 0
        physical_last_row = worksheet.max_row or header_row
        if physical_last_row - header_row > max_rows:
            raise ValueError(f"عدد الصفوف يتجاوز الحد المسموح ({max_rows})")
        for row in worksheet.iter_rows(
            min_row=header_row + 1,
            max_row=min(physical_last_row, header_row + max_rows),
            values_only=True,
        ):
            if any(value not in (None, "") for value in row):
                non_empty_rows += 1
        return {
            "sheet_name": worksheet.title,
            "header_row": header_row,
            "data_rows": non_empty_rows,
            "mapping": mapping,
            "staff_data_returned": False,
            "account_creation_performed": False,
        }
    finally:
        workbook.close()
