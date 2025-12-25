"""add city and country to users_profiles

Revision ID: add_city_country
Revises: 8a75c9b058f7
Create Date: 2025-01-XX XX:XX:XX.XXXXXX

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'add_city_country'
down_revision: Union[str, None] = '8a75c9b058f7'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema: add city and country columns, migrate data, drop location."""
    # Add new columns
    op.add_column('users_profiles', sa.Column('city', sa.String(), nullable=True))
    op.add_column('users_profiles', sa.Column('country', sa.String(), nullable=True))
    
    # Try to migrate existing location data
    # For now, we'll set country to location if it exists (simple migration)
    # In production, you might want more sophisticated parsing
    op.execute("""
        UPDATE users_profiles 
        SET country = location 
        WHERE location IS NOT NULL AND location != ''
    """)
    
    # Drop the old location column
    op.drop_column('users_profiles', 'location')


def downgrade() -> None:
    """Downgrade schema: restore location column, migrate data back, drop city and country."""
    # Add back location column
    op.add_column('users_profiles', sa.Column('location', sa.String(), nullable=True))
    
    # Try to combine city and country back to location
    # Simple approach: use country if available, otherwise city
    op.execute("""
        UPDATE users_profiles 
        SET location = COALESCE(country, city)
        WHERE country IS NOT NULL OR city IS NOT NULL
    """)
    
    # Drop new columns
    op.drop_column('users_profiles', 'country')
    op.drop_column('users_profiles', 'city')

