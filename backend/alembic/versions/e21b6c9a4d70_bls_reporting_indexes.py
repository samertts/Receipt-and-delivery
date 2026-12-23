"""Add date and organization composite indexes for BLS reporting.

Revision ID: e21b6c9a4d70
Revises: d9e4c7a1b6f2
"""
from __future__ import annotations

from alembic import op

revision = "e21b6c9a4d70"
down_revision = "d9e4c7a1b6f2"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_index("ix_specimens_collected_at", "specimens", ["collected_at"])
    op.create_index(
        "ix_specimens_origin_collected",
        "specimens",
        ["origin_organization_id", "collected_at"],
    )
    op.create_index(
        "ix_specimens_current_collected",
        "specimens",
        ["current_organization_id", "collected_at"],
    )
    op.create_index(
        "ix_specimen_shipments_dispatched_at",
        "specimen_shipments",
        ["dispatched_at"],
    )
    op.create_index(
        "ix_specimen_shipments_sender_dispatched",
        "specimen_shipments",
        ["sender_organization_id", "dispatched_at"],
    )
    op.create_index(
        "ix_specimen_shipments_receiver_dispatched",
        "specimen_shipments",
        ["receiver_organization_id", "dispatched_at"],
    )


def downgrade() -> None:
    op.drop_index("ix_specimen_shipments_receiver_dispatched", table_name="specimen_shipments")
    op.drop_index("ix_specimen_shipments_sender_dispatched", table_name="specimen_shipments")
    op.drop_index("ix_specimen_shipments_dispatched_at", table_name="specimen_shipments")
    op.drop_index("ix_specimens_current_collected", table_name="specimens")
    op.drop_index("ix_specimens_origin_collected", table_name="specimens")
    op.drop_index("ix_specimens_collected_at", table_name="specimens")
