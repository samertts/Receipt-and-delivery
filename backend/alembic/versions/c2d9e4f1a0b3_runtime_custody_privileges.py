"""Restrict the application runtime role on specimen custody history.

Revision ID: c2d9e4f1a0b3
Revises: f6a9c2d8e410
"""
from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "c2d9e4f1a0b3"
down_revision = "f6a9c2d8e410"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name != "postgresql":
        return

    runtime_role_exists = bind.execute(
        sa.text("SELECT 1 FROM pg_roles WHERE rolname = 'bls_runtime'")
    ).scalar()
    if not runtime_role_exists:
        # Legacy/local environments may not have split DB roles yet.
        # Production Compose provisions the role before applying migrations.
        return

    op.execute(
        "REVOKE ALL PRIVILEGES ON TABLE public.sample_custody_events FROM bls_runtime"
    )
    op.execute(
        "GRANT SELECT, INSERT ON TABLE public.sample_custody_events TO bls_runtime"
    )


def downgrade() -> None:
    raise RuntimeError(
        "This privilege hardening migration is forward-only; restore privileges only through a reviewed DBA change."
    )
