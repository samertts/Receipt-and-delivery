from __future__ import annotations

from sqlalchemy.orm import Session

from app.core.exceptions import ForbiddenError, NotFoundError
from app.models.organization import Organization
from app.models.user import User


def organization_scope(db: Session, user: User) -> set[str] | None:
    if user.role == "admin":
        return None
    if not user.organization_id:
        raise ForbiddenError("الحساب غير مرتبط بمؤسسة. اطلب من مدير النظام تعيين المؤسسة.")
    rows = db.query(Organization.id, Organization.parent_organization_id).all()
    children: dict[str, list[str]] = {}
    for org_id, parent_id in rows:
        if parent_id:
            children.setdefault(str(parent_id), []).append(str(org_id))
    allowed = {str(user.organization_id)}
    pending = [str(user.organization_id)]
    while pending:
        parent_id = pending.pop()
        for child_id in children.get(parent_id, []):
            if child_id not in allowed:
                allowed.add(child_id)
                pending.append(child_id)
    return allowed


def require_organization_access(
    db: Session, user: User, organization_id: str, *, active_only: bool = True
) -> Organization:
    org = db.query(Organization).filter(Organization.id == organization_id).first()
    if not org or (active_only and org.status != "active"):
        raise NotFoundError("المؤسسة غير موجودة أو غير فعالة")
    allowed = organization_scope(db, user)
    if allowed is not None and str(org.id) not in allowed:
        raise ForbiddenError("لا تملك صلاحية العمل ضمن هذه المؤسسة")
    return org
