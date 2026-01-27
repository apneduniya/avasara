"""Add is_big column to opportunities table

Revision ID: add_is_big_column_001
Revises: 
Create Date: 2026-01-19 17:43:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'add_is_big_column_001'
down_revision: Union[str, Sequence[str], None] = None  # Replace with actual previous revision if exists
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Add is_big column to opportunities table."""
    op.add_column('opportunities', sa.Column('is_big', sa.Boolean(), nullable=True, default=False))


def downgrade() -> None:
    """Remove is_big column from opportunities table."""
    op.drop_column('opportunities', 'is_big')
