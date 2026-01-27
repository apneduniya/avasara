"""Fix user_id data types in ranking tables to use String instead of BigInteger

Revision ID: 004_fix_user_id_data_types
Revises: 003_add_trending_support
Create Date: 2026-01-21 08:42:00.000000

"""
from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = '004_fix_user_id_data_types'
down_revision = '003_add_trending_support'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Drop existing tables since they're empty and recreate with correct types
    op.drop_index('idx_user_rank_position', table_name='user_opportunity_rankings')
    op.drop_table('user_opportunity_rankings')
    op.drop_table('user_rank_snapshots')
    
    # Recreate user_rank_snapshots with String user_id
    op.create_table('user_rank_snapshots',
        sa.Column('user_id', sa.String(), nullable=False),
        sa.Column('last_computed_at', sa.TIMESTAMP(), nullable=False),
        sa.Column('reason', sa.Text(), nullable=False),
        sa.Column('version', sa.Integer(), nullable=False, server_default='1'),
        sa.PrimaryKeyConstraint('user_id'),
        sa.ForeignKeyConstraint(['user_id'], ['user.id'], ondelete='CASCADE')
    )

    # Recreate user_opportunity_rankings with String user_id
    op.create_table('user_opportunity_rankings',
        sa.Column('user_id', sa.String(), nullable=False),
        sa.Column('opportunity_id', sa.BigInteger(), nullable=False),
        sa.Column('rank_position', sa.Integer(), nullable=False),
        sa.Column('score', sa.Float(), nullable=False),
        sa.Column('computed_at', sa.TIMESTAMP(), nullable=False),
        sa.PrimaryKeyConstraint('user_id', 'opportunity_id'),
        sa.ForeignKeyConstraint(['user_id'], ['user.id'], ondelete='CASCADE')
    )

    # Recreate index for efficient ranking queries
    op.create_index('idx_user_rank_position', 'user_opportunity_rankings', ['user_id', 'rank_position'])


def downgrade() -> None:
    # Drop new tables
    op.drop_index('idx_user_rank_position', table_name='user_opportunity_rankings')
    op.drop_table('user_opportunity_rankings')
    op.drop_table('user_rank_snapshots')
    
    # Recreate original tables with BigInteger user_id
    op.create_table('user_rank_snapshots',
        sa.Column('user_id', sa.BigInteger(), nullable=False),
        sa.Column('last_computed_at', sa.TIMESTAMP(), nullable=False),
        sa.Column('reason', sa.Text(), nullable=False),
        sa.Column('version', sa.Integer(), nullable=False, server_default='1'),
        sa.PrimaryKeyConstraint('user_id')
    )

    op.create_table('user_opportunity_rankings',
        sa.Column('user_id', sa.BigInteger(), nullable=False),
        sa.Column('opportunity_id', sa.BigInteger(), nullable=False),
        sa.Column('rank_position', sa.Integer(), nullable=False),
        sa.Column('score', sa.Float(), nullable=False),
        sa.Column('computed_at', sa.TIMESTAMP(), nullable=False),
        sa.PrimaryKeyConstraint('user_id', 'opportunity_id')
    )

    op.create_index('idx_user_rank_position', 'user_opportunity_rankings', ['user_id', 'rank_position'])
