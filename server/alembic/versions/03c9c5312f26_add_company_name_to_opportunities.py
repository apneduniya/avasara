"""add company_name and company_logo to opportunities

Revision ID: 03c9c5312f26
Revises: f8a1b2c3d4e5
Create Date: 2025-12-20 18:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '03c9c5312f26'
down_revision: Union[str, None] = 'f8a1b2c3d4e5'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Add company_name and company_logo columns to opportunities table."""
    op.add_column('opportunities', sa.Column('company_name', sa.String(), nullable=True))
    op.add_column('opportunities', sa.Column('company_logo', sa.String(), nullable=True))


def downgrade() -> None:
    """Remove company_name and company_logo columns from opportunities table."""
    op.drop_column('opportunities', 'company_logo')
    op.drop_column('opportunities', 'company_name')

