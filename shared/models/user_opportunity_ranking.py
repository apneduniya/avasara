"""
User opportunity ranking model - stores ordered ranked opportunities per user.
"""

from sqlalchemy import Column, String, BigInteger, Integer, Float, DateTime, Index, ForeignKey
from shared.models.core import Base


class UserOpportunityRanking(Base):
    __tablename__ = "user_opportunity_rankings"

    user_id = Column(String, ForeignKey('user.id', ondelete='CASCADE'), primary_key=True)
    opportunity_id = Column(BigInteger, primary_key=True)
    rank_position = Column(Integer, nullable=False)
    score = Column(Float, nullable=False)
    computed_at = Column(DateTime(timezone=True), nullable=False)

    __table_args__ = (
        Index('idx_user_rank_position', 'user_id', 'rank_position'),
    )
