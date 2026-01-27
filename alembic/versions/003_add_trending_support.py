"""Add trending score and interaction counts to opportunities

Revision ID: 003_add_trending_support
Revises: 002_add_ranking_tables
Create Date: 2026-01-21 05:53:00.000000

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = '003_add_trending_support'
down_revision = '002'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Add trending and interaction columns to opportunities table
    op.add_column('opportunities', sa.Column('trending_score', sa.Float(), nullable=True, default=0.0))
    op.add_column('opportunities', sa.Column('trending_updated_at', sa.DateTime(timezone=True), nullable=True))
    op.add_column('opportunities', sa.Column('interaction_count', sa.Integer(), nullable=True, default=0))
    op.add_column('opportunities', sa.Column('like_count', sa.Integer(), nullable=True, default=0))
    op.add_column('opportunities', sa.Column('view_count', sa.Integer(), nullable=True, default=0))
    op.add_column('opportunities', sa.Column('dislike_count', sa.Integer(), nullable=True, default=0))
    
    # Create index for trending queries
    op.create_index('idx_opportunities_trending', 'opportunities', ['trending_score', 'created_at'], postgresql_using='btree')
    
    # Initialize existing opportunities with default values
    op.execute("UPDATE opportunities SET trending_score = 0.0, interaction_count = 0, like_count = 0, view_count = 0, dislike_count = 0 WHERE trending_score IS NULL")


def downgrade() -> None:
    # Drop index
    op.drop_index('idx_opportunities_trending', table_name='opportunities')
    
    # Drop columns
    op.drop_column('opportunities', 'dislike_count')
    op.drop_column('opportunities', 'view_count')
    op.drop_column('opportunities', 'like_count')
    op.drop_column('opportunities', 'interaction_count')
    op.drop_column('opportunities', 'trending_updated_at')
    op.drop_column('opportunities', 'trending_score')
