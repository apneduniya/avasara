"""add platform performance indexes

Revision ID: f8a1b2c3d4e5
Revises: 513d5fb9daef
Create Date: 2025-12-20 16:30:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'f8a1b2c3d4e5'
down_revision: Union[str, None] = '513d5fb9daef'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """
    Add critical performance indexes to the opportunities table.
    
    These indexes dramatically improve query performance for:
    1. Duplicate detection (platform_name + platform_id lookups)
    2. Deadline filtering
    3. Active opportunity queries
    
    Expected performance improvement: 10-100x faster as database grows
    """
    # Composite index for platform duplicate detection
    # This is THE most critical index - used by all resource hubs
    op.create_index(
        'idx_opportunities_platform_lookup',
        'opportunities',
        ['platform_name', 'platform_id'],
        unique=False
    )
    
    # Index for deadline-based queries (upcoming opportunities, expired checks)
    op.create_index(
        'idx_opportunities_deadline',
        'opportunities',
        ['deadline'],
        unique=False
    )
    
    # Index for active status filtering (most queries only want active=true)
    op.create_index(
        'idx_opportunities_active',
        'opportunities',
        ['active'],
        unique=False
    )
    
    # Composite index for common query pattern: active + deadline
    op.create_index(
        'idx_opportunities_active_deadline',
        'opportunities',
        ['active', 'deadline'],
        unique=False
    )


def downgrade() -> None:
    """Remove all performance indexes"""
    op.drop_index('idx_opportunities_active_deadline', table_name='opportunities')
    op.drop_index('idx_opportunities_active', table_name='opportunities')
    op.drop_index('idx_opportunities_deadline', table_name='opportunities')
    op.drop_index('idx_opportunities_platform_lookup', table_name='opportunities')
