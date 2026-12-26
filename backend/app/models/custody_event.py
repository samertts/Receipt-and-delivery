from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.db.session import Base
from app.models.common import TimestampMixin, UUIDMixin


class CustodyEvent(UUIDMixin, TimestampMixin, Base):
    """Append-only evidence of every specimen custody transition."""

    __tablename__ = "sample_custody_events"
    __table_args__ = (
        UniqueConstraint("idempotency_key", name="uq_sample_custody_idempotency_key"),
    )

    # sample_id remains a string for backward compatibility with historical rows.
    sample_id: Mapped[str] = mapped_column(String(120), index=True, nullable=False)
    transaction_id: Mapped[str | None] = mapped_column(
        ForeignKey("transactions.id"), index=True, nullable=True
    )
    shipment_id: Mapped[str | None] = mapped_column(
        ForeignKey("specimen_shipments.id", ondelete="RESTRICT"),
        index=True,
        nullable=True,
    )
    from_organization_id: Mapped[str | None] = mapped_column(
        ForeignKey("organizations.id", ondelete="RESTRICT"), nullable=True, index=True
    )
    to_organization_id: Mapped[str | None] = mapped_column(
        ForeignKey("organizations.id", ondelete="RESTRICT"), nullable=True, index=True
    )
    actor_id: Mapped[str] = mapped_column(String(120), index=True, nullable=False)
    event_type: Mapped[str] = mapped_column(String(40), default="transition", nullable=False)
    from_state: Mapped[str] = mapped_column(String(40), nullable=False)
    to_state: Mapped[str] = mapped_column(String(40), nullable=False)
    # Naive values in this legacy table are UTC; new API inputs are normalized to UTC.
    occurred_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    idempotency_key: Mapped[str] = mapped_column(String(160), nullable=False)
    reason: Mapped[str] = mapped_column(Text, default="", nullable=False)
    previous_event_hash: Mapped[str] = mapped_column(String(64), default="", nullable=False)
    event_hash: Mapped[str] = mapped_column(String(64), default="", nullable=False)
    metadata_json: Mapped[str] = mapped_column(Text, default="{}", nullable=False)
