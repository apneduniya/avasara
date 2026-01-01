"""add performance indexes for opportunities table

Revision ID: add_opportunities_perf_indexes
Revises: add_user_preferences
Create Date: 2025-01-27

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'add_opportunities_perf_indexes'
down_revision: Union[str, None] = 'dd7c8e6ae205'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Add performance indexes for opportunities table to optimize /opportunities endpoint queries."""
    
    # Index on deadline for filtering by deadline windows (day, week, month, year)
    op.create_index(
        'idx_opportunities_deadline',
        'opportunities',
        ['deadline'],
        unique=False
    )
    
    # Index on opportunity_type for filtering by category (bounties, projects, grants, events)
    op.create_index(
        'idx_opportunities_type',
        'opportunities',
        ['opportunity_type'],
        unique=False
    )
    
    # Index on active for filtering active/inactive opportunities
    op.create_index(
        'idx_opportunities_active',
        'opportunities',
        ['active'],
        unique=False
    )
    
    # Composite index for common filter combinations (deadline, type, active)
    # This optimizes queries that filter by multiple criteria simultaneously
    # Partial index for active opportunities only (most common query pattern)
    op.execute("""
        CREATE INDEX IF NOT EXISTS idx_opportunities_filters_active 
        ON opportunities(deadline, opportunity_type, active) 
        WHERE active = true;
    """)


def downgrade() -> None:
    """Remove performance indexes from opportunities table."""
    
    # Drop composite index
    op.execute("DROP INDEX IF EXISTS idx_opportunities_filters_active;")
    
    # Drop individual indexes
    op.drop_index('idx_opportunities_active', table_name='opportunities')
    op.drop_index('idx_opportunities_type', table_name='opportunities')
    op.drop_index('idx_opportunities_deadline', table_name='opportunities')

