from datetime import datetime
import re
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class SpecimenTypeCreate(BaseModel):
    code: str = Field(min_length=2, max_length=40, pattern=r"^[A-Z0-9_-]+$")
    name: str = Field(min_length=2, max_length=180)
    category: str = Field(default="general", max_length=80)
    matrix: str = Field(default="", max_length=80)
    container_type: str = Field(default="", max_length=120)
    transport_temp_min_c: float | None = None
    transport_temp_max_c: float | None = None
    max_transport_minutes: int | None = Field(default=None, ge=1, le=100000)
    requires_temperature_record: bool = False
    handling_instructions: str = Field(min_length=5, max_length=4000)
    acceptance_rules: dict[str, Any] = Field(default_factory=dict)

    @field_validator("transport_temp_max_c")
    @classmethod
    def validate_temperature_range(cls, value, info):
        minimum = info.data.get("transport_temp_min_c")
        if value is not None and minimum is not None and value < minimum:
            raise ValueError("الحد الأعلى للحرارة أقل من الحد الأدنى")
        return value

    @model_validator(mode="after")
    def validate_handling_policy(self):
        if not self.acceptance_rules:
            raise ValueError("يجب إدخال قواعد قبول معتمدة لنوع العينة")
        if (self.transport_temp_min_c is None) != (self.transport_temp_max_c is None):
            raise ValueError("يجب إدخال الحدين الأدنى والأعلى للحرارة معاً")
        if self.requires_temperature_record and (
            self.transport_temp_min_c is None or self.transport_temp_max_c is None
        ):
            raise ValueError("توثيق الحرارة يتطلب حدوداً دنيا وعليا معتمدة")
        return self


class SpecimenCreate(BaseModel):
    specimen_type_id: str
    origin_organization_id: str
    patient_ref: str = Field(min_length=3, max_length=120)
    order_ref: str = Field(default="", max_length=120)
    program_code: str = Field(default="", max_length=40)
    collected_at: datetime
    collected_by: str = Field(default="", max_length=120)
    priority: str = Field(default="routine", pattern=r"^(routine|urgent|critical)$")
    metadata: dict[str, Any] = Field(default_factory=dict)
    origin_device_id: str = Field(default="", max_length=100)
    idempotency_key: str = Field(min_length=16, max_length=160)

    @field_validator("patient_ref")
    @classmethod
    def validate_pseudonymous_reference(cls, value: str) -> str:
        normalized = value.strip()
        if not re.fullmatch(r"[A-Za-z]{2,10}-[A-Za-z0-9][A-Za-z0-9._:/-]{1,111}", normalized):
            raise ValueError("استخدم معرفاً مرجعياً مشفراً بصيغة رمز-معرف، وليس اسماً أو رقماً مباشراً")
        prefix = normalized.split("-", 1)[0].upper()
        allowed_prefixes = {"LOCAL", "SITE", "FACILITY", "PHC", "NBS", "LAB"}
        if prefix not in allowed_prefixes:
            raise ValueError(
                "يجب أن يبدأ المعرف المرجعي برمز مؤسسة معتمد مثل LOCAL أو SITE أو PHC أو NBS أو LAB"
            )
        opaque_suffix = normalized.split("-", 1)[1]
        if not any(character.isdigit() for character in opaque_suffix):
            raise ValueError("يجب أن يحتوي المعرف المرجعي على جزء رقمي؛ لا تستخدم اسماً أو وصفاً شخصياً")
        return normalized

    @field_validator("collected_at")
    @classmethod
    def require_timezone(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("وقت جمع العينة يجب أن يتضمن المنطقة الزمنية")
        return value


class SpecimenRouteCreate(BaseModel):
    sender_organization_id: str
    receiver_organization_id: str
    specimen_type_id: str | None = None
    program_code: str = Field(default="", max_length=40)


class ShipmentCreate(BaseModel):
    sender_organization_id: str
    receiver_organization_id: str
    specimen_ids: list[str] = Field(min_length=1, max_length=500)
    transport_mode: str = Field(default="", max_length=80)
    courier_name: str = Field(default="", max_length=160)
    seal_code: str = Field(default="", max_length=80)
    temperature_at_dispatch_c: float | None = None
    dispatched_at: datetime
    idempotency_key: str = Field(min_length=16, max_length=160)
    notes: str = Field(default="", max_length=2000)

    @field_validator("dispatched_at")
    @classmethod
    def require_timezone(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("وقت الإرسال يجب أن يتضمن المنطقة الزمنية")
        return value

    @field_validator("specimen_ids")
    @classmethod
    def reject_duplicates(cls, value: list[str]) -> list[str]:
        if len(value) != len(set(value)):
            raise ValueError("توجد عينات مكررة في الشحنة")
        return value


class ShipmentReceiptItem(BaseModel):
    specimen_id: str
    outcome: str = Field(pattern=r"^(received|damaged|rejected|missing)$")
    temperature_c: float | None = None
    condition_note: str = Field(default="", max_length=1000)
    reason: str = Field(default="", max_length=1000)


class ShipmentReceive(BaseModel):
    items: list[ShipmentReceiptItem] = Field(min_length=1, max_length=500)
    received_at: datetime
    temperature_at_receipt_c: float | None = None

    @field_validator("received_at")
    @classmethod
    def require_timezone(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("وقت الاستلام يجب أن يتضمن المنطقة الزمنية")
        return value

    @field_validator("items")
    @classmethod
    def reject_duplicate_items(cls, value: list[ShipmentReceiptItem]):
        ids = [item.specimen_id for item in value]
        if len(ids) != len(set(ids)):
            raise ValueError("توجد عينة مكررة في سجل الاستلام")
        return value


class SpecimenDecision(BaseModel):
    decision: str = Field(pattern=r"^(accepted|rejected|quarantined)$")
    reason: str = Field(default="", max_length=1000)
    idempotency_key: str | None = Field(default=None, min_length=8, max_length=128)


class FormTemplateCreate(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    code: str = Field(min_length=2, max_length=50, pattern=r"^[A-Z0-9_-]+$")
    title: str = Field(min_length=2, max_length=180)
    category: str = Field(default="general", max_length=80)
    schema_definition: dict[str, Any] = Field(
        default_factory=lambda: {"fields": []}, alias="schema"
    )
    organization_scope_id: str | None = None


class FormSubmissionCreate(BaseModel):
    template_id: str
    idempotency_key: str = Field(min_length=16, max_length=160)
    organization_id: str
    specimen_id: str | None = None
    payload: dict[str, Any] = Field(default_factory=dict)



class SpecimenTypeStatusUpdate(BaseModel):
    is_active: bool



class SpecimenRecoveryRequest(BaseModel):
    found_at_organization_id: str = Field(min_length=1, max_length=64)
    reason: str = Field(min_length=5, max_length=500)
    idempotency_key: str = Field(min_length=8, max_length=128)
