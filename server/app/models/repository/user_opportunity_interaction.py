"""
User-Opportunity Interaction model.

Stores user interactions (like/dislike) with opportunities.
"""

import sqlalchemy as sa
from sqlalchemy import Column, String, ForeignKey, DateTime, Index, Text

from app.models.core.base import BaseOrm


class UserOpportunityInteractionOrm(BaseOrm):
    """
    ORM model for user-opportunity interactions.
    
    Tracks user preferences (like/dislike) for opportunities.
    """
    __tablename__ = "user_opportunity_interactions"
    
    user_id = Column(String, ForeignKey('user.id', ondelete='CASCADE'), nullable=False, index=True)
    opportunity_id = Column(String, nullable=False, index=True)
    interaction_type = Column(String, nullable=False)  # 'like' or 'dislike'
    dislike_reason = Column(String, nullable=True)  # Predefined reason code for dislikes
    dislike_feedback_text = Column(Text, nullable=True)  # Optional user text feedback
    # Note: created_at is inherited from BaseOrm
    
    # Composite index for efficient lookups
    __table_args__ = (
        Index('idx_user_opportunity', 'user_id', 'opportunity_id'),
    )

