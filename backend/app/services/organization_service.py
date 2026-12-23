"""Organization service — hierarchical, history-preserving organization CRUD."""

from __future__ import annotations

from typing import Any

from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.core.audit import log_audit
from app.core.exceptions import ConflictError, NotFoundError, ValidationError
from app.models.organization import Organization
from app.models.user import User
from app.repositories import OrganizationRepository


class OrganizationService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = OrganizationRepository(db)

    def list_organizations(
        self, page: int = 1, limit: int = 20
    ) -> tuple[list[Organization], int]:
        return self.repo.list(page=page, limit=limit, order_by="name", desc=False)

    def _validate_parent(self, parent_id: str | None, org_id: str | None = None) -> None:
        if not parent_id:
            return
        if org_id and parent_id == org_id:
            raise ValidationError("لا يمكن أن تكون المؤسسة تابعة لنفسها")
        parent = self.repo.get(parent_id)
        if not parent or parent.status != "active":
            raise NotFoundError("المؤسسة الأعلى غير موجودة أو غير فعالة")
        visited: set[str] = set()
        current = parent
        while current:
            current_id = str(current.id)
            if current_id in visited:
                raise ConflictError("يوجد خلل أو تكرار دائري في الهيكل المؤسسي")
            visited.add(current_id)
            if org_id and current_id == org_id:
                raise ValidationError("لا يمكن إنشاء دورة في الهيكل المؤسسي")
            current = self.repo.get(current.parent_organization_id) if current.parent_organization_id else None

    def create_organization(
        self,
        name: str,
        code: str,
        address: str = "",
        phone: str = "",
        email: str = "",
        logo_path: str = "",
        org_type: str = "other",
        governorate: str = "",
        parent_organization_id: str | None = None,
        facility_level: str = "other",
        request: Any = None,
        current_user: User | None = None,
    ) -> Organization:
        existing = self.db.query(Organization).filter(Organization.code == code).first()
        if existing:
            raise ConflictError(f"رمز المؤسسة {code} موجود مسبقاً")
        self._validate_parent(parent_organization_id)
        org = self.repo.create(
            name=name,
            code=code,
            address=address,
            phone=phone,
            email=email,
            logo_path=logo_path,
            org_type=org_type,
            governorate=governorate,
            parent_organization_id=parent_organization_id,
            facility_level=facility_level,
        )
        log_audit(
            user_id=str(current_user.id) if current_user else "system",
            action_type="org_created",
            request=request,
            details=f"إنشاء مؤسسة: {org.name} ({org.code})",
            db=self.db,
        )
        return org

    def get_organization(self, org_id: str) -> Organization:
        org = self.repo.get(org_id)
        if not org:
            raise NotFoundError("المؤسسة غير موجودة")
        return org

    def update_organization(
        self,
        org_id: str,
        name: str | None = None,
        code: str | None = None,
        address: str | None = None,
        phone: str | None = None,
        email: str | None = None,
        org_type: str | None = None,
        governorate: str | None = None,
        parent_organization_id: str | None = None,
        facility_level: str | None = None,
        status: str | None = None,
        request: Any = None,
        current_user: User | None = None,
    ) -> Organization:
        org = self.repo.get(org_id)
        if not org:
            raise NotFoundError("المؤسسة غير موجودة")
        update_kwargs: dict[str, Any] = {}
        if name is not None:
            update_kwargs["name"] = name
        if code is not None:
            existing = self.db.query(Organization).filter(
                Organization.code == code, Organization.id != org_id
            ).first()
            if existing:
                raise ConflictError(f"رمز المؤسسة {code} موجود مسبقاً")
            update_kwargs["code"] = code
        if address is not None:
            update_kwargs["address"] = address
        if phone is not None:
            update_kwargs["phone"] = phone
        if email is not None:
            update_kwargs["email"] = email
        if org_type is not None:
            update_kwargs["org_type"] = org_type
        if governorate is not None:
            update_kwargs["governorate"] = governorate
        if facility_level is not None:
            update_kwargs["facility_level"] = facility_level
        if parent_organization_id is not None:
            self._validate_parent(parent_organization_id, org_id=org_id)
            update_kwargs["parent_organization_id"] = parent_organization_id
        if status is not None:
            if status == "inactive":
                children = self.db.query(Organization).filter(
                    Organization.parent_organization_id == org_id,
                    Organization.status == "active",
                ).first()
                if children:
                    raise ConflictError("عطّل المؤسسات التابعة أو انقلها أولاً")
            update_kwargs["status"] = status
        if update_kwargs:
            org = self.repo.update(org_id, **update_kwargs)
        log_audit(
            user_id=str(current_user.id) if current_user else "system",
            action_type="org_updated",
            request=request,
            details=f"تحديث مؤسسة: {org.name}",
            db=self.db,
        )
        return org

    def delete_organization(
        self, org_id: str, request: Any = None, current_user: User | None = None
    ) -> None:
        # Organizations are never physically deleted; all historical specimen references remain valid.
        self.update_organization(
            org_id,
            status="inactive",
            request=request,
            current_user=current_user,
        )
