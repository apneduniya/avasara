"""Add archiving and deduplication fields to opportunities table

Revision ID: 007_archive_and_dedup
Revises: 006_add_click_count
Create Date: 2026-02-01 12:00:00.000000

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '007_archive_and_dedup'
down_revision = '006_add_click_count'
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Add is_archived, duplicate_of_id, and duplicate_score columns to opportunities table."""
    # Add is_archived column
    op.add_column('opportunities', sa.Column('is_archived', sa.Boolean(), nullable=True, server_default='false'))
    op.create_index('idx_opportunities_is_archived', 'opportunities', ['is_archived'])
    
    # Add duplicate_of_id column with foreign key
    op.add_column('opportunities', sa.Column('duplicate_of_id', sa.BigInteger(), nullable=True))
    op.create_foreign_key(
        'fk_opportunities_duplicate_of_id', 
        'opportunities', 'opportunities', 
        ['duplicate_of_id'], ['id']
    )
    op.create_index('idx_opportunities_duplicate_of_id', 'opportunities', ['duplicate_of_id'])
    
    # Add duplicate_score column
    op.add_column('opportunities', sa.Column('duplicate_score', sa.Float(), nullable=True))
    
    # Initialize existing opportunities with default value
    op.execute("UPDATE opportunities SET is_archived = false WHERE is_archived IS NULL")


def downgrade() -> None:
    """Remove deduplication and archiving columns from opportunities table."""
    # Drop indexes
    op.drop_index('idx_opportunities_duplicate_of_id', table_name='opportunities')
    op.drop_index('idx_opportunities_is_archived', table_name='opportunities')
    
    # Drop foreign key
    op.drop_constraint('fk_opportunities_duplicate_of_id', 'opportunities', type_='foreignkey')
    
    # Drop columns
    op.drop_column('opportunities', 'duplicate_score')
    op.drop_column('opportunities', 'duplicate_of_id')
    op.drop_column('opportunities', 'is_archived')
