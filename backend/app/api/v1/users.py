import hashlib
import io
import json
import zipfile
from pathlib import PurePosixPath

from fastapi import APIRouter, Depends, File, Query, Request, UploadFile
from sqlalchemy.orm import Session
from openpyxl.utils.exceptions import InvalidFileException
from xml.etree.ElementTree import ParseError

from app.api.container_deps import get_user_service
from app.api.deps import require_permission
from app.core.audit import log_audit
from app.core.exceptions import ValidationError
from app.core.response_envelope import paginated_response
from app.db.session import get_db
from app.models.user import User
from app.schemas.auth import UserCreate, UserResponse, UserUpdate
from app.services.staff_excel_assistant import analyze_staff_workbook

router = APIRouter(prefix="/users", tags=["المستخدمين"])


@router.get("")
def list_users(
    page: int = Query(1, ge=1),
    limit: int = Query(20, le=100),
    role: str = Query("", description="تصفية حسب الصلاحية"),
    status: str = Query("", pattern="^(active|inactive)?$", description="تصفية حسب حالة الحساب"),
    q: str = Query("", max_length=120, description="بحث باسم المستخدم أو الاسم الكامل"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("view_users")),
):
    svc = get_user_service(db)
    items, total = svc.list_users(
        page=page, limit=limit, role=role, status=status, search=q,
        current_user=current_user,
    )
    return paginated_response(
        items=[UserResponse.model_validate(u).model_dump(mode="json") for u in items],
        total=total,
        page=page,
        per_page=limit,
    )


@router.post("", response_model=UserResponse, status_code=201)
def create_user(
    payload: UserCreate,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("manage_users")),
):
    svc = get_user_service(db)
    return svc.create_user(
        username=payload.username,
        full_name=payload.full_name,
        password=payload.password,
        role=payload.role,
        organization_id=payload.organization_id,
        employee_code=payload.employee_code,
        job_title=payload.job_title,
        grade=payload.grade,
        request=request,
        current_user=current_user,
    )


@router.post("/import/analysis")
async def analyze_staff_import_file(
    request: Request,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("manage_users")),
):
    """Analyze XLSX structure in-process; never creates accounts or calls external AI."""
    filename = (file.filename or "").casefold()
    if not filename.endswith(".xlsx"):
        raise ValidationError("ارفع ملف Excel بصيغة XLSX فقط؛ ملفات XLS وXLSM غير مدعومة")
    payload = await file.read(5 * 1024 * 1024 + 1)
    if not payload or len(payload) > 5 * 1024 * 1024:
        raise ValidationError("حجم ملف Excel يجب ألا يتجاوز 5 ميغابايت")
    try:
        with zipfile.ZipFile(io.BytesIO(payload)) as archive:
            entries = archive.infolist()
            names = [entry.filename for entry in entries]
            if len(entries) > 200 or len(names) != len(set(names)):
                raise ValidationError("ملف Excel يحتوي مكونات مكررة أو عدداً غير مقبول من المكونات")
            if any(
                entry.flag_bits & 0x1
                or PurePosixPath(entry.filename).is_absolute()
                or ".." in PurePosixPath(entry.filename).parts
                for entry in entries
            ):
                raise ValidationError("مسارات أو مكونات ملف Excel غير مسموحة")
            blocked_prefixes = ("xl/externalLinks/", "xl/embeddings/", "xl/activeX/")
            if any(
                name.startswith(blocked_prefixes)
                or name in {"xl/connections.xml", "xl/vbaProject.bin"}
                for name in names
            ):
                raise ValidationError("الروابط الخارجية والمحتوى النشط غير مدعوم في ملفات الموظفين")
            uncompressed_size = sum(entry.file_size for entry in entries)
            compressed_size = max(1, sum(entry.compress_size for entry in entries))
            if uncompressed_size > 50 * 1024 * 1024 or uncompressed_size / compressed_size > 150:
                raise ValidationError("محتوى ملف Excel مضغوط بصورة غير آمنة أو يتجاوز الحد المسموح")
            if "[Content_Types].xml" not in names or "xl/workbook.xml" not in names:
                raise ValidationError("الملف المرفوع ليس مصنف XLSX صالحاً")
            if archive.testzip() is not None:
                raise ValidationError("ملف Excel تالف؛ فشل فحص سلامة مكوناته")
        analysis = analyze_staff_workbook(io.BytesIO(payload))
    except ValidationError:
        raise
    except (zipfile.BadZipFile, InvalidFileException, ParseError, KeyError, OSError, TypeError, ValueError) as exc:
        raise ValidationError("تعذر قراءة ملف Excel؛ تحقق من سلامة المصنف والعناوين") from exc
    analysis["account_creation_performed"] = False
    analysis["approval_required"] = True
    log_audit(
        user_id=str(current_user.id),
        action_type="staff_workbook_analysis",
        request=request,
        details=json.dumps(
            {
                "file_size_bytes": len(payload),
                "sha256": hashlib.sha256(payload).hexdigest(),
                "data_rows": int(analysis.get("data_rows", 0)),
                "account_creation_performed": False,
                "approval_required": True,
            },
            sort_keys=True,
        ),
        db=db,
    )
    return analysis


@router.get("/{user_id}", response_model=UserResponse)
def get_user(
    user_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("view_users")),
):
    svc = get_user_service(db)
    return svc.get_user(user_id, current_user=current_user)


@router.put("/{user_id}", response_model=UserResponse)
def update_user(
    user_id: str,
    payload: UserUpdate,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("manage_users")),
):
    svc = get_user_service(db)
    return svc.update_user(
        user_id,
        full_name=payload.full_name,
        role=payload.role,
        status=payload.status,
        password=payload.password,
        organization_id=payload.organization_id,
        employee_code=payload.employee_code,
        job_title=payload.job_title,
        grade=payload.grade,
        employment_status=payload.employment_status,
        administrative_order_number=payload.administrative_order_number,
        administrative_order_date=payload.administrative_order_date,
        administrative_issuing_authority=payload.administrative_issuing_authority,
        administrative_effective_date=payload.administrative_effective_date,
        administrative_notes=payload.administrative_notes,
        request=request,
        current_user=current_user,
    )


@router.delete("/{user_id}", status_code=204)
def delete_user(
    user_id: str,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("manage_users")),
):
    svc = get_user_service(db)
    svc.delete_user(user_id, request=request, current_user=current_user)
