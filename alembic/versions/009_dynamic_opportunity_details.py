"""update opportunity schema for dynamic details and new fields

Revision ID: 009_dynamic_opportunity_details
Revises: 008_add_user_bookmarks
Create Date: 2026-02-15 12:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


# revision identifiers, used by Alembic.
revision: str = '009_dynamic_opportunity_details'
down_revision: Union[str, Sequence[str], None] = '008_add_user_bookmarks'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    # 1. Add new columns to opportunities table
    # Using batch_op or direct SQL for safety with existing data
    op.add_column('opportunities', sa.Column('reward_type', sa.String(), nullable=True))
    op.add_column('opportunities', sa.Column('time_commitment', sa.String(), nullable=True))
    op.add_column('opportunities', sa.Column('details', postgresql.JSONB(astext_type=sa.Text()), nullable=True))
    
    # 2. Make deadline nullable (it was nullable=False in previous ORM)
    op.alter_column('opportunities', 'deadline',
               existing_type=sa.DateTime(timezone=True),
               nullable=True)


def downgrade() -> None:
    """Downgrade schema."""
    # 1. Revert deadline to NOT NULL (Note: this might fail if there are null values)
    op.alter_column('opportunities', 'deadline',
               existing_type=sa.DateTime(timezone=True),
               nullable=False)
    
    # 2. Drop the new columns
    op.drop_column('opportunities', 'details')
    op.drop_column('opportunities', 'time_commitment')
    op.drop_column('opportunities', 'reward_type')
