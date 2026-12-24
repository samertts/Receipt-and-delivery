from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy.orm import Session

from app.api.container_deps import get_organization_service
from app.api.deps import require_permission
from app.core.response_envelope import paginated_response
from app.db.session import get_db
from app.models.user import User
from app.schemas.transaction import OrganizationCreate, OrganizationResponse, OrganizationUpdate

router = APIRouter(prefix="/organizations", tags=["المؤسسات"])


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
        email=payload.email, logo_path=payload.logo_path, request=request, current_user=current_user
    )


@router.get("/{org_id}", response_model=OrganizationResponse)
def get_organization(org_id: str, db: Session = Depends(get_db),
                     current_user: User = Depends(require_permission("view_organizations"))):
    return get_organization_service(db).get_organization(org_id, current_user=current_user)


@router.put("/{org_id}", response_model=OrganizationResponse)
def update_organization(org_id: str, payload: OrganizationUpdate, request: Request,
                        db: Session = Depends(get_db),
                        current_user: User = Depends(require_permission("manage_organizations"))):
    return get_organization_service(db).update_organization(
        org_id, name=payload.name, code=payload.code, org_type=payload.org_type,
        governorate=payload.governorate, parent_organization_id=payload.parent_organization_id,
        facility_level=payload.facility_level, status=payload.status, address=payload.address,
        phone=payload.phone, email=payload.email, request=request, current_user=current_user
    )


@router.delete("/{org_id}", status_code=204)
def delete_organization(org_id: str, request: Request, db: Session = Depends(get_db),
                        current_user: User = Depends(require_permission("manage_organizations"))):
    get_organization_service(db).delete_organization(
        org_id, request=request, current_user=current_user
    )
