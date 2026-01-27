"""Fix timestamp columns to use timezone-aware timestamps

Revision ID: 005_fix_timestamp_columns
Revises: 004_fix_user_id_data_types
Create Date: 2026-01-21 15:37:00.000000

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '005_fix_timestamp_columns'
down_revision = '004_fix_user_id_data_types'
branch_labels = None
depends_on = None


def upgrade():
    # Change TIMESTAMP to TIMESTAMP WITH TIME ZONE for consistency
    op.alter_column('user_rank_snapshots', 'last_computed_at',
                   existing_type=sa.TIMESTAMP(),
                   type_=sa.DateTime(timezone=True),
                   existing_nullable=False)
    
    op.alter_column('user_opportunity_rankings', 'computed_at',
                   existing_type=sa.TIMESTAMP(),
                   type_=sa.DateTime(timezone=True),
                   existing_nullable=False)


def downgrade():
    # Revert back to TIMESTAMP WITHOUT TIME ZONE
    op.alter_column('user_opportunity_rankings', 'computed_at',
                   existing_type=sa.DateTime(timezone=True),
                   type_=sa.TIMESTAMP(),
                   existing_nullable=False)
    
    op.alter_column('user_rank_snapshots', 'last_computed_at',
                   existing_type=sa.DateTime(timezone=True),
                   type_=sa.TIMESTAMP(),
                   existing_nullable=False)
