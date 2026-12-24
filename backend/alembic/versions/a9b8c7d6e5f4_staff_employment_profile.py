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
    op.create_index(
        "uq_users_employee_code_nonempty",
        "users",
        ["employee_code"],
        unique=True,
        sqlite_where=sa.text("employee_code <> ''"),
        postgresql_where=sa.text("employee_code <> ''"),
    )
    op.create_index("ix_users_employment_status", "users", ["employment_status"], unique=False)
    with op.batch_alter_table("organizations") as batch_op:
        batch_op.add_column(sa.Column("responsible_user_id", sa.String(length=36), nullable=True))
        batch_op.create_foreign_key(
            "fk_organizations_responsible_user_id_users",
            "users", ["responsible_user_id"], ["id"], ondelete="SET NULL"
        )
        batch_op.create_index("ix_organizations_responsible_user_id", ["responsible_user_id"], unique=False)


def downgrade() -> None:
    with op.batch_alter_table("organizations") as batch_op:
        batch_op.drop_index("ix_organizations_responsible_user_id")
        batch_op.drop_constraint("fk_organizations_responsible_user_id_users", type_="foreignkey")
        batch_op.drop_column("responsible_user_id")
    op.drop_index("ix_users_employment_status", table_name="users")
    op.drop_index("uq_users_employee_code_nonempty", table_name="users")
    op.drop_column("users", "employment_status")
    op.drop_column("users", "grade")
    op.drop_column("users", "job_title")
    op.drop_column("users", "employee_code")
