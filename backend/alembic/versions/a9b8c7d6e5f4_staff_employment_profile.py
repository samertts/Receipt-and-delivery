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


def downgrade() -> None:
    op.drop_index("ix_users_employment_status", table_name="users")
    op.drop_index("ix_users_employee_code", table_name="users")
    op.drop_column("users", "employment_status")
    op.drop_column("users", "grade")
    op.drop_column("users", "job_title")
    op.drop_column("users", "employee_code")
