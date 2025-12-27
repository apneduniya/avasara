"""merge city_country and dislike_reason migrations

Revision ID: ff1d794b3670
Revises: add_city_country, add_dislike_reason
Create Date: 2025-12-27 01:49:34.704658

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'ff1d794b3670'
down_revision: Union[str, Sequence[str], None] = ('add_city_country', 'add_dislike_reason')
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    pass


def downgrade() -> None:
    """Downgrade schema."""
    pass
