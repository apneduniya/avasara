"""add dislike reason and feedback text to user_opportunity_interactions

Revision ID: add_dislike_reason
Revises: 8a75c9b058f7
Create Date: 2025-12-27T01-29-43

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'add_dislike_reason'
down_revision: Union[str, None] = '8a75c9b058f7'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema: create user_opportunity_interactions table if it doesn't exist, then add dislike_reason and dislike_feedback_text columns."""
    # Check if table exists by trying to get its bind
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    tables = inspector.get_table_names()
    
    if 'user_opportunity_interactions' not in tables:
        # Create the table with base columns
        op.create_table('user_opportunity_interactions',
            sa.Column('id', sa.BigInteger(), autoincrement=True, nullable=False),
            sa.Column('user_id', sa.String(), nullable=False),
            sa.Column('opportunity_id', sa.String(), nullable=False),
            sa.Column('interaction_type', sa.String(), nullable=False),
            sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
            sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
            sa.ForeignKeyConstraint(['user_id'], ['user.id'], name=op.f('fk_user_opportunity_interactions_user_id_user'), ondelete='CASCADE'),
            sa.PrimaryKeyConstraint('id', name=op.f('pk_user_opportunity_interactions'))
        )
        # Create indexes
        op.create_index(op.f('ix_user_opportunity_interactions_user_id'), 'user_opportunity_interactions', ['user_id'], unique=False)
        op.create_index(op.f('ix_user_opportunity_interactions_opportunity_id'), 'user_opportunity_interactions', ['opportunity_id'], unique=False)
        op.create_index('idx_user_opportunity', 'user_opportunity_interactions', ['user_id', 'opportunity_id'], unique=False)
        # Add the dislike columns as part of table creation
        op.add_column('user_opportunity_interactions', sa.Column('dislike_reason', sa.String(), nullable=True))
        op.add_column('user_opportunity_interactions', sa.Column('dislike_feedback_text', sa.Text(), nullable=True))
    else:
        # Table exists, just add the columns
        op.add_column('user_opportunity_interactions', sa.Column('dislike_reason', sa.String(), nullable=True))
        op.add_column('user_opportunity_interactions', sa.Column('dislike_feedback_text', sa.Text(), nullable=True))


def downgrade() -> None:
    """Downgrade schema: remove dislike_reason and dislike_feedback_text columns, or drop table if it only has these columns."""
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    
    # Check if table exists
    if 'user_opportunity_interactions' in inspector.get_table_names():
        # Get columns to check if we should drop the table or just the columns
        columns = [col['name'] for col in inspector.get_columns('user_opportunity_interactions')]
        base_columns = {'id', 'user_id', 'opportunity_id', 'interaction_type', 'created_at', 'updated_at'}
        has_base_columns = base_columns.issubset(set(columns))
        
        if has_base_columns:
            # Just remove the dislike columns
            op.drop_column('user_opportunity_interactions', 'dislike_feedback_text')
            op.drop_column('user_opportunity_interactions', 'dislike_reason')
        else:
            # Drop the entire table if it was created by this migration
            op.drop_index('idx_user_opportunity', table_name='user_opportunity_interactions')
            op.drop_index(op.f('ix_user_opportunity_interactions_opportunity_id'), table_name='user_opportunity_interactions')
            op.drop_index(op.f('ix_user_opportunity_interactions_user_id'), table_name='user_opportunity_interactions')
            op.drop_table('user_opportunity_interactions')

