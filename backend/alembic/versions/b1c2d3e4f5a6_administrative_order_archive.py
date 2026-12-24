"""Create immutable private archive for administrative orders.

Revision ID: b1c2d3e4f5a6
Revises: a9b8c7d6e5f4
"""
from alembic import op
import sqlalchemy as sa

revision = "b1c2d3e4f5a6"
down_revision = "a9b8c7d6e5f4"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "administrative_order_documents",
        sa.Column("id", sa.Uuid(as_uuid=False), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.Column("target_type", sa.String(length=20), nullable=False),
        sa.Column("employee_id", sa.Uuid(as_uuid=False), nullable=True),
        sa.Column("organization_id", sa.Uuid(as_uuid=False), nullable=True),
        sa.Column("order_number", sa.String(length=120), nullable=False),
        sa.Column("order_date", sa.Date(), nullable=False),
        sa.Column("issuing_authority", sa.String(length=180), nullable=False),
        sa.Column("effective_date", sa.Date(), nullable=True),
        sa.Column("notes", sa.Text(), nullable=False),
        sa.Column("original_name", sa.String(length=255), nullable=False),
        sa.Column("storage_name", sa.String(length=80), nullable=False),
        sa.Column("content_type", sa.String(length=40), nullable=False),
        sa.Column("sha256_hash", sa.String(length=64), nullable=False),
        sa.Column("size_bytes", sa.Integer(), nullable=False),
        sa.Column("path", sa.String(length=500), nullable=False),
        sa.Column("uploaded_by_user_id", sa.Uuid(as_uuid=False), nullable=False),
        sa.CheckConstraint(
            "(target_type = 'employee' AND employee_id IS NOT NULL AND organization_id IS NULL) "
            "OR (target_type = 'organization' AND organization_id IS NOT NULL AND employee_id IS NULL)",
            name="ck_admin_order_target_exclusive",
        ),
        sa.ForeignKeyConstraint(["employee_id"], ["users.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["uploaded_by_user_id"], ["users.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("storage_name"),
    )
    op.create_index("ix_administrative_order_documents_target_type", "administrative_order_documents", ["target_type"])
    op.create_index("ix_administrative_order_documents_employee_id", "administrative_order_documents", ["employee_id"])
    op.create_index("ix_administrative_order_documents_organization_id", "administrative_order_documents", ["organization_id"])
    op.create_index("ix_administrative_order_documents_sha256_hash", "administrative_order_documents", ["sha256_hash"])
    op.create_index("ix_administrative_order_documents_uploaded_by_user_id", "administrative_order_documents", ["uploaded_by_user_id"])

    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        op.execute("""
            CREATE OR REPLACE FUNCTION prevent_admin_order_archive_mutation()
            RETURNS trigger AS $function$
            BEGIN
                RAISE EXCEPTION 'administrative order archive is append-only';
            END;
            $function$ LANGUAGE plpgsql
        """)
        op.execute("""
            CREATE TRIGGER trg_admin_order_archive_no_update
            BEFORE UPDATE OR DELETE ON administrative_order_documents
            FOR EACH ROW EXECUTE FUNCTION prevent_admin_order_archive_mutation()
        """)
        op.execute("""
            CREATE TRIGGER trg_admin_order_archive_no_truncate
            BEFORE TRUNCATE ON administrative_order_documents
            FOR EACH STATEMENT EXECUTE FUNCTION prevent_admin_order_archive_mutation()
        """)
    elif bind.dialect.name == "sqlite":
        # SQLite REPLACE may delete a conflicting row without firing DELETE
        # triggers unless recursive_triggers is enabled on every connection.
        # Reject the conflict before SQLite can perform the replacement.
        op.execute("""
            CREATE TRIGGER trg_admin_order_archive_no_replace
            BEFORE INSERT ON administrative_order_documents
            WHEN EXISTS (
                SELECT 1 FROM administrative_order_documents
                WHERE id = NEW.id OR storage_name = NEW.storage_name
            )
            BEGIN
                SELECT RAISE(ABORT, 'administrative order archive is append-only');
            END
        """)
        op.execute("""
            CREATE TRIGGER trg_admin_order_archive_no_update
            BEFORE UPDATE ON administrative_order_documents
            BEGIN
                SELECT RAISE(ABORT, 'administrative order archive is append-only');
            END
        """)
        op.execute("""
            CREATE TRIGGER trg_admin_order_archive_no_delete
            BEFORE DELETE ON administrative_order_documents
            BEGIN
                SELECT RAISE(ABORT, 'administrative order archive is append-only');
            END
        """)


def downgrade() -> None:
    raise RuntimeError(
        "forward-only: administrative order archives are official records; "
        "preserve metadata and files, and roll forward with a new migration"
    )
