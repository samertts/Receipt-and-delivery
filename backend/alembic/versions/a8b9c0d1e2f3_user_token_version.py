"""Revoke all user sessions when account security state changes.

Revision ID: a8b9c0d1e2f3
Revises: f7a1c2d3e4b5
"""
from alembic import op
import sqlalchemy as sa

revision = "a8b9c0d1e2f3"
down_revision = "f7a1c2d3e4b5"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "users",
        sa.Column("token_version", sa.Integer(), nullable=False, server_default="0"),
    )


def downgrade() -> None:
    raise RuntimeError(
        "This BLS-Track migration is forward-only to preserve session revocation state."
    )
