"""add index on opportunities key_skills for performance

Revision ID: add_key_skills_index
Revises: ff1d794b3670
Create Date: 2025-01-27

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'add_key_skills_index'
down_revision: Union[str, None] = 'ff1d794b3670'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Add GIN index on key_skills column for fast text search."""
    # Enable pg_trgm extension if not already enabled
    op.execute("CREATE EXTENSION IF NOT EXISTS pg_trgm;")
    
    # Create GIN index (non-concurrent to avoid transaction issues)
    # For production, you can create this concurrently later if needed
    op.execute("""
        CREATE INDEX IF NOT EXISTS idx_opportunities_key_skills_gin 
        ON opportunities USING gin (key_skills gin_trgm_ops);
    """)


def downgrade() -> None:
    """Remove GIN index on key_skills column."""
    op.execute("DROP INDEX IF EXISTS idx_opportunities_key_skills_gin;")

