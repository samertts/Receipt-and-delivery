from typing import Any

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.container_deps import get_sync_service
from app.api.deps import require_permission
from app.core.config import settings
from app.core.exceptions import AppException
from app.core.response_envelope import wrap_response
from app.db.session import get_db
from app.models.user import User

router = APIRouter(prefix="/sync", tags=["المزامنة"])


def _ensure_legacy_sync_enabled() -> None:
    """Fail closed for unscoped legacy sync outside local development and tests.

    The generic SyncLog store has no tenant or user ownership columns. In a
    shared environment, its pull endpoint can expose another institution's
    queued payloads. BLS specimen offline registration uses dedicated,
    organization-scoped specimen endpoints instead.
    """
    environment = settings.environment.strip().lower()
    if environment not in {"development", "dev", "test"}:
        raise AppException(
            status_code=410,
            detail=(
                "المزامنة العامة القديمة غير متاحة في البيئات المشتركة؛ "
                "استخدم مسارات BLS-Track المخصصة للعينات إلى حين اعتماد "
                "مزامنة متعددة المؤسسات ومقيدة بهوية الجهاز والمؤسسة."
            ),
            error_code="LEGACY_SYNC_DISABLED",
        )


class SyncEntry(BaseModel):
    entity_type: str = Field(..., max_length=50)
    entity_id: int
    action: str = Field(..., pattern="^(create|update|delete)$")
    idempotency_key: str = Field(..., min_length=1, max_length=160)
    payload: dict[str, Any] = Field(default_factory=dict)


class SyncPushRequest(BaseModel):
    entries: list[SyncEntry] = Field(..., max_length=1000)
    device_id: str = Field(default="", max_length=100)
    branch_id: str = Field(default="", max_length=100)


@router.post("/push")
def sync_push(
    request: SyncPushRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("sync_data")),
):
    _ensure_legacy_sync_enabled()
    svc = get_sync_service(db)
    data = svc.push(
        entries=[entry.model_dump() for entry in request.entries],
        device_id=request.device_id,
        branch_id=request.branch_id,
        request=None,
        current_user=current_user,
    )
    return wrap_response(
        data=data,
        message=f"تم استلام {data['accepted']} عناصر مزامنة",
    )


@router.get("/pull")
def sync_pull(
    since: str = Query(
        "", description="ISO timestamp — return entries after this time"
    ),
    device_id: str = Query("", description="Filter by device ID"),
    branch_id: str = Query("", description="Filter by branch ID"),
    limit: int = Query(100, ge=1, le=1000),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("sync_data")),
):
    _ensure_legacy_sync_enabled()
    svc = get_sync_service(db)
    data = svc.pull(
        since=since,
        device_id=device_id,
        branch_id=branch_id,
        limit=limit,
    )
    return wrap_response(
        data=data,
        message=f"تم سحب {data['count']} عناصر مزامنة",
    )


@router.get("/status")
def sync_status(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("sync_data")),
):
    _ensure_legacy_sync_enabled()
    svc = get_sync_service(db)
    data = svc.status()
    return wrap_response(data=data, message="حالة المزامنة")
