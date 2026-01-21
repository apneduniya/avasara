"""
User ranking snapshot model - tracks ranking freshness per user.
"""

from sqlalchemy import Column, String, Text, Integer, DateTime, ForeignKey
from shared.models.core import Base


class UserRankSnapshot(Base):
    __tablename__ = "user_rank_snapshots"

    user_id = Column(String, ForeignKey('user.id', ondelete='CASCADE'), primary_key=True)
    last_computed_at = Column(DateTime(timezone=True), nullable=False)
    reason = Column(Text, nullable=False)
    version = Column(Integer, nullable=False, default=1)
