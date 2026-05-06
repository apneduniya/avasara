"""add user_poke_credentials table

Revision ID: 012_add_user_poke_credentials
Revises: 011_add_mcp_query_events
Create Date: 2026-05-06 11:00:00.000000
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "012_add_user_poke_credentials"
down_revision: Union[str, Sequence[str], None] = "011_add_mcp_query_events"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "user_poke_credentials",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("user_id", sa.String(), nullable=False),
        sa.Column("encrypted_api_key", sa.Text(), nullable=False),
        sa.Column("key_hint", sa.String(), nullable=False),
        sa.Column("status", sa.String(), nullable=False, server_default="active"),
        sa.Column("last_verified_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_error", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.ForeignKeyConstraint(["user_id"], ["user.id"], ondelete="CASCADE"),
        sa.UniqueConstraint("user_id", name="uq_user_poke_credentials_user_id"),
    )
    op.create_index("ix_user_poke_credentials_user_id", "user_poke_credentials", ["user_id"])
    op.create_index("ix_user_poke_credentials_status", "user_poke_credentials", ["status"])


def downgrade() -> None:
    op.drop_index("ix_user_poke_credentials_status", table_name="user_poke_credentials")
    op.drop_index("ix_user_poke_credentials_user_id", table_name="user_poke_credentials")
    op.drop_table("user_poke_credentials")
