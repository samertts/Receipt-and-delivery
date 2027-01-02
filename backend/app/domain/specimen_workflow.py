"""Fail-closed workflow rules for BLS-Track specimen custody."""

from __future__ import annotations

import hashlib
import json
import math
import re
from datetime import date, datetime
from enum import StrEnum
from typing import Any


class SpecimenStatus(StrEnum):
    COLLECTED = "collected"
    READY_FOR_DISPATCH = "ready_for_dispatch"
    IN_TRANSIT = "in_transit"
    RECEIVED = "received"
    ACCEPTED = "accepted"
    QUARANTINED = "quarantined"
    REJECTED = "rejected"
    MISSING = "missing"
    PROCESSING = "processing"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


ALLOWED_TRANSITIONS: dict[SpecimenStatus, frozenset[SpecimenStatus]] = {
    SpecimenStatus.COLLECTED: frozenset(
        {SpecimenStatus.READY_FOR_DISPATCH, SpecimenStatus.CANCELLED}
    ),
    SpecimenStatus.READY_FOR_DISPATCH: frozenset(
        {SpecimenStatus.IN_TRANSIT, SpecimenStatus.CANCELLED}
    ),
    SpecimenStatus.IN_TRANSIT: frozenset(
        {SpecimenStatus.RECEIVED, SpecimenStatus.MISSING, SpecimenStatus.QUARANTINED, SpecimenStatus.REJECTED}
    ),
    SpecimenStatus.RECEIVED: frozenset(
        {
            SpecimenStatus.READY_FOR_DISPATCH,
            SpecimenStatus.ACCEPTED,
            SpecimenStatus.REJECTED,
            SpecimenStatus.QUARANTINED,
        }
    ),
    SpecimenStatus.ACCEPTED: frozenset(
        {SpecimenStatus.READY_FOR_DISPATCH, SpecimenStatus.PROCESSING}
    ),
    SpecimenStatus.QUARANTINED: frozenset(
        {
            SpecimenStatus.READY_FOR_DISPATCH,
            SpecimenStatus.ACCEPTED,
            SpecimenStatus.REJECTED,
        }
    ),
    SpecimenStatus.REJECTED: frozenset(),
    SpecimenStatus.MISSING: frozenset({SpecimenStatus.QUARANTINED}),
    SpecimenStatus.PROCESSING: frozenset(
        {SpecimenStatus.COMPLETED, SpecimenStatus.REJECTED}
    ),
    SpecimenStatus.COMPLETED: frozenset(),
    SpecimenStatus.CANCELLED: frozenset(),
}


def validate_transition(
    current: str | SpecimenStatus,
    target: str | SpecimenStatus,
    reason: str = "",
) -> None:
    try:
        source = SpecimenStatus(current)
        destination = SpecimenStatus(target)
    except ValueError as exc:
        raise ValueError("حالة العينة غير معروفة") from exc
    if destination not in ALLOWED_TRANSITIONS[source]:
        raise ValueError(
            f"انتقال غير مسموح للعينة: {source.value} -> {destination.value}"
        )
    if destination in {
        SpecimenStatus.REJECTED,
        SpecimenStatus.MISSING,
        SpecimenStatus.QUARANTINED,
        SpecimenStatus.CANCELLED,
    } and not reason.strip():
        raise ValueError("سبب الإجراء مطلوب لهذه الحالة")


def validate_temperature(
    temperature_c: float | None,
    minimum_c: float | None,
    maximum_c: float | None,
    required: bool,
) -> bool:
    if temperature_c is None:
        if required:
            raise ValueError("درجة حرارة النقل مطلوبة لهذا النوع من العينات")
        return True
    if minimum_c is not None and temperature_c < minimum_c:
        return False
    if maximum_c is not None and temperature_c > maximum_c:
        return False
    return True


def validate_form_definition(schema: dict[str, Any]) -> None:
    if len(json.dumps(schema, ensure_ascii=False, separators=(",", ":")).encode("utf-8")) > 32768:
        raise ValueError("حجم تعريف النموذج يتجاوز 32 كيلوبايت")
    fields = schema.get("fields")
    if not isinstance(fields, list) or len(fields) > 100:
        raise ValueError("تعريف النموذج يجب أن يحتوي على قائمة حقول لا تتجاوز 100")
    seen: set[str] = set()
    allowed_types = {"text", "number", "date", "datetime", "boolean", "select"}
    forbidden_keys = (
        "patient_name", "child_name", "parent_name", "guardian_name",
        "full_name", "mother_name", "father_name", "national_id",
        "national_number", "identity_number", "phone", "mobile", "email",
        "contact", "address",
    )
    forbidden_labels = (
        "اسم المريض", "اسم الطفل", "اسم الأم", "اسم الاب", "اسم الأب",
        "اسم ولي الأمر", "الاسم", "الرقم الوطني", "رقم البطاقة الوطنية",
        "رقم الهوية", "رقم الهاتف", "الموبايل", "البريد الالكتروني", "العنوان",
    )
    for field in fields:
        if not isinstance(field, dict):
            raise ValueError("تعريف الحقل غير صالح")
        key = str(field.get("key", "")).strip()
        label = str(field.get("label", "")).strip()
        field_type = field.get("type")
        if (
            not re.fullmatch(r"[a-z][a-z0-9_]{0,63}", key)
            or key in seen
            or not label
            or len(label) > 120
        ):
            raise ValueError("مفتاح الحقل أو اسمه مفقود أو مكرر أو يتجاوز الحد")
        if any(part in key.casefold() for part in forbidden_keys) or any(
            part in label for part in forbidden_labels
        ):
            raise ValueError("لا يسمح بحقول هوية مباشرة؛ استخدم معرفاً مرجعياً")
        if field_type not in allowed_types:
            raise ValueError("نوع الحقل غير مدعوم")
        seen.add(key)
        if field_type == "select":
            options = field.get("options")
            if (
                not isinstance(options, list)
                or not options
                or len(options) > 100
                or any(
                    not isinstance(option, str) or not option.strip() or len(option) > 120
                    for option in options
                )
                or len(options) != len(set(options))
            ):
                raise ValueError("قائمة خيارات الحقل غير صالحة")
        if not isinstance(field.get("required", False), bool):
            raise ValueError("قيمة required غير صالحة")


def validate_form_payload(schema: dict[str, Any], payload: dict[str, Any]) -> None:
    fields = schema.get("fields", [])
    known = {item["key"]: item for item in fields}
    unknown = set(payload) - set(known)
    if unknown:
        raise ValueError("توجد حقول غير معرفة في إصدار النموذج")
    for key, definition in known.items():
        value = payload.get(key)
        if value is None or value == "":
            if definition.get("required", False):
                raise ValueError(f"الحقل مطلوب: {definition['label']}")
            continue
        kind = definition["type"]
        if kind == "text" and not isinstance(value, str):
            raise ValueError(f"قيمة الحقل غير صالحة: {definition['label']}")
        if kind == "number" and (isinstance(value, bool) or not isinstance(value, (int, float))):
            raise ValueError(f"قيمة الحقل غير رقمية: {definition['label']}")
        if kind == "boolean" and not isinstance(value, bool):
            raise ValueError(f"قيمة الحقل يجب أن تكون منطقية: {definition['label']}")
        if kind == "date":
            try:
                date.fromisoformat(str(value))
            except ValueError as exc:
                raise ValueError(f"التاريخ غير صالح: {definition['label']}") from exc
        if kind == "datetime":
            try:
                parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
                if parsed.tzinfo is None or parsed.utcoffset() is None:
                    raise ValueError("timezone required")
            except ValueError as exc:
                raise ValueError(f"التاريخ والوقت أو المنطقة الزمنية غير صالحة: {definition['label']}") from exc
        if kind == "number" and not math.isfinite(float(value)):
            raise ValueError(f"الرقم غير صالح: {definition['label']}")
        if kind == "text" and len(value) > 4000:
            raise ValueError(f"النص أطول من الحد المسموح: {definition['label']}")
        if kind == "select" and value not in definition.get("options", []):
            raise ValueError(f"اختيار غير صالح: {definition['label']}")


def event_digest(event: dict[str, Any], previous_hash: str = "") -> str:
    """Hash a canonical event document; this is tamper-evidence, not a signature."""
    canonical = json.dumps(
        {"previous_hash": previous_hash, "event": event},
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
    ).encode("utf-8")
    return hashlib.sha256(canonical).hexdigest()
