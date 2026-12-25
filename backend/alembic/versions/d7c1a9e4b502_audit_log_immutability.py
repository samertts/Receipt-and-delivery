"""Protect audit history and add full-entry hash chaining.

Revision ID: d7c1a9e4b502
Revises: c2d9e4f1a0b3
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "d7c1a9e4b502"
down_revision = "c2d9e4f1a0b3"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Historical rows remain immutable and retain their legacy hash semantics.
    # New rows populate entry_hash in the application after INSERT/flush.
    op.add_column(
        "audit_logs",
        sa.Column("entry_hash", sa.String(length=64), nullable=True),
    )

    if op.get_bind().dialect.name != "postgresql":
        # SQLite remains the lightweight unit-test backend.
        return

    op.execute(
        """
        CREATE OR REPLACE FUNCTION bls_reject_audit_mutation()
        RETURNS trigger
        LANGUAGE plpgsql
        AS $$
        BEGIN
            RAISE EXCEPTION 'audit_logs is append-only; mutations are forbidden'
                USING ERRCODE = '55000';
        END;
        $$;
        """
    )
    op.execute(
        """
        CREATE TRIGGER trg_audit_logs_no_update_delete
        BEFORE UPDATE OR DELETE ON public.audit_logs
        FOR EACH ROW EXECUTE FUNCTION bls_reject_audit_mutation()
        """
    )
    op.execute(
        """
        CREATE TRIGGER trg_audit_logs_no_truncate
        BEFORE TRUNCATE ON public.audit_logs
        FOR EACH STATEMENT EXECUTE FUNCTION bls_reject_audit_mutation()
        """
    )

    # The runtime API role may read and append audit records, never rewrite history.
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
                    'REVOKE ALL PRIVILEGES ON TABLE public.audit_logs '
                    'FROM bls_runtime';
                EXECUTE
                    'GRANT SELECT, INSERT ON TABLE public.audit_logs '
                    'TO bls_runtime';
            END IF;
        END
        $$;
        """
    )


def downgrade() -> None:
    raise RuntimeError(
        "This audit immutability migration is forward-only; audit history must never be made mutable."
    )
