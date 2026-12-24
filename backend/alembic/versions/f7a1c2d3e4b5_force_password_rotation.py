"""Require temporary password rotation for newly provisioned accounts.

Revision ID: f7a1c2d3e4b5
Revises: f6a9c2d8e410
"""
from alembic import op
import sqlalchemy as sa

revision = "f7a1c2d3e4b5"
down_revision = "f6a9c2d8e410"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "users",
        sa.Column(
            "must_change_password",
            sa.Boolean(),
            nullable=False,
            server_default=sa.false(),
        ),
    )


def downgrade() -> None:
    raise RuntimeError(
        "This BLS-Track migration is forward-only to preserve account security state."
    )
