from __future__ import annotations

from datetime import date

from sqlalchemy import CheckConstraint, Date, DDL, ForeignKey, String, Text, Uuid, event
from sqlalchemy.orm import Mapped, mapped_column

from app.db.session import Base
from app.models.common import TimestampMixin, UUIDMixin


class AdministrativeOrderDocument(UUIDMixin, TimestampMixin, Base):
    """Immutable private archive record for a scanned administrative order."""

    __tablename__ = "administrative_order_documents"
    __table_args__ = (
        CheckConstraint(
            "(target_type = 'employee' AND employee_id IS NOT NULL AND organization_id IS NULL) "
            "OR (target_type = 'organization' AND organization_id IS NOT NULL AND employee_id IS NULL)",
            name="ck_admin_order_target_exclusive",
        ),
    )

    target_type: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    employee_id: Mapped[str | None] = mapped_column(
        Uuid(as_uuid=False), ForeignKey("users.id", ondelete="RESTRICT"), nullable=True, index=True
    )
    organization_id: Mapped[str | None] = mapped_column(
        Uuid(as_uuid=False), ForeignKey("organizations.id", ondelete="RESTRICT"), nullable=True, index=True
    )
    order_number: Mapped[str] = mapped_column(String(120), nullable=False)
    order_date: Mapped[date] = mapped_column(Date, nullable=False)
    issuing_authority: Mapped[str] = mapped_column(String(180), nullable=False)
    effective_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    notes: Mapped[str] = mapped_column(Text, nullable=False, default="")
    original_name: Mapped[str] = mapped_column(String(255), nullable=False)
    storage_name: Mapped[str] = mapped_column(String(80), nullable=False, unique=True)
    content_type: Mapped[str] = mapped_column(String(40), nullable=False)
    sha256_hash: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    size_bytes: Mapped[int] = mapped_column(nullable=False)
    path: Mapped[str] = mapped_column(String(500), nullable=False)
    uploaded_by_user_id: Mapped[str] = mapped_column(
        Uuid(as_uuid=False), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True
    )

# SQLite's create_all-based test/development schema receives the same
# append-only protection as the production Alembic migration.
event.listen(
    AdministrativeOrderDocument.__table__,
    "after_create",
    DDL(
        "CREATE TRIGGER trg_admin_order_archive_no_replace "
        "BEFORE INSERT ON administrative_order_documents "
        "WHEN EXISTS (SELECT 1 FROM administrative_order_documents "
        "WHERE id = NEW.id OR storage_name = NEW.storage_name) "
        "BEGIN SELECT RAISE(ABORT, 'administrative order archive is append-only'); END"
    ).execute_if(dialect="sqlite"),
)
event.listen(
    AdministrativeOrderDocument.__table__,
    "after_create",
    DDL(
        "CREATE TRIGGER trg_admin_order_archive_no_update "
        "BEFORE UPDATE ON administrative_order_documents "
        "BEGIN SELECT RAISE(ABORT, 'administrative order archive is append-only'); END"
    ).execute_if(dialect="sqlite"),
)
event.listen(
    AdministrativeOrderDocument.__table__,
    "after_create",
    DDL(
        "CREATE TRIGGER trg_admin_order_archive_no_delete "
        "BEFORE DELETE ON administrative_order_documents "
        "BEGIN SELECT RAISE(ABORT, 'administrative order archive is append-only'); END"
    ).execute_if(dialect="sqlite"),
)
