import io
import zipfile

from fastapi import APIRouter, Depends, File, Query, Request, UploadFile
from sqlalchemy.orm import Session

from app.api.container_deps import get_user_service
from app.api.deps import require_permission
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
    file: UploadFile = File(...),
    current_user: User = Depends(require_permission("manage_users")),
):
    """Analyze XLSX headers locally; this endpoint never creates user accounts."""
    filename = (file.filename or "").casefold()
    if not filename.endswith(".xlsx"):
        raise ValidationError("ارفع ملف Excel بصيغة XLSX فقط؛ ملفات XLS وXLSM غير مدعومة")
    payload = await file.read(5 * 1024 * 1024 + 1)
    if not payload or len(payload) > 5 * 1024 * 1024:
        raise ValidationError("حجم ملف Excel يجب ألا يتجاوز 5 ميغابايت")
    try:
        with zipfile.ZipFile(io.BytesIO(payload)) as archive:
            entries = archive.infolist()
            if len(entries) > 200:
                raise ValidationError("ملف Excel يحتوي عدداً غير مقبول من المكونات")
            uncompressed_size = sum(entry.file_size for entry in entries)
            compressed_size = max(1, sum(entry.compress_size for entry in entries))
            if uncompressed_size > 50 * 1024 * 1024 or uncompressed_size / compressed_size > 150:
                raise ValidationError("محتوى ملف Excel مضغوط بصورة غير آمنة أو يتجاوز الحد المسموح")
            names = set(archive.namelist())
            if "[Content_Types].xml" not in names or "xl/workbook.xml" not in names:
                raise ValidationError("الملف المرفوع ليس مصنف XLSX صالحاً")
        analysis = analyze_staff_workbook(io.BytesIO(payload))
    except ValidationError:
        raise
    except (zipfile.BadZipFile, KeyError, OSError, ValueError) as exc:
        raise ValidationError("تعذر قراءة ملف Excel؛ تحقق من سلامة المصنف والعناوين") from exc
    analysis["filename"] = (file.filename or "workbook.xlsx")[:120]
    analysis["account_creation_performed"] = False
    analysis["approval_required"] = True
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
