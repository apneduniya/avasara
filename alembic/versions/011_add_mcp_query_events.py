"""add mcp_query_events table for MCP server telemetry

Revision ID: 011_add_mcp_query_events
Revises: 010_add_location_fields
Create Date: 2026-05-06 09:30:00.000000

The MCP server (avasara-mcp) writes one row per tool call here. Used as the
source of truth for the v1 kill criterion (see design doc P7).
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "011_add_mcp_query_events"
down_revision: Union[str, Sequence[str], None] = "010_add_location_fields"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "mcp_query_events",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("hashed_ip", sa.String(length=64), nullable=False),
        sa.Column("query", sa.String(length=500), nullable=True),
        sa.Column("type", sa.String(length=50), nullable=True),
        sa.Column("location", sa.String(length=200), nullable=True),
        sa.Column("ts", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index("ix_mcp_query_events_ts", "mcp_query_events", ["ts"])
    op.create_index("ix_mcp_query_events_hashed_ip_ts", "mcp_query_events", ["hashed_ip", "ts"])


def downgrade() -> None:
    op.drop_index("ix_mcp_query_events_hashed_ip_ts", table_name="mcp_query_events")
    op.drop_index("ix_mcp_query_events_ts", table_name="mcp_query_events")
    op.drop_table("mcp_query_events")
