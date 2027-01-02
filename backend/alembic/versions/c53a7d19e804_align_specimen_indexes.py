"""Align specimen indexes with SQLAlchemy model metadata.
Revision ID: c53a7d19e804
Revises: b42e6f91c803
"""
from alembic import op

revision = "c53a7d19e804"
down_revision = "b42e6f91c803"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_index("ix_specimen_form_templates_status", "specimen_form_templates", ["status"])
    op.drop_index("ix_specimen_routes_program_code", table_name="specimen_routes")


def downgrade() -> None:
    op.create_index("ix_specimen_routes_program_code", "specimen_routes", ["program_code"])
    op.drop_index("ix_specimen_form_templates_status", table_name="specimen_form_templates")
