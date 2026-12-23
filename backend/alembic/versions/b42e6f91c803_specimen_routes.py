"""Configure approved specimen movement routes.

Revision ID: b42e6f91c803
Revises: a31f9c7d42e1
"""

from alembic import op
import sqlalchemy as sa

revision = "b42e6f91c803"
down_revision = "a31f9c7d42e1"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "specimen_routes",
        sa.Column("sender_organization_id", sa.Uuid(as_uuid=False), nullable=False),
        sa.Column("receiver_organization_id", sa.Uuid(as_uuid=False), nullable=False),
        sa.Column("specimen_type_id", sa.Uuid(as_uuid=False), nullable=True),
        sa.Column("program_code", sa.String(40), nullable=False, server_default=""),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created_by", sa.String(36), nullable=False, server_default=""),
        sa.Column("id", sa.Uuid(as_uuid=False), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(
            ["sender_organization_id"], ["organizations.id"], ondelete="RESTRICT"
        ),
        sa.ForeignKeyConstraint(
            ["receiver_organization_id"], ["organizations.id"], ondelete="RESTRICT"
        ),
        sa.ForeignKeyConstraint(
            ["specimen_type_id"], ["specimen_types.id"], ondelete="RESTRICT"
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_specimen_routes_sender_organization_id",
        "specimen_routes",
        ["sender_organization_id"],
    )
    op.create_index(
        "ix_specimen_routes_receiver_organization_id",
        "specimen_routes",
        ["receiver_organization_id"],
    )
    op.create_index(
        "ix_specimen_routes_specimen_type_id",
        "specimen_routes",
        ["specimen_type_id"],
    )
    op.create_index("ix_specimen_routes_program_code", "specimen_routes", ["program_code"])
    op.create_index("ix_specimen_routes_is_active", "specimen_routes", ["is_active"])
    op.create_index(
        "ix_specimen_routes_lookup",
        "specimen_routes",
        ["sender_organization_id", "receiver_organization_id", "is_active"],
    )


def downgrade() -> None:
    op.drop_index("ix_specimen_routes_lookup", table_name="specimen_routes")
    op.drop_index("ix_specimen_routes_is_active", table_name="specimen_routes")
    op.drop_index("ix_specimen_routes_program_code", table_name="specimen_routes")
    op.drop_index("ix_specimen_routes_specimen_type_id", table_name="specimen_routes")
    op.drop_index("ix_specimen_routes_receiver_organization_id", table_name="specimen_routes")
    op.drop_index("ix_specimen_routes_sender_organization_id", table_name="specimen_routes")
    op.drop_table("specimen_routes")
