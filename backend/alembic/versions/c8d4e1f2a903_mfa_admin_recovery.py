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
        sa.CheckConstraint(
            "requester_user_id <> target_user_id",
            name="ck_mfa_admin_recovery_distinct_requester_target",
        ),
        sa.CheckConstraint(
            "expires_at > created_at",
            name="ck_mfa_admin_recovery_expiry_after_creation",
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


    # The immutable state-machine triggers are PostgreSQL-specific. SQLite is
    # used for fast migration smoke tests; production PostgreSQL receives the
    # full trigger enforcement. Portable table CHECK constraints remain active
    # on both dialects.
    if op.get_bind().dialect.name == "postgresql":
        op.execute(
            """
            CREATE OR REPLACE FUNCTION bls_guard_mfa_admin_recovery_request()
            RETURNS trigger AS $mfa$
            BEGIN
                IF TG_OP = 'DELETE' THEN
                    RAISE EXCEPTION 'MFA recovery requests are retained as security evidence'
                        USING ERRCODE = 'P0001';
                END IF;
    
                IF TG_OP = 'INSERT' THEN
                    IF NEW.status <> 'pending'
                       OR NEW.approver_user_id IS NOT NULL
                       OR NEW.decided_at IS NOT NULL
                       OR NEW.notification_status <> 'pending'
                       OR NEW.notification_attempts <> 0
                       OR NEW.requester_user_id = NEW.target_user_id
                       OR NEW.expires_at <= NEW.created_at THEN
                        RAISE EXCEPTION 'Invalid initial MFA recovery request state'
                            USING ERRCODE = 'P0001';
                    END IF;
                    RETURN NEW;
                END IF;
    
                IF NEW.id IS DISTINCT FROM OLD.id
                   OR NEW.requester_user_id IS DISTINCT FROM OLD.requester_user_id
                   OR NEW.target_user_id IS DISTINCT FROM OLD.target_user_id
                   OR NEW.reason IS DISTINCT FROM OLD.reason
                   OR NEW.ticket_reference IS DISTINCT FROM OLD.ticket_reference
                   OR NEW.created_at IS DISTINCT FROM OLD.created_at
                   OR NEW.expires_at IS DISTINCT FROM OLD.expires_at THEN
                    RAISE EXCEPTION 'MFA recovery request identity and justification are immutable'
                        USING ERRCODE = 'P0001';
                END IF;
    
                IF OLD.status <> 'pending' AND NEW.status IS DISTINCT FROM OLD.status THEN
                    RAISE EXCEPTION 'MFA recovery request status is terminal after decision'
                        USING ERRCODE = 'P0001';
                END IF;
    
                IF OLD.approver_user_id IS NOT NULL
                   AND NEW.approver_user_id IS DISTINCT FROM OLD.approver_user_id THEN
                    RAISE EXCEPTION 'MFA recovery approver is immutable'
                        USING ERRCODE = 'P0001';
                END IF;
    
                IF OLD.decided_at IS NOT NULL
                   AND NEW.decided_at IS DISTINCT FROM OLD.decided_at THEN
                    RAISE EXCEPTION 'MFA recovery decision timestamp is immutable'
                        USING ERRCODE = 'P0001';
                END IF;
    
                IF OLD.status <> 'pending'
                   AND NEW.decision_reason IS DISTINCT FROM OLD.decision_reason THEN
                    RAISE EXCEPTION 'MFA recovery decision reason is immutable'
                        USING ERRCODE = 'P0001';
                END IF;
    
                IF NEW.status = 'pending'
                   AND (
                        NEW.approver_user_id IS NOT NULL
                        OR NEW.decided_at IS NOT NULL
                        OR NEW.notification_status <> 'pending'
                   ) THEN
                    RAISE EXCEPTION 'Pending MFA recovery request has decision metadata'
                        USING ERRCODE = 'P0001';
                END IF;
    
                IF NEW.status IN ('approved', 'rejected')
                   AND (
                        NEW.approver_user_id IS NULL
                        OR NEW.decided_at IS NULL
                        OR NEW.approver_user_id = NEW.requester_user_id
                        OR NEW.approver_user_id = NEW.target_user_id
                   ) THEN
                    RAISE EXCEPTION 'MFA recovery approval/rejection requires a distinct approver'
                        USING ERRCODE = 'P0001';
                END IF;
    
                IF NEW.status = 'expired'
                   AND (NEW.decided_at IS NULL OR NEW.approver_user_id IS NOT NULL) THEN
                    RAISE EXCEPTION 'Expired MFA recovery request has invalid decision metadata'
                        USING ERRCODE = 'P0001';
                END IF;
    
                IF NEW.notification_attempts < OLD.notification_attempts
                   OR NEW.notification_attempts > OLD.notification_attempts + 1 THEN
                    RAISE EXCEPTION 'MFA recovery notification attempts must increase by at most one'
                        USING ERRCODE = 'P0001';
                END IF;
    
                IF OLD.notification_status = 'delivered'
                   AND NEW.notification_status <> 'delivered' THEN
                    RAISE EXCEPTION 'Delivered MFA recovery notification is terminal'
                        USING ERRCODE = 'P0001';
                END IF;
    
                IF NEW.notification_status IS DISTINCT FROM OLD.notification_status
                   AND NOT (
                        (OLD.status = 'pending' AND NEW.status = 'approved'
                         AND NEW.notification_status = 'manual_required')
                        OR
                        (OLD.status = 'pending' AND NEW.status IN ('rejected', 'expired')
                         AND NEW.notification_status = 'not_required')
                        OR
                        (OLD.status = 'approved' AND NEW.status = 'approved'
                         AND NEW.notification_status IN ('delivered', 'failed'))
                   ) THEN
                    RAISE EXCEPTION 'Invalid MFA recovery notification state transition'
                        USING ERRCODE = 'P0001';
                END IF;
    
                IF NEW.notification_status = 'manual_required'
                   AND NEW.status <> 'approved' THEN
                    RAISE EXCEPTION 'Manual notification is only valid after approval'
                        USING ERRCODE = 'P0001';
                END IF;
    
                IF NEW.status = 'approved'
                   AND NEW.notification_status NOT IN ('manual_required', 'delivered', 'failed') THEN
                    RAISE EXCEPTION 'Approved MFA recovery request requires a notification state'
                        USING ERRCODE = 'P0001';
                END IF;
    
                IF NEW.notification_status = 'pending' AND NEW.status <> 'pending' THEN
                    RAISE EXCEPTION 'Pending notification is only valid for pending requests'
                        USING ERRCODE = 'P0001';
                END IF;
    
                IF NEW.notification_status IN ('delivered', 'failed') THEN
                    IF NEW.status <> 'approved'
                       OR NEW.notification_attempts <> OLD.notification_attempts + 1
                       OR NEW.notification_outcome_at IS NULL
                       OR NEW.notification_outcome_by_user_id IS NULL
                       OR NEW.notification_outcome_by_user_id = NEW.target_user_id
                       OR NEW.notification_outcome_note IS NULL THEN
                        RAISE EXCEPTION 'Notification outcome requires an approved request and complete attestation'
                            USING ERRCODE = 'P0001';
                    END IF;
                ELSIF NEW.notification_attempts <> OLD.notification_attempts THEN
                    RAISE EXCEPTION 'Notification attempt count can change only with an outcome'
                        USING ERRCODE = 'P0001';
                ELSIF NEW.notification_outcome_at IS DISTINCT FROM OLD.notification_outcome_at
                   OR NEW.notification_outcome_by_user_id IS DISTINCT FROM OLD.notification_outcome_by_user_id
                   OR NEW.notification_outcome_note IS DISTINCT FROM OLD.notification_outcome_note THEN
                    RAISE EXCEPTION 'Notification outcome fields require an incremented attempt'
                        USING ERRCODE = 'P0001';
                END IF;
    
                IF NEW.status IN ('rejected', 'expired')
                   AND NEW.notification_status <> 'not_required' THEN
                    RAISE EXCEPTION 'Rejected or expired requests cannot require notification'
                        USING ERRCODE = 'P0001';
                END IF;
    
                RETURN NEW;
            END;
            $mfa$ LANGUAGE plpgsql;
            """
        )
        op.execute(
            """
            CREATE TRIGGER trg_mfa_admin_recovery_guard
            BEFORE INSERT OR UPDATE OR DELETE ON mfa_admin_recovery_requests
            FOR EACH ROW EXECUTE FUNCTION bls_guard_mfa_admin_recovery_request();
            """
        )
        op.execute(
            """
            CREATE OR REPLACE FUNCTION bls_prevent_mfa_admin_recovery_truncate()
            RETURNS trigger AS $mfa$
            BEGIN
                RAISE EXCEPTION 'MFA recovery request history cannot be truncated'
                    USING ERRCODE = 'P0001';
            END;
            $mfa$ LANGUAGE plpgsql;
            """
        )
        op.execute(
            """
            CREATE TRIGGER trg_mfa_admin_recovery_no_truncate
            BEFORE TRUNCATE ON mfa_admin_recovery_requests
            FOR EACH STATEMENT EXECUTE FUNCTION bls_prevent_mfa_admin_recovery_truncate();
            """
        )


def downgrade() -> None:
    raise RuntimeError(
        "Administrative MFA recovery history is security evidence; "
        "this migration is forward-only."
    )
