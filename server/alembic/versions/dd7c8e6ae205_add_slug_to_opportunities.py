"""add_slug_to_opportunities

Revision ID: dd7c8e6ae205
Revises: add_user_preferences
Create Date: 2025-12-31 22:52:49.615666

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'dd7c8e6ae205'
down_revision: Union[str, Sequence[str], None] = 'add_user_preferences'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Add slug column to opportunities table."""
    op.add_column('opportunities', sa.Column('slug', sa.String(), nullable=True))
    op.create_index('ix_opportunities_slug', 'opportunities', ['slug'], unique=True)


def downgrade() -> None:
    """Remove slug column from opportunities table."""
    op.drop_index('ix_opportunities_slug', table_name='opportunities')
    op.drop_column('opportunities', 'slug')
