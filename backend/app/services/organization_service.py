"""Hierarchical organization service with scoped access and history retention."""

from __future__ import annotations

import json
from typing import Any

from sqlalchemy.orm import Session

from app.core.audit import log_audit
from app.core.exceptions import ConflictError, ForbiddenError, NotFoundError, ValidationError
from app.models.organization import Organization
from app.models.user import User
from app.repositories import OrganizationRepository
from app.services.organization_access import (
    organization_descendants,
    organization_scope,
    require_organization_access,
)


class OrganizationService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = OrganizationRepository(db)

    def list_organizations(self, page: int = 1, limit: int = 20,
                           current_user: User | None = None,
                           active_only: bool = False,
                           search: str = "") -> tuple[list[Organization], int]:
        query = self.db.query(Organization)
        if active_only:
            query = query.filter(Organization.status == "active")
        if current_user is not None:
            allowed = organization_scope(self.db, current_user)
            if allowed is not None:
                query = query.filter(Organization.id.in_(allowed))
        if search.strip():
            query = query.filter(
                Organization.name.contains(search.strip(), autoescape=True)
                | Organization.code.contains(search.strip(), autoescape=True)
            )
        total = query.count()
        rows = (query.order_by(Organization.name.asc())
                .offset((page - 1) * limit).limit(limit).all())
        return rows, total

    def _validate_parent(self, parent_id: str | None, org_id: str | None = None) -> None:
        if not parent_id:
            return
        if org_id and parent_id == org_id:
            raise ValidationError("لا يمكن أن تكون المؤسسة تابعة لنفسها")
        current = self.repo.get(parent_id)
        if not current or current.status != "active":
            raise NotFoundError("المؤسسة الأعلى غير موجودة أو غير فعالة")
        visited: set[str] = set()
        while current:
            current_id = str(current.id)
            if current_id in visited:
                raise ConflictError("يوجد خلل دائري في الهيكل المؤسسي")
            visited.add(current_id)
            if org_id and current_id == org_id:
                raise ValidationError("لا يمكن إنشاء دورة في الهيكل المؤسسي")
            current = self.repo.get(current.parent_organization_id) if current.parent_organization_id else None

    def create_organization(self, name: str, code: str, address: str = "",
                            phone: str = "", email: str = "", logo_path: str = "",
                            org_type: str = "other", governorate: str = "",
                            parent_organization_id: str | None = None,
                            facility_level: str = "other", request: Any = None,
                            current_user: User | None = None) -> Organization:
        if self.db.query(Organization).filter(Organization.code == code).first():
            raise ConflictError(f"رمز المؤسسة {code} موجود مسبقاً")
        if current_user is not None and current_user.role != "admin":
            if not parent_organization_id:
                raise ForbiddenError("إنشاء مؤسسة جذرية يتطلب مدير النظام")
            require_organization_access(self.db, current_user, parent_organization_id)
        self._validate_parent(parent_organization_id)
        org = self.repo.create(
            name=name, code=code, address=address, phone=phone, email=email,
            logo_path=logo_path, org_type=org_type, governorate=governorate,
            parent_organization_id=parent_organization_id,
            facility_level=facility_level,
        )
        log_audit(user_id=str(current_user.id) if current_user else "system",
                  action_type="org_created", request=request,
                  details=f"إنشاء مؤسسة: {org.name} ({org.code})", db=self.db)
        return org

    def get_organization(self, org_id: str, current_user: User | None = None) -> Organization:
        org = self.repo.get(org_id)
        if not org:
            raise NotFoundError("المؤسسة غير موجودة")
        if current_user is not None:
            require_organization_access(self.db, current_user, org_id, active_only=False)
        return org

    def update_organization(self, org_id: str, name: str | None = None,
                            code: str | None = None, address: str | None = None,
                            phone: str | None = None, email: str | None = None,
                            org_type: str | None = None, governorate: str | None = None,
                            parent_organization_id: str | None = None,
                            facility_level: str | None = None, status: str | None = None,
                            logo_path: str | None = None,
                            responsible_user_id: str | None = None,
                            administrative_order_number: str | None = None,
                            administrative_order_date: Any = None,
                            administrative_issuing_authority: str | None = None,
                            administrative_effective_date: Any = None,
                            administrative_notes: str | None = None,
                            request: Any = None, current_user: User | None = None) -> Organization:
        org = self.repo.get(org_id)
        if not org:
            raise NotFoundError("المؤسسة غير موجودة")
        if current_user is not None:
            require_organization_access(self.db, current_user, org_id, active_only=False)
        updates: dict[str, Any] = {}
        changes: dict[str, dict[str, str]] = {}
        if responsible_user_id is not None:
            new_responsible_id = responsible_user_id.strip() or None
            if new_responsible_id is not None:
                responsible = self.db.query(User).filter(
                    User.id == new_responsible_id, User.status == "active",
                    User.employment_status == "active", User.organization_id == org_id,
                ).first()
                if not responsible:
                    raise ValidationError("المسؤول المحدد يجب أن يكون موظفاً فعالاً تابعاً للمؤسسة نفسها")
            if org.responsible_user_id != new_responsible_id:
                if not (
                    administrative_order_number
                    and administrative_order_number.strip()
                    and administrative_order_date
                    and administrative_issuing_authority
                    and administrative_issuing_authority.strip()
                ):
                    raise ValidationError("تغيير مسؤول المؤسسة يتطلب رقم الأمر الإداري وتاريخه والجهة المصدرة")
                old_responsible = self.db.get(User, org.responsible_user_id) if org.responsible_user_id else None
                changes["responsible_user_id"] = {
                    "old": org.responsible_user_id or "",
                    "old_name": old_responsible.full_name if old_responsible else "",
                    "new": new_responsible_id or "",
                    "new_name": responsible.full_name if new_responsible_id else "",
                    "administrative_order": {
                        "number": administrative_order_number.strip(),
                        "date": administrative_order_date.isoformat(),
                        "issuing_authority": administrative_issuing_authority.strip(),
                        "effective_date": administrative_effective_date.isoformat() if administrative_effective_date else "",
                        "notes": (administrative_notes or "").strip(),
                    },
                }
            updates["responsible_user_id"] = new_responsible_id
        for key, value in (("name", name), ("address", address), ("phone", phone),
                           ("email", email), ("org_type", org_type),
                           ("governorate", governorate), ("facility_level", facility_level),
                           ("logo_path", logo_path)):
            if value is not None:
                updates[key] = value
        if code is not None:
            other = self.db.query(Organization).filter(
                Organization.code == code, Organization.id != org_id
            ).first()
            if other:
                raise ConflictError(f"رمز المؤسسة {code} موجود مسبقاً")
            updates["code"] = code
        if parent_organization_id is not None:
            if current_user is not None and current_user.role != "admin":
                require_organization_access(self.db, current_user, parent_organization_id)
            self._validate_parent(parent_organization_id, org_id)
            updates["parent_organization_id"] = parent_organization_id
        if status is not None:
            if status == "inactive":
                descendants = organization_descendants(self.db, org_id) - {str(org_id)}
                active_descendant = self.db.query(Organization.id).filter(
                    Organization.id.in_(descendants),
                    Organization.status == "active",
                ).first() if descendants else None
                if active_descendant:
                    raise ConflictError("لا يمكن تعطيل مؤسسة لها مؤسسات تابعة نشطة؛ عطّلها أو انقلها أولاً")
            updates["status"] = status
        if updates:
            for field, value in updates.items():
                setattr(org, field, value)
            self.db.flush()
        log_audit(user_id=str(current_user.id) if current_user else "system",
                  action_type="org_updated", request=request,
                  details=(
                      f"تحديث مؤسسة: {org.name}; "
                      f"changes={json.dumps(changes, ensure_ascii=False, sort_keys=True)}"
                  ),
                  changes_json=json.dumps(changes, ensure_ascii=False, sort_keys=True),
                  db=self.db)
        self.db.refresh(org)
        return org

    def delete_organization(self, org_id: str, request: Any = None,
                            current_user: User | None = None) -> None:
        self.update_organization(org_id, status="inactive",
                                 request=request, current_user=current_user)
