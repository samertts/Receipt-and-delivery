"""User service — user CRUD and mandatory org assignment for BLS field accounts."""

from __future__ import annotations

import json
from typing import Any

from sqlalchemy.orm import Session

from app.core.audit import log_audit
from app.core.exceptions import ConflictError, ForbiddenError, NotFoundError, ValidationError
from app.core.security import validate_password_strength
from app.models.organization import Organization
from app.models.user import User
from app.repositories import UserRepository
from app.services.security import hash_password
from app.services.organization_access import organization_scope, require_organization_access


class UserService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = UserRepository(db)

    def list_users(
        self, page: int = 1, limit: int = 20, role: str = "", status: str = "",
        search: str = "", current_user: User | None = None,
    ) -> tuple[list[User], int]:
        query = self.db.query(User)
        if role:
            query = query.filter(User.role == role)
        if status:
            query = query.filter(User.status == status)
        if search.strip():
            term = search.strip()
            query = query.filter(
                User.username.ilike(f"%{term}%")
                | User.full_name.ilike(f"%{term}%")
            )
        if current_user is not None and current_user.role != "admin":
            allowed = organization_scope(self.db, current_user)
            if allowed is not None:
                query = query.filter(User.organization_id.in_(allowed))
        total = query.count()
        rows = (
            query.order_by(User.created_at.desc())
            .offset((page - 1) * limit)
            .limit(limit)
            .all()
        )
        return rows, total

    def _validate_org(self, organization_id: str | None, role: str) -> None:
        # Legacy accounts may remain unassigned, but BLS-Track fails closed
        # for every non-admin user until an organization is assigned.
        if organization_id is None:
            return
        organization = self.db.query(Organization).filter(
            Organization.id == organization_id,
            Organization.status == "active",
        ).first()
        if not organization:
            raise NotFoundError("المؤسسة المحددة غير موجودة أو غير فعالة")

    def create_user(
        self,
        username: str,
        full_name: str,
        password: str,
        role: str = "user",
        organization_id: str | None = None,
        request: Any = None,
        current_user: User | None = None,
        employee_code: str = "",
        job_title: str = "",
        grade: str = "",
    ) -> User:
        existing = self.repo.find_by_username(username)
        if existing:
            raise ConflictError("اسم المستخدم موجود مسبقاً")
        if employee_code.strip() and self.db.query(User).filter(User.employee_code == employee_code.strip()).first():
            raise ConflictError("الرقم الوظيفي مسجل لموظف آخر")
        error = validate_password_strength(password)
        if error:
            raise ValidationError(error)
        if role != "admin" and organization_id is None:
            raise ValidationError("يجب ربط حساب الموظف بمؤسسة قبل إنشاء الحساب")
        if current_user is not None and current_user.role == "admin" and role != "admin":
            raise ForbiddenError(
                "لا يجوز لمسؤول النظام إنشاء حسابات تشغيلية أو اختيار كلمات مرورها؛ "
                "يجب أن ينشئها مشرف المؤسسة ضمن نطاقه"
            )
        if current_user is not None and current_user.role == "supervisor":
            if role not in {"user", "auditor"}:
                raise ForbiddenError("يمكن للمشرف إنشاء حساب موظف أو مدقق ضمن نطاق مؤسسته فقط")
            require_organization_access(
                self.db, current_user, organization_id, active_only=True
            )
        self._validate_org(organization_id, role)
        user = self.repo.create(
            username=username,
            full_name=full_name,
            password_hash=hash_password(password),
            role=role,
            organization_id=organization_id,
            employee_code=employee_code.strip(),
            job_title=job_title.strip(),
            grade=grade.strip(),
            must_change_password=True,
        )
        log_audit(
            user_id=str(current_user.id) if current_user else "system",
            action_type="user_created",
            request=request,
            details=f"إنشاء مستخدم: {user.username} ({user.role})",
            db=self.db,
        )
        return user

    def get_user(self, user_id: str, current_user: User | None = None) -> User:
        user = self.repo.get(user_id)
        if not user:
            raise NotFoundError("المستخدم غير موجود")
        if current_user is not None and current_user.role != "admin":
            if not user.organization_id:
                raise NotFoundError("المستخدم غير موجود")
            require_organization_access(
                self.db, current_user, user.organization_id, active_only=False
            )
        return user

    def update_user(
        self,
        user_id: str,
        full_name: str | None = None,
        role: str | None = None,
        status: str | None = None,
        password: str | None = None,
        organization_id: str | None = None,
        request: Any = None,
        current_user: User | None = None,
        employee_code: str | None = None,
        job_title: str | None = None,
        grade: str | None = None,
        employment_status: str | None = None,
        administrative_order_number: str | None = None,
        administrative_order_date: Any = None,
        administrative_issuing_authority: str | None = None,
        administrative_effective_date: Any = None,
        administrative_notes: str | None = None,
    ) -> User:
        user = self.repo.get(user_id)
        if not user:
            raise NotFoundError("المستخدم غير موجود")
        if current_user is not None and current_user.role == "admin":
            requested_role = role or user.role
            if user.role != "admin" and any(
                value is not None for value in (role, status, password, organization_id)
            ):
                raise ForbiddenError(
                    "لا يجوز لمسؤول النظام ترقية حساب تشغيلي أو تعطيله أو تغيير مؤسسته "
                    "أو كلمة مروره؛ تُدار هذه العمليات من خلال مشرف المؤسسة"
                )
            if user.role == "admin" and (
                requested_role != "admin" or organization_id is not None
            ):
                raise ForbiddenError(
                    "لا يجوز تحويل حساب مسؤول النظام إلى حساب تشغيلي أو ربطه بمؤسسة"
                )
        if current_user is not None and current_user.role == "supervisor":
            if user.role not in {"user", "auditor"} or not user.organization_id:
                raise ForbiddenError("لا يملك المشرف إدارة حسابات مديري النظام أو المشرفين")
            require_organization_access(
                self.db, current_user, user.organization_id, active_only=False
            )
            if role is not None and role not in {"user", "auditor"}:
                raise ForbiddenError("لا يمكن للمشرف رفع حساب إلى صلاحية إدارية أعلى")
            if organization_id is not None:
                require_organization_access(
                    self.db, current_user, organization_id, active_only=True
                )
            if password is not None:
                raise ForbiddenError("إعادة تعيين كلمات المرور تتطلب مسار تحقق معتمداً")
        is_self = current_user is not None and str(user.id) == str(current_user.id)
        if is_self and role is not None and role != current_user.role:
            raise ValidationError("لا يمكن تغيير صلاحية المستخدم الحالي")
        if is_self and status == "inactive":
            raise ValidationError("لا يمكن تعطيل المستخدم الحالي")

        target_role = role or user.role
        clear_organization = organization_id == ""
        if clear_organization:
            if target_role != "admin":
                raise ValidationError("لا يمكن فك ارتباط حساب موظف عن مؤسسته؛ انقله إلى مؤسسة أخرى أولاً")
            organization_id = None
        leaving_responsibility = (
            clear_organization
            or (organization_id is not None and organization_id != user.organization_id)
            or status == "inactive"
            or (employment_status is not None and employment_status != "active")
        )
        if leaving_responsibility:
            assigned_org = self.db.query(Organization.id).filter(
                Organization.responsible_user_id == user.id
            ).first()
            if assigned_org:
                raise ValidationError("عيّن مسؤولاً بديلاً للمؤسسة أولاً قبل نقل الموظف أو تعطيله أو تغيير حالته الوظيفية")
        if organization_id is not None:
            self._validate_org(organization_id, target_role)
        elif target_role != "admin" and not user.organization_id:
            raise ValidationError("يجب ربط حساب الموظف بمؤسسة")
        active_admins = self.db.query(User).filter(
            User.role == "admin", User.status == "active"
        ).count()
        if user.role == "admin" and user.status == "active" and (
            target_role != "admin" or status == "inactive"
        ) and active_admins <= 1:
            raise ValidationError("لا يمكن إزالة أو تعطيل آخر مدير نظام")

        update_kwargs: dict[str, Any] = {}
        changes: dict[str, dict[str, str]] = {}
        if full_name is not None:
            update_kwargs["full_name"] = full_name
            if full_name != user.full_name:
                changes["full_name"] = {"old": user.full_name, "new": full_name}
        if role is not None:
            update_kwargs["role"] = role
            if role != user.role:
                changes["role"] = {"old": user.role, "new": role}
        if status is not None:
            update_kwargs["status"] = status
            if status != user.status:
                changes["status"] = {"old": user.status, "new": status}
        if organization_id is not None or clear_organization:
            update_kwargs["organization_id"] = organization_id
            if organization_id != user.organization_id:
                old_org = self.db.get(Organization, user.organization_id) if user.organization_id else None
                new_org = self.db.get(Organization, organization_id) if organization_id else None
                changes["organization_id"] = {
                    "old": user.organization_id or "",
                    "old_name": old_org.name if old_org else "",
                    "new": organization_id or "",
                    "new_name": new_org.name if new_org else "",
                }
        if employee_code is not None:
            normalized_code = employee_code.strip()
            duplicate = self.db.query(User).filter(User.employee_code == normalized_code, User.id != user.id).first() if normalized_code else None
            if duplicate:
                raise ConflictError("الرقم الوظيفي مسجل لموظف آخر")
            update_kwargs["employee_code"] = normalized_code
            if normalized_code != user.employee_code:
                changes["employee_code"] = {"old": user.employee_code, "new": normalized_code}
        if job_title is not None:
            update_kwargs["job_title"] = job_title.strip()
            if job_title.strip() != user.job_title:
                changes["job_title"] = {"old": user.job_title, "new": job_title.strip()}
        if grade is not None:
            update_kwargs["grade"] = grade.strip()
            if grade.strip() != user.grade:
                changes["grade"] = {"old": user.grade, "new": grade.strip()}
        if employment_status is not None:
            update_kwargs["employment_status"] = employment_status
            if employment_status != user.employment_status:
                changes["employment_status"] = {"old": user.employment_status, "new": employment_status}
            if employment_status in {"retired", "terminated"} and user.status == "active" and status is None:
                update_kwargs["status"] = "inactive"
                changes["status"] = {"old": user.status, "new": "inactive"}
        formal_change_keys = {"organization_id", "job_title", "grade", "employment_status"}
        if formal_change_keys.intersection(changes):
            if not (
                administrative_order_number
                and administrative_order_number.strip()
                and administrative_order_date
                and administrative_issuing_authority
                and administrative_issuing_authority.strip()
            ):
                raise ValidationError("تغيير العنوان أو الدرجة أو المؤسسة أو الحالة الوظيفية يتطلب رقم الأمر الإداري وتاريخه والجهة المصدرة")
            changes["administrative_order"] = {
                "number": administrative_order_number.strip(),
                "date": administrative_order_date.isoformat(),
                "issuing_authority": administrative_issuing_authority.strip(),
                "effective_date": administrative_effective_date.isoformat() if administrative_effective_date else "",
                "notes": (administrative_notes or "").strip(),
            }
        if password:
            error = validate_password_strength(password)
            if error:
                raise ValidationError(error)
            update_kwargs["password_hash"] = hash_password(password)
            update_kwargs["must_change_password"] = True
        if update_kwargs:
            security_changed = any(
                key in update_kwargs
                for key in ("role", "status", "organization_id", "password_hash")
            )
            if security_changed:
                update_kwargs["token_version"] = user.token_version + 1
            for field, value in update_kwargs.items():
                setattr(user, field, value)
            self.db.flush()
        log_audit(
            user_id=str(current_user.id) if current_user else "system",
            action_type="user_updated",
            request=request,
            details=(
                f"تحديث ملف موظف/حساب: {user.username}; "
                f"changes={json.dumps(changes, ensure_ascii=False, sort_keys=True)}"
            ),
            changes_json=json.dumps(changes, ensure_ascii=False, sort_keys=True),
            db=self.db,
        )
        return user

    def delete_user(
        self, user_id: str, request: Any = None, current_user: User | None = None
    ) -> None:
        user = self.repo.get(user_id)
        if not user:
            raise NotFoundError("المستخدم غير موجود")
        if current_user is not None and current_user.role == "admin" and user.role != "admin":
            raise ForbiddenError(
                "لا يجوز لمسؤول النظام تعطيل حساب تشغيلي؛ يتولى مشرف المؤسسة ذلك ضمن نطاقه"
            )
        if current_user is not None and current_user.role == "supervisor":
            if user.role not in {"user", "auditor"} or not user.organization_id:
                raise ForbiddenError("لا يملك المشرف تعطيل حسابات مديري النظام أو المشرفين")
            require_organization_access(
                self.db, current_user, user.organization_id, active_only=False
            )
        if current_user and str(user.id) == str(current_user.id):
            raise ValidationError("لا يمكن حذف المستخدم الحالي")
        assigned_org = self.db.query(Organization.id).filter(
            Organization.responsible_user_id == user.id
        ).first()
        if assigned_org:
            raise ValidationError("عيّن مسؤولاً بديلاً للمؤسسة أولاً قبل تعطيل هذا الحساب")
        if user.role == "admin":
            admin_count = self.db.query(User).filter(
                User.role == "admin", User.status == "active"
            ).count()
            if admin_count <= 1:
                raise ValidationError("لا يمكن حذف آخر مدير نظام")
        # Preserve user references in audit/custody records: disable instead of delete.
        user.status = "inactive"
        user.token_version += 1
        log_audit(
            user_id=str(current_user.id) if current_user else "system",
            action_type="user_deactivated",
            request=request,
            details=f"تعطيل مستخدم: {user.username}",
            db=self.db,
        )
