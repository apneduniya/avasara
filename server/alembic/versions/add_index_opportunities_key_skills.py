"""add index on opportunities key_skills for performance

Revision ID: add_key_skills_index
Revises: ff1d794b3670
Create Date: 2025-01-27

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'add_key_skills_index'
down_revision: Union[str, None] = 'ff1d794b3670'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Add GIN index on key_skills column for fast text search."""
    # Enable pg_trgm extension if not already enabled
    op.execute("CREATE EXTENSION IF NOT EXISTS pg_trgm;")
    
    # Create GIN index concurrently (requires AUTOCOMMIT)
    # CONCURRENTLY cannot run inside a transaction block
    # Commit Alembic's transaction first, then execute with autocommit
    connection = op.get_bind()
    connection.commit()
    
    # Get the underlying psycopg2 connection
    # Try different ways to access the raw connection depending on SQLAlchemy version
    raw_connection = None
    if hasattr(connection, 'connection'):
        conn = connection.connection
        if hasattr(conn, 'dbapi_connection'):
            raw_connection = conn.dbapi_connection
        else:
            raw_connection = conn
    elif hasattr(connection, 'dbapi_connection'):
        raw_connection = connection.dbapi_connection
    else:
        raw_connection = connection
    
    # Set isolation level to AUTOCOMMIT for raw connection
    old_isolation = raw_connection.isolation_level
    raw_connection.set_isolation_level(0)  # 0 = AUTOCOMMIT
    try:
        cursor = raw_connection.cursor()
        cursor.execute("""
            CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_opportunities_key_skills_gin 
            ON opportunities USING gin (key_skills gin_trgm_ops);
        """)
        cursor.close()
    finally:
        # Restore original isolation level
        raw_connection.set_isolation_level(old_isolation)


def downgrade() -> None:
    """Remove GIN index on key_skills column."""
    # Drop index concurrently (requires AUTOCOMMIT)
    # Commit Alembic's transaction first, then execute with autocommit
    connection = op.get_bind()
    connection.commit()
    
    # Get the underlying psycopg2 connection
    # Try different ways to access the raw connection depending on SQLAlchemy version
    raw_connection = None
    if hasattr(connection, 'connection'):
        conn = connection.connection
        if hasattr(conn, 'dbapi_connection'):
            raw_connection = conn.dbapi_connection
        else:
            raw_connection = conn
    elif hasattr(connection, 'dbapi_connection'):
        raw_connection = connection.dbapi_connection
    else:
        raw_connection = connection
    
    # Set isolation level to AUTOCOMMIT for raw connection
    old_isolation = raw_connection.isolation_level
    raw_connection.set_isolation_level(0)  # 0 = AUTOCOMMIT
    try:
        cursor = raw_connection.cursor()
        cursor.execute("DROP INDEX CONCURRENTLY IF EXISTS idx_opportunities_key_skills_gin;")
        cursor.close()
    finally:
        # Restore original isolation level
        raw_connection.set_isolation_level(old_isolation)

