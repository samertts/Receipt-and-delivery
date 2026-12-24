from __future__ import annotations

import hashlib
import io
import json
import secrets
from datetime import date, datetime, time, timedelta, timezone
from typing import Any
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, Query, Request
from fastapi.responses import Response
from sqlalchemy import func, or_
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
import barcode
import qrcode
from barcode.writer import ImageWriter
from reportlab.lib.units import mm
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas

from app.api.deps import require_permission
from app.core.config import settings
from app.core.audit import log_audit
from app.core.exceptions import ConflictError, ForbiddenError, NotFoundError, ValidationError
from app.db.session import get_db
from app.domain.specimen_workflow import (
    SpecimenStatus,
    event_digest,
    validate_form_definition,
    validate_form_payload,
    validate_temperature,
    validate_transition,
)
from app.models.custody_event import CustodyEvent
from app.models.organization import Organization
from app.models.specimen import (
    FormSubmission,
    FormTemplate,
    ShipmentItem,
    Specimen,
    SpecimenRoute,
    SpecimenShipment,
    SpecimenType,
)
from app.models.user import User
from app.services.shipment_receipt_pdf import generate_shipment_receipt_pdf
from app.services.organization_access import (
    organization_ancestors,
    organization_descendants,
    organization_scope as _organization_scope,
    data_access_scope as _data_access_scope,
    require_organization_access as _require_org_access,
)
from app.core.rbac import has_permission
from app.schemas.specimens import (
    FormSubmissionCreate,
    FormTemplateCreate,
    ShipmentCreate,
    ShipmentReceive,
    SpecimenRouteCreate,
    SpecimenCreate,
    SpecimenDecision,
    SpecimenTypeCreate,
    SpecimenTypeStatusUpdate,
    SpecimenRecoveryRequest,
)

router = APIRouter(prefix="/bls", tags=["BLS-Track"])

FORBIDDEN_METADATA_KEY_PARTS = (
    "patient_name", "full_name", "mother_name", "father_name",
    "national_id", "identity_number", "phone", "email", "address",
)


def _derived_key(*parts: str) -> str:
    raw = ":".join(parts).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def _utc_aware(value: datetime) -> datetime:
    if value.tzinfo is None or value.utcoffset() is None:
        raise ValidationError("الوقت يجب أن يتضمن المنطقة الزمنية")
    return value.astimezone(timezone.utc)


def _as_utc_aware(value: datetime) -> datetime:
    """Normalize DB datetimes too; SQLite drops timezone metadata in tests."""
    if value.tzinfo is None or value.utcoffset() is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


def _utc_naive(value: datetime) -> datetime:
    """UTC-naive representation required by the legacy custody-event table."""
    return _utc_aware(value).replace(tzinfo=None)


def _iso_utc(value: datetime) -> str:
    return _as_utc_aware(value).isoformat()


def _is_laboratory(organization: Organization | None) -> bool:
    if organization is None:
        return False
    org_type = (organization.org_type or "").casefold()
    facility_level = (organization.facility_level or "").casefold()
    return (
        facility_level in {"laboratory", "lab"}
        or org_type in {
            "laboratory", "lab", "public_health_laboratory", "medical_laboratory"
        }
    )


def _specimen_scope_clause(db: Session, organization_ids: set[str]):
    """A facility retains visibility of specimens it handled in the custody chain."""
    if not organization_ids:
        return or_(Specimen.origin_organization_id.is_(None))
    historical_event_ids = db.query(CustodyEvent.sample_id).filter(
        or_(
            CustodyEvent.from_organization_id.in_(organization_ids),
            CustodyEvent.to_organization_id.in_(organization_ids),
        )
    )
    shipment_specimen_ids = (
        db.query(ShipmentItem.specimen_id)
        .join(
            SpecimenShipment,
            ShipmentItem.shipment_id == SpecimenShipment.id,
        )
        .filter(
            or_(
                SpecimenShipment.sender_organization_id.in_(organization_ids),
                SpecimenShipment.receiver_organization_id.in_(organization_ids),
            )
        )
    )
    return or_(
        Specimen.origin_organization_id.in_(organization_ids),
        Specimen.current_organization_id.in_(organization_ids),
        Specimen.id.in_(historical_event_ids),
        Specimen.id.in_(shipment_specimen_ids),
    )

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


def _append_event(
    db: Session,
    *,
    specimen: Specimen,
    actor: User,
    event_type: str,
    from_state: str,
    to_state: str,
    idempotency_key: str,
    occurred_at: datetime,
    shipment_id: str | None = None,
    from_org_id: str | None = None,
    to_org_id: str | None = None,
    reason: str = "",
    metadata: dict[str, Any] | None = None,
) -> CustodyEvent:
    def matches_existing(row: CustodyEvent) -> bool:
        try:
            existing_metadata = json.loads(row.metadata_json or "{}")
        except (TypeError, json.JSONDecodeError):
            return False
        return (
            row.sample_id == str(specimen.id)
            and row.actor_id == str(actor.id)
            and row.event_type == event_type
            and row.from_state == from_state
            and row.to_state == to_state
            and row.shipment_id == shipment_id
            and row.from_organization_id == from_org_id
            and row.to_organization_id == to_org_id
            and row.occurred_at == occurred_at
            and row.reason == reason
            and existing_metadata == (metadata or {})
        )

    duplicate = (
        db.query(CustodyEvent)
        .filter(CustodyEvent.idempotency_key == idempotency_key)
        .first()
    )
    if duplicate:
        if matches_existing(duplicate):
            return duplicate
        raise ConflictError("مفتاح العملية مستخدم سابقاً لحدث مختلف")
    previous = (
        db.query(CustodyEvent)
        .filter(CustodyEvent.sample_id == str(specimen.id))
        .order_by(CustodyEvent.created_at.desc(), CustodyEvent.id.desc())
        .first()
    )
    previous_hash = previous.event_hash if previous else ""
    event_body = {
        "specimen_id": str(specimen.id),
        "event_type": event_type,
        "actor_id": str(actor.id),
        "from_state": from_state,
        "to_state": to_state,
        "occurred_at_utc": occurred_at.isoformat(),
        "shipment_id": shipment_id or "",
        "from_organization_id": from_org_id or "",
        "to_organization_id": to_org_id or "",
        "reason": reason,
        "metadata": metadata or {},
    }
    event = CustodyEvent(
        sample_id=str(specimen.id),
        shipment_id=shipment_id,
        from_organization_id=from_org_id,
        to_organization_id=to_org_id,
        actor_id=str(actor.id),
        event_type=event_type,
        from_state=from_state,
        to_state=to_state,
        occurred_at=occurred_at,
        idempotency_key=idempotency_key,
        reason=reason,
        previous_event_hash=previous_hash,
        event_hash=event_digest(event_body, previous_hash),
        metadata_json=json.dumps(metadata or {}, ensure_ascii=False),
    )
    try:
        with db.begin_nested():
            db.add(event)
            db.flush()
    except IntegrityError as exc:
        duplicate = (
            db.query(CustodyEvent)
            .filter(CustodyEvent.idempotency_key == idempotency_key)
            .first()
        )
        if duplicate:
            if matches_existing(duplicate):
                return duplicate
            raise ConflictError("مفتاح العملية مستخدم بالتزامن لحدث مختلف") from exc
        raise
    return event


def _specimen_dict(specimen: Specimen) -> dict[str, Any]:
    return {
        "id": str(specimen.id),
        "specimen_no": specimen.specimen_no,
        "barcode_token": specimen.barcode_token,
        "specimen_type_id": specimen.specimen_type_id,
        "origin_organization_id": specimen.origin_organization_id,
        "current_organization_id": specimen.current_organization_id,
        "patient_ref": specimen.patient_ref,
        "order_ref": specimen.order_ref,
        "program_code": specimen.program_code,
        "collected_at": _iso_utc(specimen.collected_at),
        "status": specimen.status,
        "priority": specimen.priority,
        "created_at": specimen.created_at.isoformat(),
    }


def _shipment_dict(db: Session, shipment: SpecimenShipment) -> dict[str, Any]:
    items = (
        db.query(ShipmentItem)
        .filter(ShipmentItem.shipment_id == str(shipment.id))
        .order_by(ShipmentItem.created_at.asc())
        .all()
    )
    specimen_info = {
        str(row.id): {"specimen_no": row.specimen_no, "specimen_type_id": row.specimen_type_id}
        for row in db.query(Specimen).filter(
            Specimen.id.in_([item.specimen_id for item in items])
        ).all()
    }
    return {
        "id": str(shipment.id),
        "shipment_no": shipment.shipment_no,
        "sender_organization_id": shipment.sender_organization_id,
        "receiver_organization_id": shipment.receiver_organization_id,
        "status": shipment.status,
        "dispatched_at": _iso_utc(shipment.dispatched_at),
        "received_at": _iso_utc(shipment.received_at) if shipment.received_at else None,
        "items": [
            {
                "specimen_id": item.specimen_id,
                "specimen_no": specimen_info.get(item.specimen_id, {}).get("specimen_no"),
                "specimen_type_id": specimen_info.get(item.specimen_id, {}).get("specimen_type_id"),
                "receipt_status": item.receipt_status,
                "received_at": _iso_utc(item.received_at) if item.received_at else None,
                "condition_note": item.condition_note,
                "exception_reason": item.exception_reason,
            }
            for item in items
        ],
    }


@router.get("/specimen-types")
def list_specimen_types(
    db: Session = Depends(get_db),
    _: User = Depends(require_permission("view_specimen_catalog")),
):
    rows = db.query(SpecimenType).order_by(
        SpecimenType.category, SpecimenType.name
    ).all()
    return [
        {
            "id": str(row.id), "code": row.code, "name": row.name,
            "category": row.category, "matrix": row.matrix,
            "container_type": row.container_type,
            "transport_temp_min_c": row.transport_temp_min_c,
            "transport_temp_max_c": row.transport_temp_max_c,
            "max_transport_minutes": row.max_transport_minutes,
            "requires_temperature_record": row.requires_temperature_record,
            "handling_instructions": row.handling_instructions,
            "acceptance_rules": json.loads(row.acceptance_rules_json),
            "is_active": row.is_active,
        }
        for row in rows
    ]


@router.post("/specimen-types", status_code=201)
def create_specimen_type(
    payload: SpecimenTypeCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("manage_specimen_catalog")),
):
    existing = db.query(SpecimenType).filter(SpecimenType.code == payload.code).first()
    if existing:
        raise ConflictError("رمز نوع العينة موجود مسبقاً")
    row = SpecimenType(
        code=payload.code,
        name=payload.name,
        category=payload.category,
        matrix=payload.matrix,
        container_type=payload.container_type,
        transport_temp_min_c=payload.transport_temp_min_c,
        transport_temp_max_c=payload.transport_temp_max_c,
        max_transport_minutes=payload.max_transport_minutes,
        requires_temperature_record=payload.requires_temperature_record,
        handling_instructions=payload.handling_instructions,
        acceptance_rules_json=json.dumps(payload.acceptance_rules, ensure_ascii=False),
        created_by=str(current_user.id),
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return {"id": str(row.id), "code": row.code, "name": row.name}


@router.patch("/specimen-types/{type_id}/status")
def update_specimen_type_status(
    type_id: str,
    payload: SpecimenTypeStatusUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("manage_specimen_catalog")),
):
    row = db.query(SpecimenType).filter(
        SpecimenType.id == type_id
    ).with_for_update().first()
    if not row:
        raise NotFoundError("نوع العينة غير موجود")
    row.is_active = payload.is_active
    db.commit()
    db.refresh(row)
    return {
        "id": str(row.id),
        "code": row.code,
        "name": row.name,
        "is_active": row.is_active,
    }


@router.post("/specimens", status_code=201)
def create_specimen(
    payload: SpecimenCreate,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("create_specimens")),
):
    organization = _require_org_access(db, current_user, payload.origin_organization_id)
    collected_at = _utc_aware(payload.collected_at)
    metadata_json = _validate_metadata(payload.metadata)
    normalized_program = payload.program_code.strip().upper()
    normalized_ref = payload.patient_ref.strip()
    normalized_order = payload.order_ref.strip()
    existing = db.query(Specimen).filter(
        Specimen.registration_idempotency_key == payload.idempotency_key
    ).first()
    if existing:
        same_payload = (
            existing.origin_organization_id == str(organization.id)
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
        if same_payload:
            return _specimen_dict(existing)
        raise ConflictError("مفتاح تسجيل العينة مستخدم مع بيانات مختلفة")
    specimen_type = db.query(SpecimenType).filter(
        SpecimenType.id == payload.specimen_type_id,
        SpecimenType.is_active.is_(True),
    ).first()
    if not specimen_type:
        raise NotFoundError("نوع العينة غير موجود أو غير فعال")
    now_aware = datetime.now(timezone.utc)
    now = now_aware.replace(tzinfo=None)
    if collected_at > now_aware:
        raise ValidationError("وقت جمع العينة لا يمكن أن يكون في المستقبل")
    # Collection-to-laboratory transport time is evaluated at lab receipt,
    # not when a health center registers the specimen.
    initial_status = SpecimenStatus.COLLECTED.value
    specimen = Specimen(
        specimen_no=f"SP-{datetime.now(timezone.utc):%y%m%d}-{secrets.token_hex(5).upper()}",
        barcode_token=secrets.token_urlsafe(24),
        registration_idempotency_key=payload.idempotency_key,
        specimen_type_id=str(specimen_type.id),
        origin_organization_id=str(organization.id),
        current_organization_id=str(organization.id),
        patient_ref=normalized_ref,
        order_ref=normalized_order,
        program_code=normalized_program,
        collected_at=collected_at,
        collected_by=payload.collected_by.strip(),
        status=initial_status,
        priority=payload.priority,
        metadata_json=metadata_json,
        created_by=str(current_user.id),
        origin_device_id=payload.origin_device_id.strip(),
    )
    db.add(specimen)
    try:
        db.flush()
        _append_event(
            db,
            specimen=specimen,
            actor=current_user,
            event_type="specimen_registered",
            from_state="none",
            to_state=initial_status,
            idempotency_key=_derived_key(payload.idempotency_key, "registered"),
            occurred_at=now,
            from_org_id=None,
            to_org_id=str(organization.id),
            reason="",
            metadata={"request_id": request.headers.get("X-Request-ID", "")},
        )
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        duplicate = db.query(Specimen).filter(
            Specimen.registration_idempotency_key == payload.idempotency_key
        ).first()
        if duplicate:
            same_payload = (
                duplicate.origin_organization_id == str(organization.id)
                and duplicate.specimen_type_id == payload.specimen_type_id
                and duplicate.patient_ref == normalized_ref
                and duplicate.order_ref == normalized_order
                and duplicate.program_code == normalized_program
                and _as_utc_aware(duplicate.collected_at) == collected_at
                and duplicate.collected_by == payload.collected_by.strip()
                and duplicate.priority == payload.priority
                and duplicate.metadata_json == metadata_json
                and duplicate.origin_device_id == payload.origin_device_id.strip()
            )
            if same_payload:
                return _specimen_dict(duplicate)
            raise ConflictError("مفتاح تسجيل العينة مستخدم مع بيانات مختلفة") from exc
        raise ConflictError("تعذر تسجيل العينة بسبب تعارض معرف؛ أعد المحاولة بمفتاح جديد") from exc
    db.refresh(specimen)
    return _specimen_dict(specimen)


@router.get("/specimens")
def list_specimens(
    page: int = Query(1, ge=1),
    limit: int = Query(25, ge=1, le=100),
    status: str = Query(""),
    search: str = Query("", max_length=80),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("view_specimens")),
):
    query = db.query(Specimen)
    scope = _data_access_scope(db, current_user)
    if scope is not None:
        query = query.filter(_specimen_scope_clause(db, scope))
    if status:
        query = query.filter(Specimen.status == status)
    if search:
        query = query.filter(
            or_(
                Specimen.specimen_no.ilike(f"%{search}%"),
                Specimen.order_ref.ilike(f"%{search}%"),
                Specimen.patient_ref.ilike(f"%{search}%"),
            )
        )
    total = query.count()
    rows = query.order_by(Specimen.created_at.desc()).offset((page - 1) * limit).limit(limit).all()
    return {"items": [_specimen_dict(row) for row in rows], "total": total, "page": page, "per_page": limit}


@router.get("/specimens/by-barcode/{barcode_value}")
def get_specimen_by_barcode(
    barcode_value: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("view_specimens")),
):
    specimen = db.query(Specimen).filter(
        or_(Specimen.barcode_token == barcode_value, Specimen.specimen_no == barcode_value)
    ).first()
    if not specimen:
        raise NotFoundError("رمز العينة غير موجود")
    scope = _data_access_scope(db, current_user)
    if scope is not None and not db.query(Specimen.id).filter(
        Specimen.id == str(specimen.id), _specimen_scope_clause(db, scope)
    ).first():
        raise ForbiddenError("لا تملك صلاحية الاطلاع على هذه العينة")
    return _specimen_dict(specimen)


@router.get("/specimens/{specimen_id}/label.pdf")
def specimen_label_pdf(
    specimen_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("view_specimens")),
):
    specimen = db.query(Specimen).filter(Specimen.id == specimen_id).first()
    if not specimen:
        raise NotFoundError("العينة غير موجودة")
    scope = _data_access_scope(db, current_user)
    if scope is not None and specimen.origin_organization_id not in scope and specimen.current_organization_id not in scope:
        raise ForbiddenError("لا تملك صلاحية طباعة ملصق هذه العينة")
    specimen_type = db.query(SpecimenType).filter(SpecimenType.id == specimen.specimen_type_id).first()
    qr_buffer = io.BytesIO()
    qrcode.make(specimen.barcode_token).save(qr_buffer, format="PNG")
    qr_buffer.seek(0)
    barcode_buffer = io.BytesIO()
    barcode.get("code128", specimen.specimen_no, writer=ImageWriter()).write(
        barcode_buffer,
        options={"write_text": False, "module_width": 0.22, "module_height": 9.0},
    )
    barcode_buffer.seek(0)
    output = io.BytesIO()
    page_width, page_height = 100 * mm, 55 * mm
    pdf = canvas.Canvas(output, pagesize=(page_width, page_height), pageCompression=1)
    pdf.setTitle("BLS-Track Specimen Label")
    pdf.setFont("Helvetica-Bold", 10)
    pdf.drawString(4 * mm, 48 * mm, "BLS-TRACK")
    pdf.setFont("Helvetica-Bold", 9)
    pdf.drawString(4 * mm, 41 * mm, specimen.specimen_no)
    pdf.setFont("Helvetica", 7)
    pdf.drawString(4 * mm, 35 * mm, (specimen_type.code if specimen_type else "SPECIMEN")[:28])
    pdf.drawString(4 * mm, 30 * mm, specimen.program_code[:28] or "GENERAL")
    pdf.drawImage(ImageReader(barcode_buffer), 4 * mm, 7 * mm, width=62 * mm, height=17 * mm, preserveAspectRatio=True, mask="auto")
    pdf.drawImage(ImageReader(qr_buffer), 72 * mm, 20 * mm, width=24 * mm, height=24 * mm, preserveAspectRatio=True, mask="auto")
    pdf.showPage()
    pdf.save()
    output.seek(0)
    return Response(
        content=output.getvalue(),
        media_type="application/pdf",
        headers={"Content-Disposition": f'inline; filename="{specimen.specimen_no}.pdf"', "Cache-Control": "no-store", "X-Content-Type-Options": "nosniff"},
    )


@router.get("/specimens/{specimen_id}")
def get_specimen(
    specimen_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("view_specimens")),
):
    specimen = db.query(Specimen).filter(Specimen.id == specimen_id).first()
    if not specimen:
        raise NotFoundError("العينة غير موجودة")
    scope = _data_access_scope(db, current_user)
    if scope is not None and not db.query(Specimen.id).filter(
        Specimen.id == str(specimen.id), _specimen_scope_clause(db, scope)
    ).first():
        raise ForbiddenError("لا تملك صلاحية الاطلاع على هذه العينة")
    events = db.query(CustodyEvent).filter(
        CustodyEvent.sample_id == str(specimen.id)
    ).order_by(CustodyEvent.created_at.asc(), CustodyEvent.id.asc()).all()
    return {
        **_specimen_dict(specimen),
        "custody_events": [
            {
                "event_type": event.event_type,
                "from_state": event.from_state,
                "to_state": event.to_state,
                "occurred_at_utc": event.occurred_at.isoformat() + "Z",
                "actor_id": event.actor_id,
                "from_organization_id": event.from_organization_id,
                "to_organization_id": event.to_organization_id,
                "shipment_id": event.shipment_id,
                "reason": event.reason,
                "event_hash": event.event_hash,
                "previous_event_hash": event.previous_event_hash,
            }
            for event in events
        ],
    }


@router.get("/routes")
def list_specimen_routes(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("view_specimen_routes")),
):
    scope = _organization_scope(db, current_user)
    query = db.query(SpecimenRoute).filter(SpecimenRoute.is_active.is_(True))
    if scope is not None:
        query = query.filter(SpecimenRoute.sender_organization_id.in_(scope))
    rows = query.order_by(SpecimenRoute.created_at.desc()).all()
    return [
        {
            "id": str(row.id),
            "sender_organization_id": row.sender_organization_id,
            "receiver_organization_id": row.receiver_organization_id,
            "specimen_type_id": row.specimen_type_id,
            "program_code": row.program_code,
            "is_active": row.is_active,
        }
        for row in rows
    ]


@router.post("/routes", status_code=201)
def create_specimen_route(
    payload: SpecimenRouteCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("manage_specimen_routes")),
):
    sender = _require_org_access(db, current_user, payload.sender_organization_id)
    receiver = db.query(Organization).filter(
        Organization.id == payload.receiver_organization_id,
        Organization.status == "active",
    ).first()
    if not receiver:
        raise NotFoundError("الجهة المستلمة غير موجودة أو غير فعالة")
    if str(sender.id) == str(receiver.id):
        raise ValidationError("لا يمكن إنشاء مسار إلى المؤسسة نفسها")
    if payload.specimen_type_id and not db.query(SpecimenType).filter(
        SpecimenType.id == payload.specimen_type_id,
        SpecimenType.is_active.is_(True),
    ).first():
        raise NotFoundError("نوع العينة المحدد غير موجود أو غير فعال")
    existing = db.query(SpecimenRoute).filter(
        SpecimenRoute.sender_organization_id == str(sender.id),
        SpecimenRoute.receiver_organization_id == str(receiver.id),
        SpecimenRoute.specimen_type_id == payload.specimen_type_id,
        SpecimenRoute.program_code == payload.program_code.upper(),
        SpecimenRoute.is_active.is_(True),
    ).first()
    if existing:
        raise ConflictError("مسار الإرسال موجود مسبقاً")
    row = SpecimenRoute(
        sender_organization_id=str(sender.id),
        receiver_organization_id=str(receiver.id),
        specimen_type_id=payload.specimen_type_id,
        program_code=payload.program_code.upper(),
        is_active=True,
        created_by=str(current_user.id),
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return {"id": str(row.id), "status": "active"}


@router.post("/shipments", status_code=201)
def create_shipment(
    payload: ShipmentCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("dispatch_shipments")),
):
    sender = _require_org_access(db, current_user, payload.sender_organization_id)
    receiver = db.query(Organization).filter(
        Organization.id == payload.receiver_organization_id,
        Organization.status == "active",
    ).first()
    if not receiver:
        raise NotFoundError("الجهة المستلمة غير موجودة أو غير فعالة")
    if str(sender.id) == str(receiver.id):
        raise ValidationError("لا يمكن إرسال شحنة إلى المؤسسة نفسها")
    requested_dispatch_time = _utc_aware(payload.dispatched_at)
    if requested_dispatch_time > datetime.now(timezone.utc):
        raise ValidationError("وقت إرسال الشحنة لا يمكن أن يكون في المستقبل")
    existing = db.query(SpecimenShipment).filter(
        SpecimenShipment.idempotency_key == payload.idempotency_key
    ).first()
    if existing:
        prior_ids = {
            row.specimen_id for row in db.query(ShipmentItem).filter(
                ShipmentItem.shipment_id == str(existing.id)
            ).all()
        }
        if (
            existing.sender_organization_id == str(sender.id)
            and existing.receiver_organization_id == str(receiver.id)
            and prior_ids == set(payload.specimen_ids)
            and existing.transport_mode == payload.transport_mode
            and existing.courier_name == payload.courier_name
            and existing.seal_code == payload.seal_code
            and existing.temperature_at_dispatch_c == payload.temperature_at_dispatch_c
            and _as_utc_aware(existing.dispatched_at) == requested_dispatch_time
            and existing.notes == payload.notes
        ):
            return _shipment_dict(db, existing)
        raise ConflictError("مفتاح الشحنة مستخدم مع بيانات مختلفة")
    specimens = db.query(Specimen).filter(
        Specimen.id.in_(payload.specimen_ids)
    ).order_by(Specimen.id.asc()).with_for_update().all()
    if len(specimens) != len(payload.specimen_ids):
        raise ValidationError("بعض معرفات العينات غير موجودة")
    by_id = {str(row.id): row for row in specimens}
    dispatched_at = requested_dispatch_time
    for specimen_id in payload.specimen_ids:
        specimen = by_id[specimen_id]
        route = db.query(SpecimenRoute).filter(
            SpecimenRoute.sender_organization_id == str(sender.id),
            SpecimenRoute.receiver_organization_id == str(receiver.id),
            SpecimenRoute.is_active.is_(True),
            or_(SpecimenRoute.specimen_type_id.is_(None),
                SpecimenRoute.specimen_type_id == specimen.specimen_type_id),
            or_(SpecimenRoute.program_code == "",
                SpecimenRoute.program_code == specimen.program_code),
        ).first()
        if not route:
            raise ValidationError(
                f"لا يوجد مسار معتمد لنقل العينة {specimen.specimen_no} إلى الجهة المحددة"
            )
        if specimen.current_organization_id != str(sender.id):
            raise ValidationError(f"العينة {specimen.specimen_no} ليست في عهدة الجهة المرسلة")
        if dispatched_at < _as_utc_aware(specimen.collected_at):
            raise ValidationError(f"وقت إرسال العينة {specimen.specimen_no} يسبق وقت جمعها")
        if specimen.status not in {
            SpecimenStatus.COLLECTED.value,
            SpecimenStatus.RECEIVED.value,
            SpecimenStatus.ACCEPTED.value,
            SpecimenStatus.QUARANTINED.value,
        }:
            raise ValidationError(f"حالة العينة {specimen.specimen_no} لا تسمح بإرسالها")
        quarantine_forwarding = specimen.status == SpecimenStatus.QUARANTINED.value
        if quarantine_forwarding and not _is_laboratory(receiver):
            raise ValidationError("العينة المحجورة لا تُنقل إلا إلى مختبر مخول للتقييم")
        specimen_type = db.query(SpecimenType).filter(
            SpecimenType.id == specimen.specimen_type_id
        ).first()
        try:
            temperature_ok = validate_temperature(
                payload.temperature_at_dispatch_c,
                specimen_type.transport_temp_min_c,
                specimen_type.transport_temp_max_c,
                specimen_type.requires_temperature_record,
            )
        except ValueError as exc:
            raise ValidationError(str(exc)) from exc
        if not temperature_ok and not quarantine_forwarding:
            raise ValidationError(
                f"درجة حرارة الإرسال خارج المجال المحدد للعينة {specimen.specimen_no}"
            )
    shipment = SpecimenShipment(
        shipment_no=f"SHP-{datetime.now(timezone.utc):%y%m%d}-{secrets.token_hex(5).upper()}",
        sender_organization_id=str(sender.id),
        receiver_organization_id=str(receiver.id),
        status="dispatched",
        transport_mode=payload.transport_mode,
        courier_name=payload.courier_name,
        seal_code=payload.seal_code,
        temperature_at_dispatch_c=payload.temperature_at_dispatch_c,
        dispatched_at=dispatched_at,
        dispatched_by=str(current_user.id),
        idempotency_key=payload.idempotency_key,
        notes=payload.notes,
    )
    db.add(shipment)
    db.flush()
    for specimen_id in payload.specimen_ids:
        specimen = by_id[specimen_id]
        old_state = specimen.status
        quarantine_forwarding = old_state == SpecimenStatus.QUARANTINED.value
        event_time = dispatched_at
        if old_state in {
            SpecimenStatus.COLLECTED.value,
            SpecimenStatus.RECEIVED.value,
            SpecimenStatus.ACCEPTED.value,
            SpecimenStatus.QUARANTINED.value,
        }:
            validate_transition(old_state, SpecimenStatus.READY_FOR_DISPATCH.value)
            _append_event(
                db, specimen=specimen, actor=current_user,
                event_type="prepared_for_dispatch", from_state=old_state,
                to_state=SpecimenStatus.READY_FOR_DISPATCH.value,
                idempotency_key=_derived_key(payload.idempotency_key, str(specimen.id), "ready"),
                occurred_at=_utc_naive(event_time), from_org_id=str(sender.id), to_org_id=str(sender.id),
            )
            old_state = SpecimenStatus.READY_FOR_DISPATCH.value
        validate_transition(old_state, SpecimenStatus.IN_TRANSIT.value)
        _append_event(
            db, specimen=specimen, actor=current_user,
            event_type="shipment_dispatched", from_state=old_state,
            to_state=SpecimenStatus.IN_TRANSIT.value,
            idempotency_key=_derived_key(payload.idempotency_key, str(specimen.id), "dispatch"),
            occurred_at=_utc_naive(event_time), shipment_id=str(shipment.id),
            from_org_id=str(sender.id), to_org_id=str(receiver.id),
            metadata={
                "shipment_no": shipment.shipment_no,
                "quarantine_forwarding": quarantine_forwarding,
            },
        )
        specimen.status = SpecimenStatus.IN_TRANSIT.value
        db.add(ShipmentItem(
            shipment_id=str(shipment.id), specimen_id=str(specimen.id)
        ))
    db.commit()
    db.refresh(shipment)
    return _shipment_dict(db, shipment)


@router.get("/shipments")
def list_shipments(
    page: int = Query(1, ge=1),
    limit: int = Query(25, ge=1, le=100),
    status: str = Query(""),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("view_specimens")),
):
    query = db.query(SpecimenShipment)
    scope = _data_access_scope(db, current_user)
    if scope is not None:
        query = query.filter(
            or_(
                SpecimenShipment.sender_organization_id.in_(scope),
                SpecimenShipment.receiver_organization_id.in_(scope),
            )
        )
    if status:
        query = query.filter(SpecimenShipment.status == status)
    total = query.count()
    rows = query.order_by(SpecimenShipment.created_at.desc()).offset((page - 1) * limit).limit(limit).all()
    return {"items": [_shipment_dict(db, row) for row in rows], "total": total, "page": page, "per_page": limit}


@router.get("/shipments/{shipment_id}/receipt.pdf")
def shipment_receipt_pdf(
    shipment_id: str,
    request: Request,
    paper_size: str = Query("a5", pattern="^(a5|a6|thermal80)$"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("view_specimens")),
):
    """Download a printable receipt for the shipment without patient-level data."""
    shipment = db.query(SpecimenShipment).filter(
        SpecimenShipment.id == shipment_id
    ).first()
    if not shipment:
        raise NotFoundError("الشحنة غير موجودة")

    scope = _data_access_scope(db, current_user)
    if scope is not None and (
        shipment.sender_organization_id not in scope
        and shipment.receiver_organization_id not in scope
    ):
        raise ForbiddenError("لا تملك صلاحية طباعة وصل هذه الشحنة")

    sender = db.query(Organization).filter(
        Organization.id == shipment.sender_organization_id
    ).first()
    receiver = db.query(Organization).filter(
        Organization.id == shipment.receiver_organization_id
    ).first()
    if not sender or not receiver:
        raise NotFoundError("بيانات المؤسسات المرتبطة بالشحنة غير مكتملة")

    sender_user = db.query(User).filter(User.id == shipment.dispatched_by).first() if shipment.dispatched_by else None
    receiver_user = db.query(User).filter(User.id == shipment.received_by).first() if shipment.received_by else None
    shipment_items = (
        db.query(ShipmentItem)
        .filter(ShipmentItem.shipment_id == str(shipment.id))
        .order_by(ShipmentItem.created_at.asc())
        .all()
    )
    specimen_ids = [item.specimen_id for item in shipment_items]
    specimens = {
        str(row.id): row for row in db.query(Specimen).filter(Specimen.id.in_(specimen_ids)).all()
    } if specimen_ids else {}
    type_ids = {row.specimen_type_id for row in specimens.values() if row.specimen_type_id}
    specimen_types = {
        str(row.id): row for row in db.query(SpecimenType).filter(SpecimenType.id.in_(type_ids)).all()
    } if type_ids else {}
    item_receiver_ids = {
        str(item.received_by) for item in shipment_items if item.received_by
    }
    item_receivers = {
        str(user.id): user.full_name
        for user in db.query(User).filter(User.id.in_(item_receiver_ids)).all()
    } if item_receiver_ids else {}
    received_names = sorted({
        item_receivers[str(item.received_by)]
        for item in shipment_items
        if item.received_by and str(item.received_by) in item_receivers
    })

    item_rows = []
    for item in shipment_items:
        specimen = specimens.get(str(item.specimen_id))
        specimen_type = specimen_types.get(str(specimen.specimen_type_id)) if specimen else None
        item_rows.append({
            "specimen_no": specimen.specimen_no if specimen else str(item.specimen_id),
            "specimen_type": specimen_type.name if specimen_type else "غير محدد",
            "receipt_status": item.receipt_status,
            "received_by": item_receivers.get(str(item.received_by), "") if item.received_by else "",
            "receipt_temperature_c": item.receipt_temperature_c,
            "received_at": item.received_at,
            "condition_note": item.condition_note,
            "exception_reason": item.exception_reason,
        })
    if receiver_user:
        receiver_display = receiver_user.full_name
    elif len(received_names) == 1:
        receiver_display = received_names[0]
    elif len(received_names) > 1:
        receiver_display = "عدة مستلمين — الاسم موضح بجانب كل عينة"
    else:
        receiver_display = "لم يسجل الاستلام بعد"

    pdf_data = generate_shipment_receipt_pdf(
        shipment={
            "shipment_no": shipment.shipment_no,
            "status": shipment.status,
            "dispatched_at": shipment.dispatched_at,
            "received_at": shipment.received_at,
            "courier_name": shipment.courier_name,
            "transport_mode": shipment.transport_mode,
            "seal_code": shipment.seal_code,
            "temperature_at_dispatch_c": shipment.temperature_at_dispatch_c,
            "temperature_at_receipt_c": shipment.temperature_at_receipt_c,
            "notes": shipment.notes,
        },
        sender={"name": sender.name, "logo_path": sender.logo_path},
        receiver={"name": receiver.name, "logo_path": receiver.logo_path},
        dispatched_by={"full_name": sender_user.full_name} if sender_user else None,
        received_by={"full_name": receiver_display},
        items=item_rows,
        storage_root=settings.storage_root,
        paper_size=paper_size,
    )
    log_audit(
        user_id=str(current_user.id),
        action_type="shipment_receipt_downloaded",
        request=request,
        details=json.dumps(
            {
                "shipment_id": str(shipment.id),
                "shipment_no": shipment.shipment_no,
                "sender_organization_id": str(shipment.sender_organization_id),
                "receiver_organization_id": str(shipment.receiver_organization_id),
                "paper_size": paper_size,
            },
            ensure_ascii=False,
            sort_keys=True,
        ),
        db=db,
    )
    safe_number = "".join(ch for ch in shipment.shipment_no if ch.isalnum() or ch in "-_")[:80]
    filename = f"{safe_number or 'shipment'}-receipt-{paper_size}.pdf"
    return Response(
        content=pdf_data,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
            "Cache-Control": "no-store",
            "X-Content-Type-Options": "nosniff",
        },
    )


@router.post("/shipments/{shipment_id}/receive")
def receive_shipment(
    shipment_id: str,
    payload: ShipmentReceive,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("receive_shipments")),
):
    shipment = db.query(SpecimenShipment).filter(
        SpecimenShipment.id == shipment_id
    ).with_for_update().first()
    if not shipment:
        raise NotFoundError("الشحنة غير موجودة")
    receiver_organization = _require_org_access(
        db, current_user, shipment.receiver_organization_id, active_only=False
    )
    is_laboratory = _is_laboratory(receiver_organization)
    items = db.query(ShipmentItem).filter(
        ShipmentItem.shipment_id == str(shipment.id)
    ).with_for_update().all()
    item_map = {item.specimen_id: item for item in items}
    if any(entry.specimen_id not in item_map for entry in payload.items):
        raise ValidationError("تتضمن عملية الاستلام عينة ليست ضمن الشحنة")
    received_at = _utc_aware(payload.received_at)
    if received_at > datetime.now(timezone.utc):
        raise ValidationError("وقت الاستلام لا يمكن أن يكون في المستقبل")
    if received_at < _as_utc_aware(shipment.dispatched_at):
        raise ValidationError("وقت الاستلام يسبق وقت إرسال الشحنة")
    processed_new = 0
    for entry in payload.items:
        item = item_map[entry.specimen_id]
        receipt_key = _derived_key(
            str(shipment.id), str(entry.specimen_id), entry.outcome,
            str(entry.temperature_c), entry.condition_note, entry.reason,
        )
        if item.receipt_status != "pending":
            prior_event = db.query(CustodyEvent).filter(
                CustodyEvent.idempotency_key == receipt_key,
                CustodyEvent.sample_id == entry.specimen_id,
            ).first()
            if prior_event:
                continue
            raise ConflictError("تم استلام العينة سابقاً ببيانات مختلفة")
        if shipment.status in {"received", "exception", "cancelled"}:
            raise ConflictError("الشحنة مغلقة ولا تقبل استلام عينات جديدة")
        specimen = db.query(Specimen).filter(
            Specimen.id == entry.specimen_id
        ).with_for_update().first()
        if not specimen or specimen.status != SpecimenStatus.IN_TRANSIT.value:
            raise ConflictError("حالة العينة لا تطابق حالة الشحنة")
        specimen_type = db.query(SpecimenType).filter(
            SpecimenType.id == specimen.specimen_type_id
        ).first()
        outcome = entry.outcome
        reason = entry.reason.strip()
        receiver_organization = db.query(Organization).filter(
            Organization.id == shipment.receiver_organization_id
        ).first()
        receiver_is_laboratory = _is_laboratory(receiver_organization)
        if outcome == "rejected" and not receiver_is_laboratory:
            raise ValidationError(
                "القطاع أو المركز لا يصدر رفضاً مختبرياً نهائياً؛ استخدم الحجر والإحالة إلى المختبر"
            )
        dispatch_event = db.query(CustodyEvent).filter(
            CustodyEvent.sample_id == str(specimen.id),
            CustodyEvent.shipment_id == str(shipment.id),
            CustodyEvent.event_type == "shipment_dispatched",
        ).order_by(CustodyEvent.created_at.desc(), CustodyEvent.id.desc()).first()
        quarantine_forwarding = bool(
            dispatch_event
            and json.loads(dispatch_event.metadata_json or "{}").get("quarantine_forwarding")
        )
        temperature_ok = True
        try:
            temperature_ok = validate_temperature(
                entry.temperature_c,
                specimen_type.transport_temp_min_c,
                specimen_type.transport_temp_max_c,
                specimen_type.requires_temperature_record,
            )
        except ValueError:
            temperature_ok = False
            reason = reason or "لم تسجل درجة الحرارة المطلوبة"
        if outcome in {"damaged", "rejected", "missing"} and not reason:
            raise ValidationError("سبب التلف أو الرفض أو الفقد مطلوب")
        if outcome == "received" and is_laboratory and specimen_type.max_transport_minutes is not None:
            elapsed_to_lab = (received_at - _as_utc_aware(specimen.collected_at)).total_seconds() / 60
            if elapsed_to_lab > specimen_type.max_transport_minutes:
                temperature_ok = False
                reason = reason or "تجاوزت العينة الحد الزمني المعتمد للوصول إلى المختبر"
        if outcome == "received" and quarantine_forwarding:
            outcome = "quarantined"
            reason = reason or "العينة محجورة سابقاً وأُحيلت إلى المختبر للتقييم"
        if outcome == "received" and not temperature_ok:
            outcome = "quarantined"
            reason = reason or "انحراف في شروط النقل؛ تتطلب العينة تقييماً"
        if outcome == "missing":
            target_state = SpecimenStatus.MISSING.value
            # Keep current_organization_id at the last confirmed location.
            to_org_id = None
        elif outcome == "damaged" or outcome == "quarantined":
            target_state = SpecimenStatus.QUARANTINED.value
            specimen.current_organization_id = str(shipment.receiver_organization_id)
            to_org_id = str(shipment.receiver_organization_id)
        elif outcome == "rejected":
            target_state = SpecimenStatus.REJECTED.value
            specimen.current_organization_id = str(shipment.receiver_organization_id)
            to_org_id = str(shipment.receiver_organization_id)
        else:
            target_state = SpecimenStatus.RECEIVED.value
            specimen.current_organization_id = str(shipment.receiver_organization_id)
            to_org_id = str(shipment.receiver_organization_id)
        validate_transition(specimen.status, target_state, reason)
        _append_event(
            db, specimen=specimen, actor=current_user,
            event_type="shipment_received" if target_state == SpecimenStatus.RECEIVED.value else "shipment_exception",
            from_state=specimen.status, to_state=target_state,
            idempotency_key=receipt_key,
            occurred_at=_utc_naive(received_at), shipment_id=str(shipment.id),
            from_org_id=str(shipment.sender_organization_id), to_org_id=to_org_id,
            reason=reason,
            metadata={"temperature_c": entry.temperature_c, "condition_note": entry.condition_note},
        )
        specimen.status = target_state
        item.receipt_status = outcome
        item.receipt_temperature_c = entry.temperature_c
        item.condition_note = entry.condition_note
        item.exception_reason = reason
        item.received_at = received_at
        item.received_by = str(current_user.id)
        processed_new += 1
    if processed_new == 0:
        return _shipment_dict(db, shipment)
    pending = sum(1 for item in items if item.receipt_status == "pending")
    exceptions = any(item.receipt_status in {"missing", "rejected", "damaged", "quarantined"} for item in items)
    if pending:
        shipment.status = "partially_received"
    elif exceptions:
        shipment.status = "exception"
        shipment.received_at = received_at
        shipment.received_by = str(current_user.id)
        shipment.temperature_at_receipt_c = payload.temperature_at_receipt_c
    else:
        shipment.status = "received"
        shipment.received_at = received_at
        shipment.received_by = str(current_user.id)
        shipment.temperature_at_receipt_c = payload.temperature_at_receipt_c
    db.commit()
    db.refresh(shipment)
    return _shipment_dict(db, shipment)


@router.post("/specimens/{specimen_id}/recover")
def recover_missing_specimen(
    specimen_id: str,
    payload: SpecimenRecoveryRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("receive_shipments")),
):
    specimen = db.query(Specimen).filter(
        Specimen.id == specimen_id
    ).with_for_update().first()
    if not specimen:
        raise NotFoundError("العينة غير موجودة")
    scope = _organization_scope(db, current_user)
    if scope is not None and not db.query(Specimen.id).filter(
        Specimen.id == str(specimen.id), _specimen_scope_clause(db, scope)
    ).first():
        raise ForbiddenError("لا تملك صلاحية استعادة هذه العينة ضمن سجل عهدتك")
    _require_org_access(db, current_user, payload.found_at_organization_id)
    prior_event = db.query(CustodyEvent).filter(
        CustodyEvent.idempotency_key == payload.idempotency_key
    ).first()
    if prior_event:
        if (
            prior_event.sample_id == str(specimen.id)
            and prior_event.actor_id == str(current_user.id)
            and prior_event.event_type == "specimen_recovered"
            and prior_event.to_organization_id == payload.found_at_organization_id
            and prior_event.reason == payload.reason
        ):
            return _specimen_dict(specimen)
        raise ConflictError("مفتاح استعادة العينة مستخدم لعملية مختلفة")
    if specimen.status != SpecimenStatus.MISSING.value:
        raise ConflictError("لا يمكن استعادة عينة ليست مسجلة كمفقودة")
    validate_transition(
        SpecimenStatus.MISSING,
        SpecimenStatus.QUARANTINED,
        payload.reason,
    )
    previous_organization_id = specimen.current_organization_id
    specimen.current_organization_id = payload.found_at_organization_id
    specimen.status = SpecimenStatus.QUARANTINED.value
    _append_event(
        db,
        specimen=specimen,
        actor=current_user,
        event_type="specimen_recovered",
        from_state=SpecimenStatus.MISSING.value,
        to_state=SpecimenStatus.QUARANTINED.value,
        idempotency_key=payload.idempotency_key,
        occurred_at=datetime.now(timezone.utc).replace(tzinfo=None),
        from_org_id=previous_organization_id,
        to_org_id=payload.found_at_organization_id,
        reason=payload.reason,
        metadata={"recovered": True, "requires_laboratory_assessment": True},
    )
    db.commit()
    db.refresh(specimen)
    return _specimen_dict(specimen)


@router.post("/specimens/{specimen_id}/decision")
def decide_specimen(
    specimen_id: str,
    payload: SpecimenDecision,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("receive_shipments")),
):
    specimen = db.query(Specimen).filter(
        Specimen.id == specimen_id
    ).with_for_update().first()
    if not specimen:
        raise NotFoundError("العينة غير موجودة")
    current_organization = db.query(Organization).filter(
        Organization.id == specimen.current_organization_id
    ).first()
    _require_org_access(db, current_user, specimen.current_organization_id)
    if not _is_laboratory(current_organization):
        raise ForbiddenError("قرار القبول أو الرفض النهائي يجب أن يصدر من مختبر مخول")
    target = SpecimenStatus(payload.decision)
    reason = payload.reason.strip()
    decision_key = payload.idempotency_key or f"decision:{specimen.id}:{secrets.token_hex(12)}"
    prior_event = db.query(CustodyEvent).filter(
        CustodyEvent.idempotency_key == decision_key
    ).first()
    if prior_event:
        if (
            prior_event.sample_id == str(specimen.id)
            and prior_event.actor_id == str(current_user.id)
            and prior_event.event_type == "laboratory_acceptance_decision"
            and prior_event.to_state == target.value
            and prior_event.reason == reason
        ):
            return _specimen_dict(specimen)
        raise ConflictError("مفتاح قرار المختبر مستخدم لعملية مختلفة")
    validate_transition(specimen.status, target, reason)
    now = datetime.now(timezone.utc)
    _append_event(
        db, specimen=specimen, actor=current_user,
        event_type="laboratory_acceptance_decision",
        from_state=specimen.status, to_state=target.value,
        idempotency_key=decision_key,
        occurred_at=_utc_naive(now), from_org_id=specimen.current_organization_id,
        to_org_id=specimen.current_organization_id, reason=reason,
    )
    specimen.status = target.value
    db.commit()
    db.refresh(specimen)
    return _specimen_dict(specimen)


@router.post("/routes/{route_id}/deactivate")
def deactivate_specimen_route(
    route_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("manage_specimen_routes")),
):
    row = db.query(SpecimenRoute).filter(SpecimenRoute.id == route_id).with_for_update().first()
    if not row:
        raise NotFoundError("مسار الإرسال غير موجود")
    _require_org_access(db, current_user, row.sender_organization_id)
    if row.is_active:
        row.is_active = False
        db.commit()
    return {"id": str(row.id), "status": "inactive"}



@router.get("/reports/summary")
def specimen_report_summary(
    start_date: date | None = Query(None),
    end_date: date | None = Query(None),
    organization_id: str | None = Query(None, max_length=64),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("view_specimens")),
):
    """Aggregated specimen and shipment metrics; never returns patient-level data."""
    if start_date and end_date and start_date > end_date:
        raise ValidationError("تاريخ البداية يجب ألا يتجاوز تاريخ النهاية")

    specimen_query = db.query(Specimen)
    shipment_query = db.query(SpecimenShipment)
    iraq_timezone = ZoneInfo('Asia/Baghdad')
    if start_date:
        lower = datetime.combine(start_date, time.min, tzinfo=iraq_timezone).astimezone(timezone.utc)
        specimen_query = specimen_query.filter(Specimen.collected_at >= lower)
        shipment_query = shipment_query.filter(SpecimenShipment.dispatched_at >= lower)
    if end_date:
        upper = datetime.combine(end_date + timedelta(days=1), time.min, tzinfo=iraq_timezone).astimezone(timezone.utc)
        specimen_query = specimen_query.filter(Specimen.collected_at < upper)
        shipment_query = shipment_query.filter(SpecimenShipment.dispatched_at < upper)

    allowed = _data_access_scope(db, current_user)
    if allowed is not None:
        specimen_query = specimen_query.filter(_specimen_scope_clause(db, allowed))
        shipment_query = shipment_query.filter(
            or_(
                SpecimenShipment.sender_organization_id.in_(allowed),
                SpecimenShipment.receiver_organization_id.in_(allowed),
            )
        )
    if organization_id:
        _require_org_access(
            db, current_user, organization_id, active_only=False
        )
        specimen_query = specimen_query.filter(
            _specimen_scope_clause(db, {organization_id})
        )
        shipment_query = shipment_query.filter(
            or_(
                SpecimenShipment.sender_organization_id == organization_id,
                SpecimenShipment.receiver_organization_id == organization_id,
            )
        )

    total_specimens = specimen_query.count()
    status_rows = (
        specimen_query.with_entities(Specimen.status, func.count(Specimen.id))
        .group_by(Specimen.status)
        .all()
    )
    program_rows = (
        specimen_query.with_entities(Specimen.program_code, func.count(Specimen.id))
        .group_by(Specimen.program_code)
        .all()
    )
    type_rows = (
        specimen_query.join(SpecimenType, Specimen.specimen_type_id == SpecimenType.id)
        .with_entities(SpecimenType.code, func.count(Specimen.id))
        .group_by(SpecimenType.code)
        .order_by(func.count(Specimen.id).desc())
        .limit(30)
        .all()
    )
    shipment_total = shipment_query.count()
    shipment_rows = (
        shipment_query.with_entities(
            SpecimenShipment.status, func.count(SpecimenShipment.id)
        )
        .group_by(SpecimenShipment.status)
        .all()
    )
    status_counts = {str(key): int(value) for key, value in status_rows}
    program_counts = {
        str(key or "غير محدد"): int(value) for key, value in program_rows
    }
    shipment_counts = {str(key): int(value) for key, value in shipment_rows}
    exception_statuses = {"quarantined", "rejected", "missing"}
    return {
        "filters": {
            "start_date": start_date.isoformat() if start_date else None,
            "end_date": end_date.isoformat() if end_date else None,
            "organization_id": organization_id,
        },
        "summary": {
            "specimens_total": total_specimens,
            "shipments_total": shipment_total,
            "nbs_total": int(program_counts.get("NBS", 0)),
            "phc_total": int(program_counts.get("PHC", 0)),
            "quarantined_total": int(status_counts.get("quarantined", 0)),
            "rejected_total": int(status_counts.get("rejected", 0)),
            "missing_total": int(status_counts.get("missing", 0)),
            "exception_specimens_total": sum(
                count for status, count in status_counts.items()
                if status in exception_statuses
            ),
            "exception_shipments_total": int(shipment_counts.get("exception", 0)),
            "nbs_coverage_rate": None,
            "nbs_coverage_note": (
                "لا يمكن حساب نسبة تغطية غربلة المواليد دون مقام موثوق "
                "لعدد الولادات أو المواليد المستهدفين."
            ),
        },
        "specimens_by_status": status_counts,
        "specimens_by_program": program_counts,
        "specimens_by_type": [
            {"code": str(code), "count": int(count)} for code, count in type_rows
        ],
        "shipments_by_status": shipment_counts,
    }

@router.get("/form-templates")
def list_form_templates(
    status: str = Query("published", pattern=r"^(draft|published|retired)?$"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("view_form_templates")),
):
    if status in {"draft", "retired"} and not has_permission(current_user.role, "manage_form_templates"):
        raise ForbiddenError("عرض المسودات والنماذج المؤرشفة يتطلب صلاحية إدارة النماذج")
    scope = _organization_scope(db, current_user)
    query = db.query(FormTemplate)
    if scope is not None:
        visible_template_scopes = set(scope)
        if current_user.organization_id:
            visible_template_scopes.update(
                organization_ancestors(db, str(current_user.organization_id))
            )
        query = query.filter(
            or_(
                FormTemplate.organization_scope_id.is_(None),
                FormTemplate.organization_scope_id.in_(visible_template_scopes),
            )
        )
    if status:
        query = query.filter(FormTemplate.status == status)
    rows = query.order_by(FormTemplate.code, FormTemplate.version.desc()).all()
    return [
        {
            "id": str(row.id), "code": row.code, "title": row.title,
            "category": row.category, "version": row.version,
            "schema": json.loads(row.schema_json), "status": row.status,
            "organization_scope_id": row.organization_scope_id,
        }
        for row in rows
    ]


@router.post("/form-templates", status_code=201)
def create_form_template(
    payload: FormTemplateCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("manage_form_templates")),
):
    scope_id = payload.organization_scope_id
    if scope_id:
        _require_org_access(db, current_user, scope_id)
    elif current_user.role != "admin":
        raise ForbiddenError("إنشاء نموذج عام يتطلب صلاحية مدير النظام")
    try:
        validate_form_definition(payload.schema_definition)
    except ValueError as exc:
        raise ValidationError(str(exc)) from exc
    latest = db.query(FormTemplate).filter(
        FormTemplate.code == payload.code
    ).order_by(FormTemplate.version.desc()).with_for_update().first()
    version = latest.version + 1 if latest else 1
    row = FormTemplate(
        code=payload.code,
        title=payload.title,
        category=payload.category,
        version=version,
        schema_json=json.dumps(payload.schema_definition, ensure_ascii=False),
        status="draft",
        organization_scope_id=scope_id,
        created_by=str(current_user.id),
    )
    db.add(row)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise ConflictError(
            "تم إنشاء إصدار متزامن لهذا النموذج؛ أعد تحميل المكتبة ثم حاول مجدداً"
        ) from exc
    db.refresh(row)
    return {"id": str(row.id), "code": row.code, "version": row.version, "status": row.status}


@router.post("/form-templates/{template_id}/publish")
def publish_form_template(
    template_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("manage_form_templates")),
):
    row = db.query(FormTemplate).filter(FormTemplate.id == template_id).with_for_update().first()
    if not row:
        raise NotFoundError("النموذج غير موجود")
    if row.status != "draft":
        raise ConflictError("يمكن اعتماد المسودات فقط؛ أنشئ إصداراً جديداً للتعديل")
    if row.created_by == str(current_user.id):
        raise ForbiddenError("اعتماد النموذج يتطلب مراجعاً مخبرياً مخولاً غير منشئ المسودة")
    scope_id = row.organization_scope_id
    if scope_id:
        _require_org_access(db, current_user, scope_id)
    elif current_user.role != "admin":
        raise ForbiddenError("اعتماد النماذج العامة يتطلب مدير النظام")
    try:
        validate_form_definition(json.loads(row.schema_json))
    except ValueError as exc:
        raise ValidationError(str(exc)) from exc
    row.status = "published"
    row.approved_by = str(current_user.id)
    row.approved_at = datetime.now(timezone.utc).replace(tzinfo=None)
    db.commit()
    db.refresh(row)
    return {"id": str(row.id), "code": row.code, "version": row.version, "status": row.status}


@router.post("/form-templates/{template_id}/retire")
def retire_form_template(
    template_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("manage_form_templates")),
):
    row = db.query(FormTemplate).filter(
        FormTemplate.id == template_id
    ).with_for_update().first()
    if not row:
        raise NotFoundError("النموذج غير موجود")
    if row.status != "published":
        raise ConflictError("يمكن إيقاف النماذج المعتمدة فقط")
    if row.organization_scope_id:
        _require_org_access(db, current_user, row.organization_scope_id)
    elif current_user.role != "admin":
        raise ForbiddenError("إيقاف النماذج العامة يتطلب مدير النظام")
    row.status = "retired"
    db.commit()
    db.refresh(row)
    return {"id": str(row.id), "code": row.code, "version": row.version, "status": row.status}


@router.get("/form-submissions")
def list_form_submissions(
    page: int = Query(1, ge=1),
    limit: int = Query(50, ge=1, le=100),
    organization_id: str | None = Query(None, max_length=64),
    template_id: str | None = Query(None, max_length=64),
    specimen_id: str | None = Query(None, max_length=64),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("view_specimens")),
):
    query = db.query(FormSubmission, FormTemplate).join(
        FormTemplate, FormSubmission.template_id == FormTemplate.id
    )
    allowed = _data_access_scope(db, current_user)
    if allowed is not None:
        query = query.filter(FormSubmission.organization_id.in_(allowed))
    if organization_id:
        _require_org_access(db, current_user, organization_id, active_only=False)
        query = query.filter(FormSubmission.organization_id == organization_id)
    if template_id:
        query = query.filter(FormSubmission.template_id == template_id)
    if specimen_id:
        query = query.filter(FormSubmission.specimen_id == specimen_id)
    total = query.count()
    rows = (
        query.order_by(FormSubmission.submitted_at.desc(), FormSubmission.id.desc())
        .offset((page - 1) * limit)
        .limit(limit)
        .all()
    )
    return {
        "items": [
            {
                "id": str(submission.id),
                "template_id": submission.template_id,
                "template_code": template.code,
                "template_title": template.title,
                "template_version": submission.template_version,
                "organization_id": submission.organization_id,
                "specimen_id": submission.specimen_id,
                "payload": json.loads(submission.payload_json),
                "status": submission.status,
                "submitted_at": _iso_utc(submission.submitted_at),
            }
            for submission, template in rows
        ],
        "total": total,
        "page": page,
        "per_page": limit,
    }


@router.post("/form-submissions", status_code=201)
def submit_form(
    payload: FormSubmissionCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("submit_specimen_forms")),
):
    _require_org_access(db, current_user, payload.organization_id)
    canonical_payload = json.dumps(payload.payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    if len(canonical_payload.encode("utf-8")) > 65536:
        raise ValidationError("حجم بيانات النموذج يتجاوز 64 كيلوبايت")
    existing_submission = db.query(FormSubmission).filter(
        FormSubmission.idempotency_key == payload.idempotency_key
    ).first()
    if existing_submission:
        same_submission = (
            existing_submission.template_id == payload.template_id
            and existing_submission.organization_id == payload.organization_id
            and existing_submission.specimen_id == payload.specimen_id
            and existing_submission.payload_json == canonical_payload
        )
        if same_submission:
            return {
                "id": str(existing_submission.id),
                "template_id": existing_submission.template_id,
                "template_version": existing_submission.template_version,
                "status": existing_submission.status,
                "submitted_at": existing_submission.submitted_at.isoformat(),
            }
        raise ConflictError("مفتاح إرسال النموذج مستخدم مع بيانات مختلفة")
    template = db.query(FormTemplate).filter(
        FormTemplate.id == payload.template_id,
        FormTemplate.status == "published",
    ).first()
    if not template:
        raise NotFoundError("إصدار النموذج غير موجود أو غير معتمد")
    if template.organization_scope_id:
        allowed_template_orgs = organization_descendants(
            db, template.organization_scope_id
        )
        if payload.organization_id not in allowed_template_orgs:
            raise ForbiddenError("النموذج غير معتمد لهذه المؤسسة أو المؤسسات التابعة لها")
    if payload.specimen_id:
        specimen = db.query(Specimen).filter(Specimen.id == payload.specimen_id).first()
        if not specimen:
            raise NotFoundError("العينة غير موجودة")
        if payload.organization_id not in {
            specimen.origin_organization_id, specimen.current_organization_id
        }:
            raise ValidationError("العينة لا ترتبط بالمؤسسة المحددة")
    try:
        schema = json.loads(template.schema_json)
        validate_form_payload(schema, payload.payload)
    except (ValueError, json.JSONDecodeError) as exc:
        raise ValidationError(str(exc)) from exc
    row = FormSubmission(
        template_id=str(template.id),
        specimen_id=payload.specimen_id,
        organization_id=payload.organization_id,
        template_version=template.version,
        payload_json=canonical_payload,
        idempotency_key=payload.idempotency_key,
        status="submitted",
        submitted_by=str(current_user.id),
        submitted_at=datetime.now(timezone.utc).replace(tzinfo=None),
    )
    db.add(row)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        duplicate = db.query(FormSubmission).filter(
            FormSubmission.idempotency_key == payload.idempotency_key
        ).first()
        if duplicate:
            same_submission = (
                duplicate.template_id == payload.template_id
                and duplicate.organization_id == payload.organization_id
                and duplicate.specimen_id == payload.specimen_id
                and duplicate.payload_json == canonical_payload
            )
            if same_submission:
                return {
                    "id": str(duplicate.id), "template_id": duplicate.template_id,
                    "template_version": duplicate.template_version,
                    "status": duplicate.status,
                    "submitted_at": duplicate.submitted_at.isoformat(),
                }
            raise ConflictError("مفتاح إرسال النموذج مستخدم مع بيانات مختلفة") from exc
        raise ConflictError("تعارض أثناء حفظ النموذج؛ أعد المحاولة بنفس مفتاح العملية") from exc
    db.refresh(row)
    return {
        "id": str(row.id), "template_id": row.template_id,
        "template_version": row.template_version, "status": row.status,
        "submitted_at": row.submitted_at.isoformat(),
    }
