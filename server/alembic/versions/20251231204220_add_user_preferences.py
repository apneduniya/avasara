"""add user preferences and feedback fields

Revision ID: add_user_preferences
Revises: add_key_skills_index
Create Date: 2025-12-31 20:42:20

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = 'add_user_preferences'
down_revision: Union[str, None] = 'add_key_skills_index'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Add user preferences and feedback fields to users_profiles and user_opportunity_interactions."""
    
    # Add columns to users_profiles table
    op.add_column('users_profiles', sa.Column('onboarding_completed', sa.Boolean(), nullable=False, server_default='false'))
    op.add_column('users_profiles', sa.Column('onboarding_completed_at', sa.DateTime(timezone=True), nullable=True))
    op.add_column('users_profiles', sa.Column('notifications_paused', sa.Boolean(), nullable=False, server_default='false'))
    op.add_column('users_profiles', sa.Column('notification_frequency', sa.String(), nullable=False, server_default='realtime'))
    
    # Add columns to user_opportunity_interactions table for feedback
    op.add_column('user_opportunity_interactions', sa.Column('feedback_rating', sa.Integer(), nullable=True))
    op.add_column('user_opportunity_interactions', sa.Column('feedback_reason', sa.String(), nullable=True))
    op.add_column('user_opportunity_interactions', sa.Column('feedback_timestamp', sa.DateTime(timezone=True), nullable=True))
    
    # Add check constraint for notification_frequency
    op.create_check_constraint(
        'ck_users_profiles_notification_frequency',
        'users_profiles',
        "notification_frequency IN ('realtime', 'daily', 'weekly')"
    )
    
    # Add check constraint for feedback_rating
    op.create_check_constraint(
        'ck_user_opportunity_interactions_feedback_rating',
        'user_opportunity_interactions',
        "feedback_rating IS NULL OR (feedback_rating >= 1 AND feedback_rating <= 5)"
    )


def downgrade() -> None:
    """Remove user preferences and feedback fields."""
    
    # Remove check constraints (with IF EXISTS check)
    connection = op.get_bind()
    inspector = sa.inspect(connection)
    
    # Check if constraints exist before dropping
    constraints = [c['name'] for c in inspector.get_check_constraints('user_opportunity_interactions')]
    if 'ck_user_opportunity_interactions_feedback_rating' in constraints:
        op.drop_constraint('ck_user_opportunity_interactions_feedback_rating', 'user_opportunity_interactions', type_='check')
    
    constraints = [c['name'] for c in inspector.get_check_constraints('users_profiles')]
    if 'ck_users_profiles_notification_frequency' in constraints:
        op.drop_constraint('ck_users_profiles_notification_frequency', 'users_profiles', type_='check')
    
    # Remove columns from user_opportunity_interactions (check if they exist first)
    columns = [c['name'] for c in inspector.get_columns('user_opportunity_interactions')]
    if 'feedback_timestamp' in columns:
        op.drop_column('user_opportunity_interactions', 'feedback_timestamp')
    if 'feedback_reason' in columns:
        op.drop_column('user_opportunity_interactions', 'feedback_reason')
    if 'feedback_rating' in columns:
        op.drop_column('user_opportunity_interactions', 'feedback_rating')
    
    # Remove columns from users_profiles (check if they exist first)
    columns = [c['name'] for c in inspector.get_columns('users_profiles')]
    if 'notification_frequency' in columns:
        op.drop_column('users_profiles', 'notification_frequency')
    if 'notifications_paused' in columns:
        op.drop_column('users_profiles', 'notifications_paused')
    if 'onboarding_completed_at' in columns:
        op.drop_column('users_profiles', 'onboarding_completed_at')
    if 'onboarding_completed' in columns:
        op.drop_column('users_profiles', 'onboarding_completed')

