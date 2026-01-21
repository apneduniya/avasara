"""
User ranking snapshot model - tracks ranking freshness per user.
"""

from sqlalchemy import Column, BigInteger, Text, Integer, TIMESTAMP
from shared.models.core import Base


class UserRankSnapshot(Base):
    __tablename__ = "user_rank_snapshots"

    user_id = Column(BigInteger, primary_key=True)
    last_computed_at = Column(TIMESTAMP, nullable=False)
    reason = Column(Text, nullable=False)
    version = Column(Integer, nullable=False, default=1)
