"""Protect audit history and add deterministic full-entry hash chaining.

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
    # Existing audit records are immutable legacy entries. Give them a stable,
    # monotonic order; new rows are linked by chain_sequence and entry_hash.
    op.add_column(
        "audit_logs",
        sa.Column("chain_sequence", sa.BigInteger(), nullable=True),
    )
    op.add_column(
        "audit_logs",
        sa.Column("entry_hash", sa.String(length=64), nullable=True),
    )

    # Keep the data backfill portable across PostgreSQL and SQLite. The
    # deterministic tie-breaker makes the sequence stable for equal timestamps.
    op.execute(
        sa.text(
            """
            UPDATE audit_logs
            SET chain_sequence = (
                SELECT COUNT(*)
                FROM audit_logs AS earlier
                WHERE earlier.created_at < audit_logs.created_at
                   OR (
                       earlier.created_at = audit_logs.created_at
                       AND earlier.id <= audit_logs.id
                   )
            )
            """
        )
    )

    if op.get_bind().dialect.name == "sqlite":
        # SQLite cannot directly alter a column's nullability. Batch mode
        # recreates the table while preserving its data and existing indexes.
        with op.batch_alter_table("audit_logs", recreate="always") as batch_op:
            batch_op.alter_column(
                "chain_sequence",
                existing_type=sa.BigInteger(),
                nullable=False,
            )
    else:
        op.alter_column(
            "audit_logs",
            "chain_sequence",
            existing_type=sa.BigInteger(),
            nullable=False,
        )

    op.create_index(
        "uq_audit_logs_chain_sequence",
        "audit_logs",
        ["chain_sequence"],
        unique=True,
    )

    if op.get_bind().dialect.name != "postgresql":
        # SQLite remains the lightweight unit-test backend. It enforces the
        # same schema contract; PostgreSQL additionally enforces immutability.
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
