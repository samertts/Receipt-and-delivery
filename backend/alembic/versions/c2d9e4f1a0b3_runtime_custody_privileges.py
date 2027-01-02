"""Restrict the application runtime role on specimen custody history.

Revision ID: c2d9e4f1a0b3
Revises: f6a9c2d8e410
"""
from __future__ import annotations

from alembic import op

revision = "c2d9e4f1a0b3"
down_revision = "f6a9c2d8e410"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # The runtime database-role separation is PostgreSQL-specific. SQLite is
    # retained for local tests and legacy development; it has no PostgreSQL roles.
    if op.get_bind().dialect.name != "postgresql":
        return

    # Use a conditional PostgreSQL block so this migration also renders in
    # Alembic offline SQL mode and remains compatible with local databases
    # that have not created the production-only runtime role.
    op.execute(
        """
        DO $$
        BEGIN
            IF EXISTS (
                SELECT 1
                FROM pg_roles
                WHERE rolname = 'bls_runtime'
            ) THEN
                EXECUTE
                    'REVOKE ALL PRIVILEGES ON TABLE public.sample_custody_events '
                    'FROM bls_runtime';
                EXECUTE
                    'GRANT SELECT, INSERT ON TABLE public.sample_custody_events '
                    'TO bls_runtime';
            END IF;
        END
        $$;
        """
    )


def downgrade() -> None:
    raise RuntimeError(
        "This privilege hardening migration is forward-only; restore privileges only through a reviewed DBA change."
    )
