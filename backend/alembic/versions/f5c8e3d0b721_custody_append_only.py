"""Enforce append-only custody history at the PostgreSQL database layer.

Revision ID: f5c8e3d0b721
Revises: f4b7d2c9a610
"""
from __future__ import annotations

from alembic import op

revision = "f5c8e3d0b721"
down_revision = "f4b7d2c9a610"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        """
        CREATE OR REPLACE FUNCTION bls_reject_custody_mutation()
        RETURNS trigger
        LANGUAGE plpgsql
        AS $$
        BEGIN
            RAISE EXCEPTION 'sample_custody_events is append-only; mutations are forbidden'
                USING ERRCODE = '55000';
        END;
        $$
        """
    )
    op.execute(
        """
        CREATE TRIGGER trg_sample_custody_no_update_delete
        BEFORE UPDATE OR DELETE ON sample_custody_events
        FOR EACH ROW EXECUTE FUNCTION bls_reject_custody_mutation()
        """
    )
    op.execute(
        """
        CREATE TRIGGER trg_sample_custody_no_truncate
        BEFORE TRUNCATE ON sample_custody_events
        FOR EACH STATEMENT EXECUTE FUNCTION bls_reject_custody_mutation()
        """
    )


def downgrade() -> None:
    op.execute(
        "DROP TRIGGER IF EXISTS trg_sample_custody_no_truncate ON sample_custody_events"
    )
    op.execute(
        "DROP TRIGGER IF EXISTS trg_sample_custody_no_update_delete ON sample_custody_events"
    )
    op.execute("DROP FUNCTION IF EXISTS bls_reject_custody_mutation()")
