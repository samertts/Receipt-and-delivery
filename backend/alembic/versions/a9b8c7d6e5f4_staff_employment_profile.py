"""Add employee profile and employment status fields.

Revision ID: a9b8c7d6e5f4
Revises: f7a1c2d3e4b5
"""
from alembic import op
import sqlalchemy as sa

revision = "a9b8c7d6e5f4"
down_revision = "f7a1c2d3e4b5"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("users", sa.Column("employee_code", sa.String(length=80), nullable=False, server_default=""))
    op.add_column("users", sa.Column("job_title", sa.String(length=180), nullable=False, server_default=""))
    op.add_column("users", sa.Column("grade", sa.String(length=40), nullable=False, server_default=""))
    op.add_column("users", sa.Column("employment_status", sa.String(length=24), nullable=False, server_default="active"))
    op.create_index("ix_users_employee_code", "users", ["employee_code"], unique=False)
    op.create_index("ix_users_employment_status", "users", ["employment_status"], unique=False)
    op.add_column("organizations", sa.Column("responsible_user_id", sa.String(length=36), nullable=True))
    op.create_foreign_key(
        "fk_organizations_responsible_user_id_users",
        "organizations", "users", ["responsible_user_id"], ["id"], ondelete="SET NULL"
    )
    op.create_index("ix_organizations_responsible_user_id", "organizations", ["responsible_user_id"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_organizations_responsible_user_id", table_name="organizations")
    op.drop_constraint("fk_organizations_responsible_user_id_users", "organizations", type_="foreignkey")
    op.drop_column("organizations", "responsible_user_id")
    op.drop_index("ix_users_employment_status", table_name="users")
    op.drop_index("ix_users_employee_code", table_name="users")
    op.drop_column("users", "employment_status")
    op.drop_column("users", "grade")
    op.drop_column("users", "job_title")
    op.drop_column("users", "employee_code")
