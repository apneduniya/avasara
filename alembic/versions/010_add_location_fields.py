"""add location fields to users_profiles and opportunities

Revision ID: 010_add_location_fields
Revises: 009_dynamic_opportunity_details
Create Date: 2026-02-16 04:44:37.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '010_add_location_fields'
down_revision: Union[str, Sequence[str], None] = '009_dynamic_opportunity_details'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    # 1. Add location fields to users_profiles table
    op.add_column('users_profiles', sa.Column('latitude', sa.String(), nullable=True))
    op.add_column('users_profiles', sa.Column('longitude', sa.String(), nullable=True))
    op.add_column('users_profiles', sa.Column('current_city', sa.String(), nullable=True))
    op.add_column('users_profiles', sa.Column('current_country', sa.String(), nullable=True))
    op.add_column('users_profiles', sa.Column('current_latitude', sa.String(), nullable=True))
    op.add_column('users_profiles', sa.Column('current_longitude', sa.String(), nullable=True))
    op.add_column('users_profiles', sa.Column('last_location_update_at', sa.DateTime(timezone=True), nullable=True))
    
    # 2. Add location coordinates to opportunities table
    op.add_column('opportunities', sa.Column('latitude', sa.String(), nullable=True))
    op.add_column('opportunities', sa.Column('longitude', sa.String(), nullable=True))


def downgrade() -> None:
    """Downgrade schema."""
    # 1. Remove location fields from opportunities table
    op.drop_column('opportunities', 'longitude')
    op.drop_column('opportunities', 'latitude')
    
    # 2. Remove location fields from users_profiles table
    op.drop_column('users_profiles', 'last_location_update_at')
    op.drop_column('users_profiles', 'current_longitude')
    op.drop_column('users_profiles', 'current_latitude')
    op.drop_column('users_profiles', 'current_country')
    op.drop_column('users_profiles', 'current_city')
    op.drop_column('users_profiles', 'longitude')
    op.drop_column('users_profiles', 'latitude')
