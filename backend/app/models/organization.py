from __future__ import annotations

from sqlalchemy import ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base
from app.models.common import TimestampMixin, UUIDMixin


class Organization(UUIDMixin, TimestampMixin, Base):
    """Hierarchical health organization; historical records retain the org ID."""

    __tablename__ = "organizations"

    name: Mapped[str] = mapped_column(String(255), index=True)
    code: Mapped[str] = mapped_column(String(50), unique=True, index=True)
    org_type: Mapped[str] = mapped_column(String(80), default="other")
    governorate: Mapped[str] = mapped_column(String(80), default="")
    address: Mapped[str] = mapped_column(String(255), default="")
    phone: Mapped[str] = mapped_column(String(50), default="")
    email: Mapped[str] = mapped_column(String(150), default="")
    logo_path: Mapped[str] = mapped_column(String(255), default="")
    notes: Mapped[str] = mapped_column(Text, default="")
    status: Mapped[str] = mapped_column(String(20), default="active", index=True)

    parent_organization_id: Mapped[str | None] = mapped_column(
        ForeignKey("organizations.id", ondelete="RESTRICT"),
        nullable=True,
        index=True,
    )
    facility_level: Mapped[str] = mapped_column(String(40), default="other")
    # Application-validated reference avoids a cyclic users/organizations FK.
    # User records are deactivated, never physically deleted, by the service.
    responsible_user_id: Mapped[str | None] = mapped_column(
        String(36), nullable=True, index=True
    )

    parent: Mapped["Organization | None"] = relationship(
        "Organization",
        remote_side="Organization.id",
        back_populates="children",
    )
    children: Mapped[list["Organization"]] = relationship(
        "Organization",
        back_populates="parent",
        cascade="save-update, merge",
    )
