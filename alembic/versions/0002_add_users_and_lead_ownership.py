"""Add users and assign leads to their owners.

Revision ID: 0002_add_users
Revises: 0001_create_leads
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "0002_add_users"
down_revision: Union[str, None] = "0001_create_leads"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("email", sa.String(length=255), nullable=False),
        sa.Column("hashed_password", sa.String(length=255), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("email"),
    )
    op.create_index("ix_users_email", "users", ["email"], unique=True)

    # Nullable to preserve compatibility with leads created before authentication.
    op.add_column("leads", sa.Column("owner_id", sa.Integer(), nullable=True))
    op.create_foreign_key(
        "fk_leads_owner_id_users",
        "leads",
        "users",
        ["owner_id"],
        ["id"],
        ondelete="CASCADE",
    )
    op.create_index("ix_leads_owner_id", "leads", ["owner_id"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_leads_owner_id", table_name="leads")
    op.drop_constraint("fk_leads_owner_id_users", "leads", type_="foreignkey")
    op.drop_column("leads", "owner_id")
    op.drop_index("ix_users_email", table_name="users")
    op.drop_table("users")
