"""Application service for specimen registration and its custody event."""

from __future__ import annotations

import json
import secrets
from datetime import datetime, timezone
from typing import Any

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError, NotFoundError, ValidationError
from app.domain.specimen_workflow import SpecimenStatus
from app.models.specimen import Specimen
from app.models.user import User
from app.repositories.specimen_repository import CustodyEventRepository, SpecimenRepository
from app.schemas.specimens import SpecimenCreate


FORBIDDEN_METADATA_KEY_PARTS = (
    "patient_name", "full_name", "mother_name", "father_name",
    "national_id", "identity_number", "phone", "email", "address",
)


def _utc_aware(value: datetime) -> datetime:
    if value.tzinfo is None or value.utcoffset() is None:
        raise ValidationError("الوقت يجب أن يتضمن المنطقة الزمنية")
    return value.astimezone(timezone.utc)


def _as_utc_aware(value: datetime) -> datetime:
    if value.tzinfo is None or value.utcoffset() is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


def _validate_metadata(metadata: dict[str, Any]) -> str:
    encoded = json.dumps(metadata, ensure_ascii=False, separators=(",", ":"))
    if len(encoded.encode("utf-8")) > 16_384:
        raise ValidationError("بيانات العينة الإضافية تتجاوز الحد المسموح")

    def walk_keys(value: Any) -> list[str]:
        found: list[str] = []
        if isinstance(value, dict):
            for key, child in value.items():
                found.append(str(key).casefold().replace("-", "_"))
                found.extend(walk_keys(child))
        elif isinstance(value, list):
            for child in value:
                found.extend(walk_keys(child))
        return found

    keys = walk_keys(metadata)
    if any(any(part in key for part in FORBIDDEN_METADATA_KEY_PARTS) for key in keys):
        raise ValidationError(
            "لا تخزن الاسم أو الهاتف أو الرقم الوطني أو العنوان داخل بيانات العينة؛ استخدم معرفاً مرجعياً"
        )
    return encoded


def _derived_key(*parts: str) -> str:
    import hashlib

    return hashlib.sha256(":".join(parts).encode("utf-8")).hexdigest()


def _same_payload(
    existing: Specimen,
    *,
    organization_id: str,
    payload: SpecimenCreate,
    collected_at: datetime,
    normalized_ref: str,
    normalized_order: str,
    normalized_program: str,
    metadata_json: str,
) -> bool:
    return (
        existing.origin_organization_id == organization_id
        and existing.specimen_type_id == payload.specimen_type_id
        and existing.patient_ref == normalized_ref
        and existing.order_ref == normalized_order
        and existing.program_code == normalized_program
        and _as_utc_aware(existing.collected_at) == collected_at
        and existing.collected_by == payload.collected_by.strip()
        and existing.priority == payload.priority
        and existing.metadata_json == metadata_json
        and existing.origin_device_id == payload.origin_device_id.strip()
    )


class SpecimenService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.specimens = SpecimenRepository(db)
        self.events = CustodyEventRepository(db)

    def list_specimens(
        self, *, scope: set[str], status: str, search: str, page: int, limit: int
    ) -> tuple[list[Specimen], int]:
        return self.specimens.list_visible(
            scope=scope, status=status, search=search, page=page, limit=limit
        )

    def get_specimen_by_barcode(self, barcode_value: str, scope: set[str]) -> Specimen:
        specimen = self.specimens.get_visible_by_barcode(barcode_value, scope)
        if not specimen:
            raise NotFoundError("رمز العينة غير موجود")
        return specimen

    def get_specimen_detail(
        self, specimen_id: str, scope: set[str]
    ) -> tuple[Specimen, list[Any]]:
        specimen = self.specimens.get_visible(specimen_id, scope)
        if not specimen:
            raise NotFoundError("العينة غير موجودة")
        return specimen, self.events.list_for_specimen(str(specimen.id))

    def register(
        self,
        *,
        payload: SpecimenCreate,
        organization_id: str,
        actor: User,
        request_id: str = "",
    ) -> Specimen:
        collected_at = _utc_aware(payload.collected_at)
        metadata_json = _validate_metadata(payload.metadata)
        normalized_program = payload.program_code.strip().upper()
        normalized_ref = payload.patient_ref.strip().upper()
        normalized_order = payload.order_ref.strip()
        existing = self.specimens.find_registration(payload.idempotency_key)
        if existing:
            if _same_payload(
                existing,
                organization_id=organization_id,
                payload=payload,
                collected_at=collected_at,
                normalized_ref=normalized_ref,
                normalized_order=normalized_order,
                normalized_program=normalized_program,
                metadata_json=metadata_json,
            ):
                return existing
            raise ConflictError("مفتاح تسجيل العينة مستخدم مع بيانات مختلفة")

        specimen_type = self.specimens.find_active_type(payload.specimen_type_id)
        if not specimen_type:
            raise NotFoundError("نوع العينة غير موجود أو غير فعال")
        now_aware = datetime.now(timezone.utc)
        if collected_at > now_aware:
            raise ValidationError("وقت جمع العينة لا يمكن أن يكون في المستقبل")

        now = now_aware.replace(tzinfo=None)
        status = SpecimenStatus.COLLECTED.value
        specimen = Specimen(
            specimen_no=f"SP-{now_aware:%y%m%d}-{secrets.token_hex(5).upper()}",
            barcode_token=secrets.token_urlsafe(24),
            registration_idempotency_key=payload.idempotency_key,
            specimen_type_id=str(specimen_type.id),
            origin_organization_id=organization_id,
            current_organization_id=organization_id,
            patient_ref=normalized_ref,
            order_ref=normalized_order,
            program_code=normalized_program,
            collected_at=collected_at,
            collected_by=payload.collected_by.strip(),
            status=status,
            priority=payload.priority,
            metadata_json=metadata_json,
            created_by=str(actor.id),
            origin_device_id=payload.origin_device_id.strip(),
        )
        self.specimens.add(specimen)
        try:
            self.specimens.flush()
            self.events.append(
                specimen=specimen,
                actor=actor,
                event_type="specimen_registered",
                from_state="none",
                to_state=status,
                idempotency_key=_derived_key(payload.idempotency_key, "registered"),
                occurred_at=now,
                to_org_id=organization_id,
                request_id=request_id,
            )
            self.specimens.commit()
        except IntegrityError as exc:
            self.specimens.rollback()
            duplicate = self.specimens.find_registration(payload.idempotency_key)
            if duplicate and _same_payload(
                duplicate,
                organization_id=organization_id,
                payload=payload,
                collected_at=collected_at,
                normalized_ref=normalized_ref,
                normalized_order=normalized_order,
                normalized_program=normalized_program,
                metadata_json=metadata_json,
            ):
                return duplicate
            if duplicate:
                raise ConflictError("مفتاح تسجيل العينة مستخدم مع بيانات مختلفة") from exc
            raise ConflictError("تعذر تسجيل العينة بسبب تعارض معرف؛ أعد المحاولة بمفتاح جديد") from exc
        self.specimens.refresh(specimen)
        return specimen
