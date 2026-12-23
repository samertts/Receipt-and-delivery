"""BLS-Track specimen registry, shipments, forms and organization scope.

Revision ID: a31f9c7d42e1
Revises: 8c2d4e5f6a02
"""

from alembic import op
import sqlalchemy as sa

revision = "a31f9c7d42e1"
down_revision = "8c2d4e5f6a02"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "organizations",
        sa.Column("parent_organization_id", sa.Uuid(as_uuid=False), nullable=True),
    )
    op.add_column(
        "organizations",
        sa.Column("facility_level", sa.String(length=40), nullable=False, server_default="other"),
    )
    with op.batch_alter_table("organizations") as batch_op:
        batch_op.create_foreign_key(
            "fk_organizations_parent_organization",
            "organizations",
            ["parent_organization_id"],
            ["id"],
            ondelete="RESTRICT",
        )
    op.create_index(
        "ix_organizations_parent_organization_id",
        "organizations",
        ["parent_organization_id"],
    )

    op.add_column(
        "users",
        sa.Column("organization_id", sa.Uuid(as_uuid=False), nullable=True),
    )
    with op.batch_alter_table("users") as batch_op:
        batch_op.create_foreign_key(
            "fk_users_organization",
            "organizations",
            ["organization_id"],
            ["id"],
            ondelete="RESTRICT",
        )
    op.create_index("ix_users_organization_id", "users", ["organization_id"])

    op.create_table(
        "specimen_types",
        sa.Column("code", sa.String(40), nullable=False),
        sa.Column("name", sa.String(180), nullable=False),
        sa.Column("category", sa.String(80), nullable=False, server_default="general"),
        sa.Column("matrix", sa.String(80), nullable=False, server_default=""),
        sa.Column("container_type", sa.String(120), nullable=False, server_default=""),
        sa.Column("transport_temp_min_c", sa.Float(), nullable=True),
        sa.Column("transport_temp_max_c", sa.Float(), nullable=True),
        sa.Column("max_transport_minutes", sa.Integer(), nullable=True),
        sa.Column("requires_temperature_record", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("handling_instructions", sa.Text(), nullable=False, server_default=""),
        sa.Column("acceptance_rules_json", sa.Text(), nullable=False, server_default="{}"),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created_by", sa.String(36), nullable=False, server_default=""),
        sa.Column("id", sa.Uuid(as_uuid=False), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_specimen_types_code", "specimen_types", ["code"], unique=True)
    op.create_index("ix_specimen_types_name", "specimen_types", ["name"])
    op.create_index("ix_specimen_types_category", "specimen_types", ["category"])
    op.create_index("ix_specimen_types_is_active", "specimen_types", ["is_active"])

    op.create_table(
        "specimens",
        sa.Column("specimen_no", sa.String(40), nullable=False),
        sa.Column("barcode_token", sa.String(64), nullable=False),
        sa.Column("registration_idempotency_key", sa.String(160), nullable=False),
        sa.Column("specimen_type_id", sa.Uuid(as_uuid=False), nullable=False),
        sa.Column("origin_organization_id", sa.Uuid(as_uuid=False), nullable=False),
        sa.Column("current_organization_id", sa.Uuid(as_uuid=False), nullable=False),
        sa.Column("patient_ref", sa.String(120), nullable=False, server_default=""),
        sa.Column("order_ref", sa.String(120), nullable=False, server_default=""),
        sa.Column("program_code", sa.String(40), nullable=False, server_default=""),
        sa.Column("collected_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("collected_by", sa.String(120), nullable=False, server_default=""),
        sa.Column("status", sa.String(40), nullable=False, server_default="collected"),
        sa.Column("priority", sa.String(20), nullable=False, server_default="routine"),
        sa.Column("metadata_json", sa.Text(), nullable=False, server_default="{}"),
        sa.Column("created_by", sa.String(36), nullable=False, server_default=""),
        sa.Column("origin_device_id", sa.String(100), nullable=False, server_default=""),
        sa.Column("id", sa.Uuid(as_uuid=False), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["specimen_type_id"], ["specimen_types.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["origin_organization_id"], ["organizations.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["current_organization_id"], ["organizations.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_specimens_specimen_no", "specimens", ["specimen_no"], unique=True)
    op.create_index("ix_specimens_barcode_token", "specimens", ["barcode_token"], unique=True)
    op.create_index("ix_specimens_registration_idempotency_key", "specimens", ["registration_idempotency_key"], unique=True)
    op.create_index("ix_specimens_specimen_type_id", "specimens", ["specimen_type_id"])
    op.create_index("ix_specimens_origin_organization_id", "specimens", ["origin_organization_id"])
    op.create_index("ix_specimens_current_organization_id", "specimens", ["current_organization_id"])
    op.create_index("ix_specimens_patient_ref", "specimens", ["patient_ref"])
    op.create_index("ix_specimens_order_ref", "specimens", ["order_ref"])
    op.create_index("ix_specimens_program_code", "specimens", ["program_code"])
    op.create_index("ix_specimens_status", "specimens", ["status"])
    op.create_index("ix_specimens_priority", "specimens", ["priority"])
    op.create_index("ix_specimens_origin_status", "specimens", ["origin_organization_id", "status"])
    op.create_index("ix_specimens_current_status", "specimens", ["current_organization_id", "status"])

    op.create_table(
        "specimen_shipments",
        sa.Column("shipment_no", sa.String(40), nullable=False),
        sa.Column("sender_organization_id", sa.Uuid(as_uuid=False), nullable=False),
        sa.Column("receiver_organization_id", sa.Uuid(as_uuid=False), nullable=False),
        sa.Column("status", sa.String(30), nullable=False, server_default="dispatched"),
        sa.Column("transport_mode", sa.String(80), nullable=False, server_default=""),
        sa.Column("courier_name", sa.String(160), nullable=False, server_default=""),
        sa.Column("seal_code", sa.String(80), nullable=False, server_default=""),
        sa.Column("temperature_at_dispatch_c", sa.Float(), nullable=True),
        sa.Column("temperature_at_receipt_c", sa.Float(), nullable=True),
        sa.Column("dispatched_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("received_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("dispatched_by", sa.String(36), nullable=False, server_default=""),
        sa.Column("received_by", sa.String(36), nullable=False, server_default=""),
        sa.Column("idempotency_key", sa.String(160), nullable=False),
        sa.Column("notes", sa.Text(), nullable=False, server_default=""),
        sa.Column("id", sa.Uuid(as_uuid=False), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["sender_organization_id"], ["organizations.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["receiver_organization_id"], ["organizations.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_specimen_shipments_shipment_no", "specimen_shipments", ["shipment_no"], unique=True)
    op.create_index("ix_specimen_shipments_sender_organization_id", "specimen_shipments", ["sender_organization_id"])
    op.create_index("ix_specimen_shipments_receiver_organization_id", "specimen_shipments", ["receiver_organization_id"])
    op.create_index("ix_specimen_shipments_status", "specimen_shipments", ["status"])
    op.create_index("ix_specimen_shipments_idempotency_key", "specimen_shipments", ["idempotency_key"], unique=True)

    op.create_table(
        "specimen_shipment_items",
        sa.Column("shipment_id", sa.Uuid(as_uuid=False), nullable=False),
        sa.Column("specimen_id", sa.Uuid(as_uuid=False), nullable=False),
        sa.Column("receipt_status", sa.String(30), nullable=False, server_default="pending"),
        sa.Column("receipt_temperature_c", sa.Float(), nullable=True),
        sa.Column("condition_note", sa.Text(), nullable=False, server_default=""),
        sa.Column("exception_reason", sa.Text(), nullable=False, server_default=""),
        sa.Column("received_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("received_by", sa.String(36), nullable=False, server_default=""),
        sa.Column("id", sa.Uuid(as_uuid=False), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["shipment_id"], ["specimen_shipments.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["specimen_id"], ["specimens.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("shipment_id", "specimen_id", name="uq_shipment_specimen"),
    )
    op.create_index("ix_specimen_shipment_items_shipment_id", "specimen_shipment_items", ["shipment_id"])
    op.create_index("ix_specimen_shipment_items_specimen_id", "specimen_shipment_items", ["specimen_id"])
    op.create_index("ix_shipment_items_status", "specimen_shipment_items", ["shipment_id", "receipt_status"])

    op.create_table(
        "specimen_form_templates",
        sa.Column("code", sa.String(50), nullable=False),
        sa.Column("title", sa.String(180), nullable=False),
        sa.Column("category", sa.String(80), nullable=False, server_default="general"),
        sa.Column("version", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("schema_json", sa.Text(), nullable=False, server_default='{"fields":[]}'),
        sa.Column("status", sa.String(20), nullable=False, server_default="draft"),
        sa.Column("organization_scope_id", sa.Uuid(as_uuid=False), nullable=True),
        sa.Column("created_by", sa.String(36), nullable=False, server_default=""),
        sa.Column("approved_by", sa.String(36), nullable=False, server_default=""),
        sa.Column("approved_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("id", sa.Uuid(as_uuid=False), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["organization_scope_id"], ["organizations.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("code", "version", name="uq_specimen_form_code_version"),
    )
    op.create_index("ix_specimen_form_templates_code", "specimen_form_templates", ["code"])
    op.create_index("ix_specimen_form_templates_category", "specimen_form_templates", ["category"])
    op.create_index("ix_specimen_form_status", "specimen_form_templates", ["status", "category"])
    op.create_index("ix_specimen_form_templates_organization_scope_id", "specimen_form_templates", ["organization_scope_id"])

    op.create_table(
        "specimen_form_submissions",
        sa.Column("template_id", sa.Uuid(as_uuid=False), nullable=False),
        sa.Column("specimen_id", sa.Uuid(as_uuid=False), nullable=True),
        sa.Column("organization_id", sa.Uuid(as_uuid=False), nullable=False),
        sa.Column("template_version", sa.Integer(), nullable=False),
        sa.Column("payload_json", sa.Text(), nullable=False, server_default="{}"),
        sa.Column("idempotency_key", sa.String(160), nullable=False),
        sa.Column("status", sa.String(20), nullable=False, server_default="submitted"),
        sa.Column("submitted_by", sa.String(36), nullable=False, server_default=""),
        sa.Column("validated_by", sa.String(36), nullable=False, server_default=""),
        sa.Column("submitted_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("id", sa.Uuid(as_uuid=False), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["template_id"], ["specimen_form_templates.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["specimen_id"], ["specimens.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_specimen_form_submissions_template_id", "specimen_form_submissions", ["template_id"])
    op.create_index("ix_specimen_form_submissions_specimen_id", "specimen_form_submissions", ["specimen_id"])
    op.create_index("ix_specimen_form_submissions_organization_id", "specimen_form_submissions", ["organization_id"])
    op.create_index("ix_specimen_form_submissions_status", "specimen_form_submissions", ["status"])
    op.create_index("ix_specimen_form_submissions_idempotency_key", "specimen_form_submissions", ["idempotency_key"], unique=True)

    op.add_column("sample_custody_events", sa.Column("shipment_id", sa.Uuid(as_uuid=False), nullable=True))
    op.add_column("sample_custody_events", sa.Column("from_organization_id", sa.Uuid(as_uuid=False), nullable=True))
    op.add_column("sample_custody_events", sa.Column("to_organization_id", sa.Uuid(as_uuid=False), nullable=True))
    op.add_column("sample_custody_events", sa.Column("event_type", sa.String(40), nullable=False, server_default="transition"))
    op.add_column("sample_custody_events", sa.Column("previous_event_hash", sa.String(64), nullable=False, server_default=""))
    op.add_column("sample_custody_events", sa.Column("event_hash", sa.String(64), nullable=False, server_default=""))
    op.add_column("sample_custody_events", sa.Column("metadata_json", sa.Text(), nullable=False, server_default="{}"))
    with op.batch_alter_table("sample_custody_events") as batch_op:
        batch_op.create_foreign_key(
            "fk_custody_event_shipment", "specimen_shipments",
            ["shipment_id"], ["id"], ondelete="RESTRICT",
        )
        batch_op.create_foreign_key(
            "fk_custody_event_from_org", "organizations",
            ["from_organization_id"], ["id"], ondelete="RESTRICT",
        )
        batch_op.create_foreign_key(
            "fk_custody_event_to_org", "organizations",
            ["to_organization_id"], ["id"], ondelete="RESTRICT",
        )
    op.create_index("ix_sample_custody_events_shipment_id", "sample_custody_events", ["shipment_id"])
    op.create_index("ix_sample_custody_events_from_organization_id", "sample_custody_events", ["from_organization_id"])
    op.create_index("ix_sample_custody_events_to_organization_id", "sample_custody_events", ["to_organization_id"])

    # PostgreSQL-level protection; application APIs expose no update/delete operation.
    if op.get_bind().dialect.name == "postgresql":
        op.execute("""
            CREATE FUNCTION reject_custody_event_mutation() RETURNS trigger AS $$
            BEGIN
                RAISE EXCEPTION 'sample custody events are append-only';
            END;
            $$ LANGUAGE plpgsql;
        """)
        op.execute("""
            CREATE TRIGGER trg_sample_custody_events_append_only
            BEFORE UPDATE OR DELETE ON sample_custody_events
            FOR EACH ROW EXECUTE FUNCTION reject_custody_event_mutation();
        """)


def downgrade() -> None:
    if op.get_bind().dialect.name == "postgresql":
        op.execute("DROP TRIGGER IF EXISTS trg_sample_custody_events_append_only ON sample_custody_events")
        op.execute("DROP FUNCTION IF EXISTS reject_custody_event_mutation()")

    for name in (
        "ix_sample_custody_events_to_organization_id",
        "ix_sample_custody_events_from_organization_id",
        "ix_sample_custody_events_shipment_id",
    ):
        op.drop_index(name, table_name="sample_custody_events")
    with op.batch_alter_table("sample_custody_events") as batch_op:
        for name in (
            "fk_custody_event_to_org",
            "fk_custody_event_from_org",
            "fk_custody_event_shipment",
        ):
            batch_op.drop_constraint(name, type_="foreignkey")
    for name in (
        "metadata_json", "event_hash", "previous_event_hash", "event_type",
        "to_organization_id", "from_organization_id", "shipment_id",
    ):
        op.drop_column("sample_custody_events", name)

    op.drop_index("ix_specimen_form_submissions_idempotency_key", table_name="specimen_form_submissions")
    op.drop_table("specimen_form_submissions")
    for name in (
        "ix_specimen_form_templates_organization_scope_id",
        "ix_specimen_form_status",
        "ix_specimen_form_templates_category",
        "ix_specimen_form_templates_code",
    ):
        op.drop_index(name, table_name="specimen_form_templates")
    op.drop_table("specimen_form_templates")

    for name in (
        "ix_specimen_shipment_items_specimen_id",
        "ix_specimen_shipment_items_shipment_id",
        "ix_shipment_items_status",
    ):
        op.drop_index(name, table_name="specimen_shipment_items")
    op.drop_table("specimen_shipment_items")

    for name in (
        "ix_specimen_shipments_idempotency_key",
        "ix_specimen_shipments_status",
        "ix_specimen_shipments_receiver_organization_id",
        "ix_specimen_shipments_sender_organization_id",
        "ix_specimen_shipments_shipment_no",
    ):
        op.drop_index(name, table_name="specimen_shipments")
    op.drop_table("specimen_shipments")

    for name in (
        "ix_specimens_current_status",
        "ix_specimens_origin_status",
        "ix_specimens_priority",
        "ix_specimens_status",
        "ix_specimens_program_code",
        "ix_specimens_order_ref",
        "ix_specimens_patient_ref",
        "ix_specimens_current_organization_id",
        "ix_specimens_origin_organization_id",
        "ix_specimens_specimen_type_id",
        "ix_specimens_registration_idempotency_key",
        "ix_specimens_barcode_token",
        "ix_specimens_specimen_no",
    ):
        op.drop_index(name, table_name="specimens")
    op.drop_table("specimens")

    for name in (
        "ix_specimen_types_is_active",
        "ix_specimen_types_category",
        "ix_specimen_types_name",
        "ix_specimen_types_code",
    ):
        op.drop_index(name, table_name="specimen_types")
    op.drop_table("specimen_types")

    op.drop_index("ix_users_organization_id", table_name="users")
    with op.batch_alter_table("users") as batch_op:
        batch_op.drop_constraint("fk_users_organization", type_="foreignkey")
        batch_op.drop_column("organization_id")

    op.drop_index("ix_organizations_parent_organization_id", table_name="organizations")
    with op.batch_alter_table("organizations") as batch_op:
        batch_op.drop_constraint("fk_organizations_parent_organization", type_="foreignkey")
        batch_op.drop_column("facility_level")
        batch_op.drop_column("parent_organization_id")
