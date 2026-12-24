"""Add two-person administrative MFA recovery workflow.

Revision ID: c8d4e1f2a903
Revises: b1c2d3e4f506
"""
from alembic import op
import sqlalchemy as sa


revision = "c8d4e1f2a903"
down_revision = "b1c2d3e4f506"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "mfa_admin_recovery_requests",
        sa.Column("id", sa.Uuid(as_uuid=False), primary_key=True),
        sa.Column(
            "requester_user_id",
            sa.Uuid(as_uuid=False),
            sa.ForeignKey("users.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "target_user_id",
            sa.Uuid(as_uuid=False),
            sa.ForeignKey("users.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "approver_user_id",
            sa.Uuid(as_uuid=False),
            sa.ForeignKey("users.id", ondelete="RESTRICT"),
            nullable=True,
        ),
        sa.Column("reason", sa.Text(), nullable=False),
        sa.Column(
            "ticket_reference",
            sa.String(length=120),
            nullable=False,
            server_default="",
        ),
        sa.Column(
            "status",
            sa.String(length=20),
            nullable=False,
            server_default="pending",
        ),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.Column("decided_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("decision_reason", sa.Text(), nullable=True),
        sa.Column(
            "notification_status",
            sa.String(length=30),
            nullable=False,
            server_default="pending",
        ),
        sa.Column(
            "notification_attempts",
            sa.Integer(),
            nullable=False,
            server_default="0",
        ),
        sa.Column("notification_outcome_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "notification_outcome_by_user_id",
            sa.Uuid(as_uuid=False),
            sa.ForeignKey("users.id", ondelete="RESTRICT"),
            nullable=True,
        ),
        sa.Column("notification_outcome_note", sa.Text(), nullable=True),
        sa.CheckConstraint(
            "status IN ('pending', 'approved', 'rejected', 'expired')",
            name="ck_mfa_admin_recovery_status",
        ),
        sa.CheckConstraint(
            "notification_status IN ('pending', 'manual_required', 'delivered', 'failed', 'not_required')",
            name="ck_mfa_admin_recovery_notification_status",
        ),
        sa.CheckConstraint(
            "notification_attempts >= 0",
            name="ck_mfa_admin_recovery_notification_attempts",
        ),
    )
    op.create_index(
        "ix_mfa_admin_recovery_requests_requester_user_id",
        "mfa_admin_recovery_requests",
        ["requester_user_id"],
    )
    op.create_index(
        "ix_mfa_admin_recovery_requests_target_user_id",
        "mfa_admin_recovery_requests",
        ["target_user_id"],
    )
    op.create_index(
        "ix_mfa_admin_recovery_requests_approver_user_id",
        "mfa_admin_recovery_requests",
        ["approver_user_id"],
    )
    op.create_index(
        "ix_mfa_admin_recovery_target_status",
        "mfa_admin_recovery_requests",
        ["target_user_id", "status"],
    )
    op.create_index(
        "ix_mfa_admin_recovery_status_expiry",
        "mfa_admin_recovery_requests",
        ["status", "expires_at"],
    )
    op.create_index(
        "ix_mfa_admin_recovery_requests_expires_at",
        "mfa_admin_recovery_requests",
        ["expires_at"],
    )


def downgrade() -> None:
    raise RuntimeError(
        "Administrative MFA recovery history is security evidence; "
        "this migration is forward-only."
    )
