"""
User Bookmark model.

Stores user bookmarked opportunities independently of other interactions.
"""

from typing import ClassVar
import sqlalchemy as sa
from sqlalchemy import Column, String, ForeignKey, Index

from shared.models.core.base import BaseOrm


class UserBookmarkOrm(BaseOrm):
    """
    ORM model for user bookmarks.
    
    Allows users to save opportunities for later.
    """
    __tablename__ = "user_bookmarks"
    
    user_id = Column(String, ForeignKey('user.id', ondelete='CASCADE'), nullable=False, index=True)
    opportunity_id = Column(String, nullable=False, index=True)
    
    # Composite index for efficient lookups and uniqueness
    __table_args__: ClassVar[tuple[sa.Index]] = (
        Index('idx_user_bookmark', 'user_id', 'opportunity_id', unique=True),
    )
