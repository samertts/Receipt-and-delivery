from __future__ import annotations

import hashlib
import json
import io
import os
import re
import tempfile
import uuid
import warnings
from datetime import date
from pathlib import Path
from urllib.parse import quote

from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import Response
from PIL import Image, UnidentifiedImageError
from sqlalchemy.orm import Session
from starlette.concurrency import run_in_threadpool

from app.api.container_deps import get_organization_service, get_user_service
from app.api.deps import require_permission
from app.core.audit import log_audit
from app.core.config import settings
from app.core.exceptions import NotFoundError, ValidationError
from app.db.session import get_db
from app.models.administrative_order_document import AdministrativeOrderDocument
from app.services.administrative_order_service import AdministrativeOrderService
from app.services.archive_crypto import (
    ArchiveEncryptionError,
    decrypt_archive_bytes,
    encrypt_archive_bytes,
    is_encrypted_archive,
)
from app.services.malware_scanner import MalwareDetected, ScannerUnavailable, scan_payload
from app.models.user import User

router = APIRouter(prefix="/administrative-orders", tags=["أرشيف الأوامر الإدارية"])

MAX_DOCUMENT_BYTES = 10 * 1024 * 1024
MAX_IMAGE_PIXELS = 30_000_000
STORAGE_KEY = "administrative-orders"


def _storage_root() -> Path:
    return (Path(settings.storage_root).resolve() / STORAGE_KEY).resolve()


def _safe_document_path(stored_path: str) -> Path:
    root = _storage_root()
    candidate = (root / stored_path).resolve()
    try:
        candidate.relative_to(root)
    except ValueError as exc:
        raise NotFoundError("ملف الأمر الإداري غير متاح") from exc
    return candidate


def _safe_original_name(filename: str | None) -> str:
    raw = Path(filename or "administrative-order").name
    cleaned = re.sub(r"[^\w.() -]", "_", raw, flags=re.UNICODE).strip(" .")
    return (cleaned or "administrative-order")[:255]


def _normalize_document(payload: bytes, declared_type: str) -> tuple[bytes, str, str]:
    if not payload or len(payload) > MAX_DOCUMENT_BYTES:
        raise ValidationError("حجم المستند يجب ألا يتجاوز 10 ميغابايت")

    if payload.startswith(b"%PDF-"):
        if declared_type != "application/pdf":
            raise ValidationError("نوع الملف المعلن لا يطابق محتوى PDF")
        if b"%%EOF" not in payload[-1024:]:
            raise ValidationError("ملف PDF غير مكتمل أو تالف")
        return payload, "application/pdf", ".pdf"

    if declared_type not in {"image/jpeg", "image/png"}:
        raise ValidationError("الصيغ المسموحة هي PDF وJPEG وPNG فقط")

    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            with Image.open(io.BytesIO(payload)) as image:
                expected_format = {"image/jpeg": "JPEG", "image/png": "PNG"}.get(declared_type)
                if image.format not in {"JPEG", "PNG"} or image.format != expected_format:
                    raise ValidationError("محتوى الصورة لا يطابق النوع المعلن")
                if image.width * image.height > MAX_IMAGE_PIXELS:
                    raise ValidationError("أبعاد الصورة تتجاوز الحد الآمن")
                image.load()
                normalized = image.convert("RGB")
                output = io.BytesIO()
                normalized.save(output, format="JPEG", quality=92, optimize=True)
                return output.getvalue(), "image/jpeg", ".jpg"
    except ValidationError:
        raise
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError, Image.DecompressionBombWarning) as exc:
        raise ValidationError("الصورة تالفة أو غير صالحة") from exc


def _document_summary(document: AdministrativeOrderDocument) -> dict:
    return {
        "id": str(document.id),
        "target_type": document.target_type,
        "employee_id": document.employee_id,
        "organization_id": document.organization_id,
        "order_number": document.order_number,
        "order_date": document.order_date.isoformat(),
        "issuing_authority": document.issuing_authority,
        "effective_date": document.effective_date.isoformat() if document.effective_date else None,
        "notes": document.notes,
        "original_name": document.original_name,
        "content_type": document.content_type,
        "sha256_hash": document.sha256_hash,
        "size_bytes": document.size_bytes,
        "uploaded_by_user_id": document.uploaded_by_user_id,
        "created_at": document.created_at.isoformat() if document.created_at else None,
    }


def _assert_archive_security_ready() -> None:
    """Fail closed in deployed environments unless scanning and authenticated encryption are configured."""
    if settings.environment.lower() in {"prod", "production", "staging"}:
        if (
            not settings.malware_scan_required
            or not settings.clamav_host
            or not settings.archive_encryption_key
        ):
            raise HTTPException(
                status_code=503,
                detail="أرشيف الأوامر الإدارية يتطلب فحص ClamAV الإلزامي ومفتاح تشفير التخزين قبل الاستخدام",
            )
        try:
            # Validate key format before accepting an upload.
            encrypt_archive_bytes(b"configuration-check", encoded_key=settings.archive_encryption_key,
                                  storage_name="configuration-check")
        except ArchiveEncryptionError as exc:
            raise HTTPException(status_code=503, detail="مفتاح تشفير الأرشيف غير صالح") from exc


async def _archive_order(
    *,
    target_type: str,
    target_id: str,
    order_number: str,
    order_date: date,
    issuing_authority: str,
    effective_date: date | None,
    notes: str,
    file: UploadFile,
    current_user: User,
    db: Session,
    request: Request,
) -> dict:
    _assert_archive_security_ready()
    archive_service = AdministrativeOrderService(db)
    normalized_number = order_number.strip()
    normalized_authority = issuing_authority.strip()
    if not normalized_number or not normalized_authority:
        raise ValidationError("رقم الأمر الإداري والجهة المصدرة حقول إلزامية")
    if len(normalized_number) > 120 or len(normalized_authority) > 180:
        raise ValidationError("بيانات الأمر الإداري تتجاوز الطول المسموح")

    payload = await file.read(MAX_DOCUMENT_BYTES + 1)
    if len(payload) > MAX_DOCUMENT_BYTES:
        raise ValidationError("حجم المستند يجب ألا يتجاوز 10 ميغابايت")
    normalized, content_type, suffix = await run_in_threadpool(
        _normalize_document, payload, file.content_type or ""
    )
    digest = hashlib.sha256(normalized).hexdigest()
    scan_result = None
    if settings.malware_scan_required:
        try:
            scan_result = await run_in_threadpool(
                scan_payload,
                normalized,
                host=settings.clamav_host,
                port=settings.clamav_port,
                timeout_seconds=settings.clamav_timeout_seconds,
                max_signature_age_hours=settings.malware_scan_max_signature_age_hours,
            )
        except MalwareDetected as exc:
            log_audit(
                user_id=str(current_user.id),
                action_type="administrative_order_upload_blocked_malware",
                request=request,
                details=(
                    f"منع رفع ملف مصاب: type={target_type}; target={target_id}; "
                    f"sha256={digest}; signature={str(exc)[:160]}"
                ),
                changes_json=json.dumps(
                    {
                        "target_type": target_type,
                        "target_id": target_id,
                        "sha256": digest,
                        "scan_status": "infected",
                        "signature": str(exc)[:160],
                    },
                    ensure_ascii=False,
                    sort_keys=True,
                ),
                db=db,
            )
            raise HTTPException(
                status_code=422,
                detail="تم رفض الملف بعد اكتشاف محتوى ضار؛ لم يتم حفظه",
            ) from exc
        except ScannerUnavailable as exc:
            log_audit(
                user_id=str(current_user.id),
                action_type="administrative_order_upload_blocked_scanner_unavailable",
                request=request,
                details=(
                    f"تعذر فحص الملف؛ تم رفض الرفع: type={target_type}; "
                    f"target={target_id}; sha256={digest}; reason={str(exc)[:160]}"
                ),
                changes_json=json.dumps(
                    {
                        "target_type": target_type,
                        "target_id": target_id,
                        "sha256": digest,
                        "scan_status": "unavailable",
                        "reason": str(exc)[:160],
                    },
                    ensure_ascii=False,
                    sort_keys=True,
                ),
                db=db,
            )
            raise HTTPException(
                status_code=503,
                detail="خدمة فحص الملفات غير متاحة أو توقيعاتها قديمة؛ لم يتم حفظ المستند",
            ) from exc
    elif settings.environment.lower() in {"prod", "production", "staging"}:
        raise HTTPException(
            status_code=503,
            detail="فحص ClamAV غير مفعّل؛ لم يتم حفظ المستند",
        )

    root = _storage_root()
    root.mkdir(parents=True, exist_ok=True, mode=0o700)
    storage_name = f"{uuid.uuid4().hex}{suffix}"
    target = (root / storage_name).resolve()
    if not target.is_relative_to(root):
        raise ValidationError("مسار التخزين غير صالح")

    stored_payload = (
        await run_in_threadpool(
            encrypt_archive_bytes,
            normalized,
            encoded_key=settings.archive_encryption_key,
            storage_name=storage_name,
        )
        if settings.archive_encryption_key
        else normalized
    )

    fd, temporary_name = tempfile.mkstemp(prefix="order-", suffix=".tmp", dir=root)
    temporary = Path(temporary_name)
    try:
        os.fchmod(fd, 0o600)
        with os.fdopen(fd, "wb") as stream:
            stream.write(stored_payload)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, target)

        document = AdministrativeOrderDocument(
            target_type=target_type,
            employee_id=target_id if target_type == "employee" else None,
            organization_id=target_id if target_type == "organization" else None,
            order_number=normalized_number,
            order_date=order_date,
            issuing_authority=normalized_authority,
            effective_date=effective_date,
            notes=(notes or "").strip()[:2000],
            original_name=_safe_original_name(file.filename),
            storage_name=storage_name,
            content_type=content_type,
            sha256_hash=digest,
            size_bytes=len(normalized),
            path=storage_name,
            uploaded_by_user_id=str(current_user.id),
        )
        archive_service.add(document)
        archive_service.flush()
        log_audit(
            user_id=str(current_user.id),
            action_type="administrative_order_archived",
            request=request,
            details=(
                f"أرشفة أمر إداري: type={target_type}; target={target_id}; "
                f"order={normalized_number}; sha256={digest}; "
                f"scan_engine={scan_result.engine_version if scan_result else 'development-skip'}; "
                f"signature_db={scan_result.signature_database_version if scan_result else 'n/a'}"
            ),
            changes_json=json.dumps(
                {
                    "target_type": target_type,
                    "target_id": target_id,
                    "order_number": normalized_number,
                    "sha256": digest,
                    "size_bytes": len(normalized),
                    "content_type": content_type,
                    "scan_status": "clean" if scan_result else "development-skip",
                    "scanner_engine_version": scan_result.engine_version if scan_result else None,
                    "signature_database_version": scan_result.signature_database_version if scan_result else None,
                    "signature_database_date": scan_result.signature_database_date.isoformat() if scan_result else None,
                },
                ensure_ascii=False,
                sort_keys=True,
            ),
            db=db,
        )
        return _document_summary(document)
    except Exception:
        target.unlink(missing_ok=True)
        archive_service.rollback()
        raise
    finally:
        temporary.unlink(missing_ok=True)


@router.post("/employees/{user_id}", status_code=201)
async def archive_employee_order(
    user_id: str,
    request: Request,
    order_number: str = Form(..., max_length=120),
    order_date: date = Form(...),
    issuing_authority: str = Form(..., max_length=180),
    effective_date: date | None = Form(None),
    notes: str = Form("", max_length=2000),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("manage_users")),
):
    get_user_service(db).get_user(user_id, current_user=current_user)
    return await _archive_order(
        target_type="employee", target_id=user_id, order_number=order_number,
        order_date=order_date, issuing_authority=issuing_authority,
        effective_date=effective_date, notes=notes, file=file,
        current_user=current_user, db=db, request=request,
    )


@router.post("/organizations/{org_id}", status_code=201)
async def archive_organization_order(
    org_id: str,
    request: Request,
    order_number: str = Form(..., max_length=120),
    order_date: date = Form(...),
    issuing_authority: str = Form(..., max_length=180),
    effective_date: date | None = Form(None),
    notes: str = Form("", max_length=2000),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("manage_organizations")),
):
    get_organization_service(db).get_organization(org_id, current_user=current_user)
    return await _archive_order(
        target_type="organization", target_id=org_id, order_number=order_number,
        order_date=order_date, issuing_authority=issuing_authority,
        effective_date=effective_date, notes=notes, file=file,
        current_user=current_user, db=db, request=request,
    )


@router.get("/employees/{user_id}")
def list_employee_orders(
    user_id: str,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("view_users")),
):
    get_user_service(db).get_user(user_id, current_user=current_user)
    rows = AdministrativeOrderService(db).list_for_employee(user_id)
    log_audit(
        user_id=str(current_user.id),
        action_type="administrative_order_employee_archive_listed",
        request=request,
        details=f"عرض أرشيف الأوامر الإدارية للموظف: employee={user_id}; count={len(rows)}",
        changes_json=json.dumps(
            {"employee_id": user_id, "document_count": len(rows)},
            ensure_ascii=False,
            sort_keys=True,
        ),
        db=db,
    )
    response.headers["Cache-Control"] = "private, no-store"
    return [_document_summary(row) for row in rows]


@router.get("/organizations/{org_id}")
def list_organization_orders(
    org_id: str,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("manage_organizations")),
):
    get_organization_service(db).get_organization(org_id, current_user=current_user)
    rows = AdministrativeOrderService(db).list_for_organization(org_id)
    log_audit(
        user_id=str(current_user.id),
        action_type="administrative_order_organization_archive_listed",
        request=request,
        details=f"عرض أرشيف الأوامر الإدارية للمؤسسة: organization={org_id}; count={len(rows)}",
        changes_json=json.dumps(
            {"organization_id": org_id, "document_count": len(rows)},
            ensure_ascii=False,
            sort_keys=True,
        ),
        db=db,
    )
    response.headers["Cache-Control"] = "private, no-store"
    return [_document_summary(row) for row in rows]


@router.get("/documents/{document_id}/download")
def download_administrative_order(
    document_id: str,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("view_users")),
):
    document = AdministrativeOrderService(db).get(document_id)
    if not document:
        raise NotFoundError("الأمر الإداري غير موجود")
    if document.target_type == "employee" and document.employee_id:
        get_user_service(db).get_user(document.employee_id, current_user=current_user)
    elif document.target_type == "organization" and document.organization_id:
        if current_user.role == "user":
            raise HTTPException(status_code=403, detail="غير مصرح")
        get_organization_service(db).get_organization(
            document.organization_id, current_user=current_user
        )
    else:
        raise NotFoundError("سجل الأمر الإداري غير صالح")

    path = _safe_document_path(document.path)
    if not path.is_file():
        raise NotFoundError("ملف الأمر الإداري غير موجود على الخادم")
    stored_payload = path.read_bytes()
    try:
        if is_encrypted_archive(stored_payload):
            if not settings.archive_encryption_key:
                raise ArchiveEncryptionError("Archive encryption key is not configured")
            payload = decrypt_archive_bytes(
                stored_payload,
                encoded_key=settings.archive_encryption_key,
                storage_name=document.storage_name,
            )
        elif settings.environment.lower() in {"prod", "production", "staging"}:
            raise ArchiveEncryptionError("Unencrypted archive blob rejected in deployed environment")
        else:
            payload = stored_payload
    except ArchiveEncryptionError as exc:
        raise HTTPException(status_code=409, detail="تعذر فك تشفير ملف الأمر الإداري والتحقق منه") from exc
    if len(payload) != document.size_bytes or hashlib.sha256(payload).hexdigest() != document.sha256_hash:
        raise HTTPException(status_code=409, detail="فشل التحقق من سلامة ملف الأمر الإداري")
    # Audit only after authorization and integrity checks succeed. Serve the
    # exact verified bytes rather than reopening the path (TOCTOU protection).
    log_audit(
        user_id=str(current_user.id),
        action_type="administrative_order_downloaded",
        request=request,
        details=(
            f"تنزيل أمر إداري: document={document.id}; "
            f"type={document.target_type}; order={document.order_number}; "
            f"sha256={document.sha256_hash}"
        ),
        changes_json=json.dumps(
            {
                "document_id": str(document.id),
                "target_type": document.target_type,
                "target_id": document.employee_id or document.organization_id,
                "order_number": document.order_number,
                "sha256": document.sha256_hash,
                "size_bytes": document.size_bytes,
            },
            ensure_ascii=False,
            sort_keys=True,
        ),
        db=db,
    )
    return Response(
        content=payload,
        media_type="application/octet-stream",
        headers={
            "Content-Disposition": f"attachment; filename*=UTF-8''{quote(document.original_name, safe='')}",
            "Cache-Control": "private, no-store",
            "X-Content-Type-Options": "nosniff",
            "Content-Security-Policy": "default-src 'none'; sandbox",
        },
    )
