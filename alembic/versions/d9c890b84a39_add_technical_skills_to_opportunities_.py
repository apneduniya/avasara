"""add technical_skills to opportunities and user_profiles

Revision ID: d9c890b84a39
Revises: 007_archive_and_dedup
Create Date: 2026-02-01 18:42:18.307617

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'd9c890b84a39'
down_revision: Union[str, Sequence[str], None] = '007_archive_and_dedup'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column('opportunities', sa.Column('technical_skills', sa.Text(), nullable=True))
    op.add_column('users_profiles', sa.Column('technical_skills', sa.Text(), nullable=True))


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column('users_profiles', 'technical_skills')
    op.drop_column('opportunities', 'technical_skills')
