from __future__ import annotations

from datetime import datetime

from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.session import Base
from app.models.common import TimestampMixin, UUIDMixin


class SpecimenType(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "specimen_types"

    code: Mapped[str] = mapped_column(String(40), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(180), index=True)
    category: Mapped[str] = mapped_column(String(80), index=True, default="general")
    matrix: Mapped[str] = mapped_column(String(80), default="")
    container_type: Mapped[str] = mapped_column(String(120), default="")
    transport_temp_min_c: Mapped[float | None] = mapped_column(Float, nullable=True)
    transport_temp_max_c: Mapped[float | None] = mapped_column(Float, nullable=True)
    max_transport_minutes: Mapped[int | None] = mapped_column(Integer, nullable=True)
    requires_temperature_record: Mapped[bool] = mapped_column(Boolean, default=False)
    handling_instructions: Mapped[str] = mapped_column(Text, default="")
    acceptance_rules_json: Mapped[str] = mapped_column(Text, default="{}")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, index=True)
    created_by: Mapped[str] = mapped_column(String(36), default="")


class Specimen(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "specimens"
    __table_args__ = (
        Index("ix_specimens_origin_status", "origin_organization_id", "status"),
        Index("ix_specimens_current_status", "current_organization_id", "status"),
        Index("ix_specimens_collected_at", "collected_at"),
        Index("ix_specimens_origin_collected", "origin_organization_id", "collected_at"),
        Index("ix_specimens_current_collected", "current_organization_id", "collected_at"),
    )

    specimen_no: Mapped[str] = mapped_column(String(40), unique=True, index=True)
    barcode_token: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    registration_idempotency_key: Mapped[str] = mapped_column(String(160), unique=True, index=True)
    specimen_type_id: Mapped[str] = mapped_column(
        ForeignKey("specimen_types.id", ondelete="RESTRICT"), index=True
    )
    origin_organization_id: Mapped[str] = mapped_column(
        ForeignKey("organizations.id", ondelete="RESTRICT"), index=True
    )
    current_organization_id: Mapped[str] = mapped_column(
        ForeignKey("organizations.id", ondelete="RESTRICT"), index=True
    )
    patient_ref: Mapped[str] = mapped_column(String(120), default="", index=True)
    order_ref: Mapped[str] = mapped_column(String(120), default="", index=True)
    program_code: Mapped[str] = mapped_column(String(40), default="", index=True)
    collected_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    collected_by: Mapped[str] = mapped_column(String(120), default="")
    status: Mapped[str] = mapped_column(String(40), default="collected", index=True)
    priority: Mapped[str] = mapped_column(String(20), default="routine", index=True)
    metadata_json: Mapped[str] = mapped_column(Text, default="{}")
    created_by: Mapped[str] = mapped_column(String(36), default="")
    origin_device_id: Mapped[str] = mapped_column(String(100), default="")


class SpecimenRoute(UUIDMixin, TimestampMixin, Base):
    """Explicit allow-list for specimen movement between two organizations."""

    __tablename__ = "specimen_routes"
    __table_args__ = (
        Index(
            "ix_specimen_routes_lookup",
            "sender_organization_id",
            "receiver_organization_id",
            "is_active",
        ),
    )

    sender_organization_id: Mapped[str] = mapped_column(
        ForeignKey("organizations.id", ondelete="RESTRICT"), index=True
    )
    receiver_organization_id: Mapped[str] = mapped_column(
        ForeignKey("organizations.id", ondelete="RESTRICT"), index=True
    )
    specimen_type_id: Mapped[str | None] = mapped_column(
        ForeignKey("specimen_types.id", ondelete="RESTRICT"), nullable=True, index=True
    )
    program_code: Mapped[str] = mapped_column(String(40), default="")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, index=True)
    created_by: Mapped[str] = mapped_column(String(36), default="")


class SpecimenShipment(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "specimen_shipments"
    __table_args__ = (
        Index("ix_specimen_shipments_dispatched_at", "dispatched_at"),
        Index("ix_specimen_shipments_sender_dispatched", "sender_organization_id", "dispatched_at"),
        Index("ix_specimen_shipments_receiver_dispatched", "receiver_organization_id", "dispatched_at"),
    )

    shipment_no: Mapped[str] = mapped_column(String(40), unique=True, index=True)
    sender_organization_id: Mapped[str] = mapped_column(
        ForeignKey("organizations.id", ondelete="RESTRICT"), index=True
    )
    receiver_organization_id: Mapped[str] = mapped_column(
        ForeignKey("organizations.id", ondelete="RESTRICT"), index=True
    )
    status: Mapped[str] = mapped_column(String(30), default="dispatched", index=True)
    transport_mode: Mapped[str] = mapped_column(String(80), default="")
    courier_name: Mapped[str] = mapped_column(String(160), default="")
    seal_code: Mapped[str] = mapped_column(String(80), default="")
    temperature_at_dispatch_c: Mapped[float | None] = mapped_column(Float, nullable=True)
    temperature_at_receipt_c: Mapped[float | None] = mapped_column(Float, nullable=True)
    dispatched_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    received_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    dispatched_by: Mapped[str] = mapped_column(String(36), default="")
    received_by: Mapped[str] = mapped_column(String(36), default="")
    idempotency_key: Mapped[str] = mapped_column(String(160), unique=True, index=True)
    notes: Mapped[str] = mapped_column(Text, default="")


class ShipmentItem(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "specimen_shipment_items"
    __table_args__ = (
        UniqueConstraint("shipment_id", "specimen_id", name="uq_shipment_specimen"),
        Index("ix_shipment_items_status", "shipment_id", "receipt_status"),
    )

    shipment_id: Mapped[str] = mapped_column(
        ForeignKey("specimen_shipments.id", ondelete="RESTRICT"), index=True
    )
    specimen_id: Mapped[str] = mapped_column(
        ForeignKey("specimens.id", ondelete="RESTRICT"), index=True
    )
    receipt_status: Mapped[str] = mapped_column(String(30), default="pending")
    receipt_temperature_c: Mapped[float | None] = mapped_column(Float, nullable=True)
    condition_note: Mapped[str] = mapped_column(Text, default="")
    exception_reason: Mapped[str] = mapped_column(Text, default="")
    received_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    received_by: Mapped[str] = mapped_column(String(36), default="")


class FormTemplate(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "specimen_form_templates"
    __table_args__ = (
        UniqueConstraint("code", "version", name="uq_specimen_form_code_version"),
        Index("ix_specimen_form_status", "status", "category"),
    )

    code: Mapped[str] = mapped_column(String(50), index=True)
    title: Mapped[str] = mapped_column(String(180))
    category: Mapped[str] = mapped_column(String(80), index=True, default="general")
    version: Mapped[int] = mapped_column(Integer, default=1)
    schema_json: Mapped[str] = mapped_column(Text, default='{"fields":[]}')
    status: Mapped[str] = mapped_column(String(20), default="draft", index=True)
    organization_scope_id: Mapped[str | None] = mapped_column(
        ForeignKey("organizations.id", ondelete="RESTRICT"), nullable=True, index=True
    )
    created_by: Mapped[str] = mapped_column(String(36), default="")
    approved_by: Mapped[str] = mapped_column(String(36), default="")
    approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class FormSubmission(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "specimen_form_submissions"

    template_id: Mapped[str] = mapped_column(
        ForeignKey("specimen_form_templates.id", ondelete="RESTRICT"), index=True
    )
    specimen_id: Mapped[str | None] = mapped_column(
        ForeignKey("specimens.id", ondelete="RESTRICT"), nullable=True, index=True
    )
    organization_id: Mapped[str] = mapped_column(
        ForeignKey("organizations.id", ondelete="RESTRICT"), index=True
    )
    template_version: Mapped[int] = mapped_column(Integer)
    payload_json: Mapped[str] = mapped_column(Text, default="{}")
    idempotency_key: Mapped[str] = mapped_column(String(160), unique=True, index=True)
    status: Mapped[str] = mapped_column(String(20), default="submitted", index=True)
    submitted_by: Mapped[str] = mapped_column(String(36), default="")
    validated_by: Mapped[str] = mapped_column(String(36), default="")
    submitted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
