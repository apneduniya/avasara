"""add user_bookmarks table and bookmark_count column

Revision ID: 008_add_user_bookmarks
Revises: d9c890b84a39
Create Date: 2026-02-09 12:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '008_add_user_bookmarks'
down_revision: Union[str, Sequence[str], None] = 'd9c890b84a39'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    # 1. Add bookmark_count to opportunities table if it doesn't exist
    op.execute("ALTER TABLE opportunities ADD COLUMN IF NOT EXISTS bookmark_count INTEGER DEFAULT 0")

    # 2. Create user_bookmarks table if it doesn't exist
    op.execute("""
        CREATE TABLE IF NOT EXISTS user_bookmarks (
            id BIGSERIAL PRIMARY KEY,
            user_id VARCHAR NOT NULL REFERENCES "user"(id) ON DELETE CASCADE,
            opportunity_id VARCHAR NOT NULL,
            created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
            updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
        )
    """)
    
    # 3. Add composite index for uniqueness and performance
    # Note: CREATE INDEX IF NOT EXISTS is supported in Postgres 9.5+
    op.execute("CREATE UNIQUE INDEX IF NOT EXISTS idx_user_bookmark ON user_bookmarks (user_id, opportunity_id)")
    op.execute("CREATE INDEX IF NOT EXISTS ix_user_bookmarks_opportunity_id ON user_bookmarks (opportunity_id)")
    op.execute("CREATE INDEX IF NOT EXISTS ix_user_bookmarks_user_id ON user_bookmarks (user_id)")


def downgrade() -> None:
    """Downgrade schema."""
    # 1. Drop user_bookmarks table
    op.execute("DROP TABLE IF EXISTS user_bookmarks CASCADE")

    # 2. Drop potential bookmark columns
    op.execute("ALTER TABLE opportunities DROP COLUMN IF EXISTS _bookmark_count")
    op.execute("ALTER TABLE opportunities DROP COLUMN IF EXISTS bookmark_count")
