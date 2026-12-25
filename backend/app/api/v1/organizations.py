from __future__ import annotations

import io
import os
import tempfile
import uuid
import warnings
from pathlib import Path

from fastapi import APIRouter, Depends, File, Query, Request, UploadFile
from fastapi.responses import FileResponse
from PIL import Image, UnidentifiedImageError
from sqlalchemy.orm import Session

from app.api.container_deps import get_organization_service
from app.api.deps import require_permission
from app.core.audit import log_audit
from app.core.config import settings
from app.core.exceptions import NotFoundError, ValidationError
from app.core.response_envelope import paginated_response
from app.db.session import get_db
from app.models.organization import Organization
from app.models.user import User
from app.schemas.transaction import OrganizationCreate, OrganizationResponse, OrganizationUpdate

router = APIRouter(prefix="/organizations", tags=["المؤسسات"])

MAX_LOGO_BYTES = 2 * 1024 * 1024
MAX_LOGO_DIMENSION = 2048
LOGO_STORAGE_KEY = "organization-logos"


def _logo_storage_dir() -> Path:
    return (Path(settings.storage_root).resolve() / LOGO_STORAGE_KEY).resolve()


def _safe_logo_path(storage_key: str) -> Path:
    root = _logo_storage_dir()
    candidate = (Path(settings.storage_root).resolve() / storage_key).resolve()
    try:
        candidate.relative_to(root)
    except ValueError as exc:
        raise NotFoundError("ملف شعار المؤسسة غير متاح") from exc
    return candidate


def _normalize_logo(payload: bytes) -> bytes:
    if not payload or len(payload) > MAX_LOGO_BYTES:
        raise ValidationError("حجم الشعار يجب ألا يتجاوز 2 ميغابايت")
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            with Image.open(io.BytesIO(payload)) as image:
                if image.format not in {"PNG", "JPEG", "WEBP"}:
                    raise ValidationError("صيغة الشعار المسموحة PNG أو JPEG أو WEBP")
                if getattr(image, "n_frames", 1) != 1:
                    raise ValidationError("لا تقبل الصور المتحركة كشعار")
                if image.width > MAX_LOGO_DIMENSION or image.height > MAX_LOGO_DIMENSION or image.width * image.height > MAX_LOGO_DIMENSION * MAX_LOGO_DIMENSION:
                    raise ValidationError("أبعاد الشعار يجب ألا تتجاوز 2048×2048 بكسل")
                image.load()
                normalized = image.convert("RGBA")
                normalized.thumbnail((MAX_LOGO_DIMENSION, MAX_LOGO_DIMENSION), Image.Resampling.LANCZOS)
                output = io.BytesIO()
                normalized.save(output, format="PNG", optimize=True)
                return output.getvalue()
    except ValidationError:
        raise
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError, Image.DecompressionBombWarning) as exc:
        raise ValidationError("ملف الشعار تالف أو غير صالح كصورة") from exc


@router.get("")
def list_organizations(page: int = Query(1, ge=1),
                       limit: int = Query(20, ge=1, le=100),
                       active_only: bool = Query(False),
                       q: str = Query("", max_length=120, description="بحث باسم المؤسسة أو رمزها"),
                       db: Session = Depends(get_db),
                       current_user: User = Depends(require_permission("view_organizations"))):
    items, total = get_organization_service(db).list_organizations(
        page, limit, current_user=current_user, active_only=active_only, search=q
    )
    return paginated_response(
        items=[OrganizationResponse.model_validate(x).model_dump(mode="json") for x in items],
        total=total, page=page, per_page=limit
    )


@router.post("", response_model=OrganizationResponse, status_code=201)
def create_organization(payload: OrganizationCreate, request: Request,
                        db: Session = Depends(get_db),
                        current_user: User = Depends(require_permission("manage_organizations"))):
    return get_organization_service(db).create_organization(
        name=payload.name, code=payload.code, org_type=payload.org_type,
        governorate=payload.governorate, parent_organization_id=payload.parent_organization_id,
        facility_level=payload.facility_level, address=payload.address, phone=payload.phone,
        email=payload.email, logo_path="", request=request, current_user=current_user
    )


@router.get("/{org_id}", response_model=OrganizationResponse)
def get_organization(org_id: str, db: Session = Depends(get_db),
                     current_user: User = Depends(require_permission("view_organizations"))):
    return get_organization_service(db).get_organization(org_id, current_user=current_user)


@router.get("/{org_id}/staff-options")
def list_organization_staff_options(
    org_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("manage_organizations")),
):
    """Return only eligible staff in the requested organization for responsible assignment."""
    service = get_organization_service(db)
    service.get_organization(org_id, current_user=current_user)
    rows = (
        db.query(User)
        .filter(
            User.organization_id == org_id,
            User.status == "active",
            User.employment_status == "active",
        )
        .order_by(User.full_name.asc())
        .limit(250)
        .all()
    )
    return [
        {
            "id": str(user.id),
            "full_name": user.full_name,
            "job_title": user.job_title,
            "grade": user.grade,
            "role": user.role,
        }
        for user in rows
    ]


@router.post("/{org_id}/logo")
async def upload_organization_logo(
    org_id: str,
    request: Request,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("manage_organizations")),
):
    service = get_organization_service(db)
    organization = service.get_organization(org_id, current_user=current_user)
    locked_organization = (
        db.query(Organization)
        .filter(Organization.id == org_id)
        .with_for_update()
        .first()
    )
    if locked_organization is None:
        raise NotFoundError("المؤسسة غير موجودة")
    organization = locked_organization
    old_key = organization.logo_path or ""
    raw = await file.read(MAX_LOGO_BYTES + 1)
    normalized = _normalize_logo(raw)
    storage_dir = _logo_storage_dir()
    storage_dir.mkdir(parents=True, exist_ok=True)
    filename = f"org-{uuid.uuid4().hex}.png"
    target = storage_dir / filename
    fd, temporary_name = tempfile.mkstemp(prefix="logo-", suffix=".tmp", dir=storage_dir)
    temporary = Path(temporary_name)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(normalized)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, target)
        new_key = f"{LOGO_STORAGE_KEY}/{filename}"
        try:
            service.update_organization(
                org_id, logo_path=new_key, request=request, current_user=current_user
            )
        except Exception:
            db.rollback()
            try:
                persisted_key = (
                    db.query(Organization.logo_path)
                    .filter(Organization.id == org_id)
                    .scalar()
                )
            except Exception:
                # Retain the asset if persistence state cannot be established.
                persisted_key = new_key
            if persisted_key != new_key:
                target.unlink(missing_ok=True)
            raise
    finally:
        temporary.unlink(missing_ok=True)

    if old_key and old_key != new_key:
        other_reference = (
            db.query(Organization.id)
            .filter(Organization.logo_path == old_key, Organization.id != org_id)
            .first()
        )
        if other_reference is None:
            try:
                _safe_logo_path(old_key).unlink(missing_ok=True)
            except NotFoundError:
                pass
    return {"organization_id": org_id, "logo_path": new_key, "content_type": "image/png"}


@router.get("/{org_id}/logo")
def get_organization_logo(
    org_id: str,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("view_organizations")),
):
    organization = get_organization_service(db).get_organization(org_id, current_user=current_user)
    if not organization.logo_path:
        raise NotFoundError("لم يتم رفع شعار لهذه المؤسسة")
    path = _safe_logo_path(organization.logo_path)
    if not path.is_file():
        raise NotFoundError("ملف شعار المؤسسة غير موجود على الخادم")
    log_audit(
        user_id=str(current_user.id),
        action_type="organization_logo_downloaded",
        request=request,
        details=f"organization_id={org_id}",
        db=db,
    )
    return FileResponse(
        path, media_type="image/png", filename=f"organization-{org_id}-logo.png",
        headers={"Cache-Control": "private, no-store", "X-Content-Type-Options": "nosniff"},
    )


@router.put("/{org_id}", response_model=OrganizationResponse)
def update_organization(org_id: str, payload: OrganizationUpdate, request: Request,
                        db: Session = Depends(get_db),
                        current_user: User = Depends(require_permission("manage_organizations"))):
    return get_organization_service(db).update_organization(
        org_id, name=payload.name, code=payload.code, org_type=payload.org_type,
        governorate=payload.governorate, parent_organization_id=payload.parent_organization_id,
        facility_level=payload.facility_level, status=payload.status, address=payload.address,
        phone=payload.phone, email=payload.email,
        responsible_user_id=payload.responsible_user_id,
        administrative_order_number=payload.administrative_order_number,
        administrative_order_date=payload.administrative_order_date,
        administrative_issuing_authority=payload.administrative_issuing_authority,
        administrative_effective_date=payload.administrative_effective_date,
        administrative_notes=payload.administrative_notes,
        request=request, current_user=current_user
    )


@router.delete("/{org_id}", status_code=204)
def delete_organization(org_id: str, request: Request, db: Session = Depends(get_db),
                        current_user: User = Depends(require_permission("manage_organizations"))):
    get_organization_service(db).delete_organization(
        org_id, request=request, current_user=current_user
    )
