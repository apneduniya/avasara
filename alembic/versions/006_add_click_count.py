"""Add click_count column to opportunities table

Revision ID: 006_add_click_count
Revises: 005_fix_timestamp_columns
Create Date: 2026-01-26 12:00:00.000000

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '006_add_click_count'
down_revision = '005_fix_timestamp_columns'
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Add click_count column to opportunities table."""
    # Add click_count column to opportunities table
    op.add_column('opportunities', sa.Column('click_count', sa.Integer(), nullable=True, default=0))

    # Initialize existing opportunities with default value
    op.execute("UPDATE opportunities SET click_count = 0 WHERE click_count IS NULL")


def downgrade() -> None:
    """Remove click_count column from opportunities table."""
    # Drop click_count column
    op.drop_column('opportunities', 'click_count')