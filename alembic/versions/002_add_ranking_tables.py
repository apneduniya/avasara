"""Add ranking tables for personalized opportunity system

Revision ID: 002
Revises: add_is_big_column_001
Create Date: 2026-01-19 19:05:00.000000

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = '002'
down_revision = 'add_is_big_column_001'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Create user_rank_snapshots table
    op.create_table('user_rank_snapshots',
        sa.Column('user_id', sa.BigInteger(), nullable=False),
        sa.Column('last_computed_at', sa.TIMESTAMP(), nullable=False),
        sa.Column('reason', sa.Text(), nullable=False),
        sa.Column('version', sa.Integer(), nullable=False, server_default='1'),
        sa.PrimaryKeyConstraint('user_id')
    )

    # Create user_opportunity_rankings table
    op.create_table('user_opportunity_rankings',
        sa.Column('user_id', sa.BigInteger(), nullable=False),
        sa.Column('opportunity_id', sa.BigInteger(), nullable=False),
        sa.Column('rank_position', sa.Integer(), nullable=False),
        sa.Column('score', sa.Float(), nullable=False),
        sa.Column('computed_at', sa.TIMESTAMP(), nullable=False),
        sa.PrimaryKeyConstraint('user_id', 'opportunity_id')
    )

    # Create index for efficient ranking queries
    op.create_index('idx_user_rank_position', 'user_opportunity_rankings', ['user_id', 'rank_position'])


def downgrade() -> None:
    op.drop_index('idx_user_rank_position', table_name='user_opportunity_rankings')
    op.drop_table('user_opportunity_rankings')
    op.drop_table('user_rank_snapshots')
