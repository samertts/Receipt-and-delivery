from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import ForbiddenError, NotFoundError
from app.models.organization import Organization
from app.models.user import User


def organization_scope(db: Session, user: User) -> set[str] | None:
    if user.role == "admin":
        return None
    if not user.organization_id:
        raise ForbiddenError("الحساب غير مرتبط بمؤسسة. اطلب من مدير النظام تعيين المؤسسة.")

    # An active account is not sufficient when its assigned organization has
    # been deactivated. Fail closed before granting any data scope.
    active_root = db.query(Organization.id).filter(
        Organization.id == user.organization_id,
        Organization.status == "active",
    ).first()
    if active_root is None:
        raise ForbiddenError("المؤسسة المرتبط بها الحساب غير فعالة؛ تم إيقاف الوصول التشغيلي.")

    # Ordinary users are restricted to their assigned facility. Supervisors
    # and auditors receive the active assigned organization plus active descendants.
    if user.role not in {"supervisor", "auditor"}:
        return {str(user.organization_id)}

    # A recursive CTE follows the indexed parent key instead of loading the
    # entire organization table on every request. UNION (not UNION ALL) also
    # prevents an accidental legacy cycle from recursing forever.
    scope_tree = (
        select(Organization.id.label("id"))
        .where(
            Organization.id == user.organization_id,
            Organization.status == "active",
        )
        .cte(name="organization_scope", recursive=True)
    )
    scope_tree = scope_tree.union(
        select(Organization.id.label("id")).join(
            scope_tree,
            Organization.parent_organization_id == scope_tree.c.id,
        ).where(Organization.status == "active")
    )
    rows = db.execute(select(scope_tree.c.id)).scalars().all()
    return {str(organization_id) for organization_id in rows}


def data_access_scope(db: Session, user: User) -> set[str]:
    """Return an operational data scope; infrastructure admins have no data scope.

    System administrators manage platform configuration, not transaction or
    patient-level records. No break-glass grant is implemented, so access is
    denied by default for this role.
    """
    if user.role == "admin":
        return set()
    return organization_scope(db, user) or set()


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


def organization_descendants(db: Session, root_organization_id: str) -> set[str]:
    """Return one organization and all descendants using an indexed recursive CTE."""
    scope_tree = (
        select(Organization.id.label("id"))
        .where(Organization.id == root_organization_id)
        .cte(name="organization_descendants", recursive=True)
    )
    scope_tree = scope_tree.union(
        select(Organization.id.label("id")).join(
            scope_tree,
            Organization.parent_organization_id == scope_tree.c.id,
        )
    )
    rows = db.execute(select(scope_tree.c.id)).scalars().all()
    return {str(organization_id) for organization_id in rows}


def organization_ancestors(db: Session, organization_id: str) -> set[str]:
    """Return the organization and its ancestors using a recursive CTE."""
    ancestor_tree = (
        select(Organization.id.label("id"), Organization.parent_organization_id.label("parent_id"))
        .where(Organization.id == organization_id)
        .cte(name="organization_ancestors", recursive=True)
    )
    ancestor_tree = ancestor_tree.union(
        select(Organization.id.label("id"), Organization.parent_organization_id.label("parent_id")).join(
            ancestor_tree,
            Organization.id == ancestor_tree.c.parent_id,
        )
    )
    rows = db.execute(select(ancestor_tree.c.id)).scalars().all()
    return {str(organization_id) for organization_id in rows}
