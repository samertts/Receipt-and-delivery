"""Shared login rate-limit counters.

Revision ID: f6a9c2d8e410
Revises: f5c8e3d0b721
"""
from alembic import op
import sqlalchemy as sa

revision = "f6a9c2d8e410"
down_revision = "f5c8e3d0b721"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "login_rate_limits",
        sa.Column("key_hash", sa.String(length=64), primary_key=True, nullable=False),
        sa.Column("window_start", sa.DateTime(), nullable=False),
        sa.Column("hits", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
    )
    op.create_index(
        "ix_login_rate_limits_updated_at",
        "login_rate_limits",
        ["updated_at"],
    )


def downgrade() -> None:
    raise RuntimeError(
        "This BLS-Track migration is forward-only to preserve shared login rate-limit state."
    )
