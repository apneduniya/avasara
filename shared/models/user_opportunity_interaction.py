import sqlalchemy as sa
from sqlalchemy import Column, String, ForeignKey, DateTime, Index, Text, Integer

from models.base import BaseOrm


class UserOpportunityInteractionOrm(BaseOrm):
    __tablename__ = "user_opportunity_interactions"
    __table_args__ = {'extend_existing': True}
    
    user_id = Column(String, ForeignKey('user.id', ondelete='CASCADE'), nullable=False, index=True)
    opportunity_id = Column(String, nullable=False, index=True)
    interaction_type = Column(String, nullable=False)
    dislike_reason = Column(String, nullable=True)
    dislike_feedback_text = Column(Text, nullable=True)
    feedback_rating = Column(Integer, nullable=True)
    feedback_reason = Column(String, nullable=True)
    feedback_timestamp = Column(DateTime(timezone=True), nullable=True)
    
    __table_args__ = (
        Index('idx_user_opportunity', 'user_id', 'opportunity_id'),
    )
