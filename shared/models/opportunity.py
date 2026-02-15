import typing as t
import datetime

from pydantic import BaseModel
from sqlalchemy import (
    Column,
    String,
    Float,
    BigInteger,
    DateTime,
    Text,
    Boolean,
    Integer,
    ForeignKey,
)

from shared.models.core.base import BaseOrm

from sqlalchemy.dialects.postgresql import JSONB


class OpportunityOrm(BaseOrm):
    __tablename__ = "opportunities"

    title = Column(String, nullable=False)
    description = Column(Text, nullable=False)
    platform_name = Column(String, nullable=False)
    company_name = Column(String, nullable=True)
    company_logo = Column(String, nullable=True)
    deadline = Column(DateTime(timezone=True), nullable=True)
    key_skills = Column(Text, nullable=True)  # Store as comma-separated string
    technical_skills = Column(Text, nullable=True)  # Store as comma-separated string
    opportunity_type = Column(String, nullable=False)
    location = Column(String, nullable=True, default="remote")
    latitude = Column(String, nullable=True)
    longitude = Column(String, nullable=True)
    reward_amount = Column(Float, nullable=True, default=None)
    reward_type = Column(String, nullable=True)
    currency = Column(String, nullable=True, default="USD")
    time_commitment = Column(String, nullable=True)
    know_more_link = Column(String, nullable=False)
    platform_id = Column(String, nullable=True)
    slug = Column(String, nullable=True, unique=True, index=True)  # SEO-friendly slug, unique
    exclusive = Column(Boolean, nullable=True, default=False)
    active = Column(Boolean, nullable=True, default=True)
    is_verified = Column(Boolean, nullable=True, default=False)
    is_featured = Column(Boolean, nullable=True, default=False)
    is_big = Column(Boolean, nullable=True, default=False)  # For major events/opportunities that attract international participants
    
    details = Column(JSONB, nullable=True)
    
    # Archiving and de-duplication
    is_archived = Column(Boolean, nullable=True, default=False, index=True)
    duplicate_of_id = Column(BigInteger, ForeignKey("opportunities.id"), nullable=True, index=True)
    duplicate_score = Column(Float, nullable=True)
    
    # Trending and interaction tracking
    trending_score = Column(Float, nullable=True, default=0.0)
    trending_updated_at = Column(DateTime(timezone=True), nullable=True)
    interaction_count = Column(Integer, nullable=True, default=0)
    like_count = Column(Integer, nullable=True, default=0)
    bookmark_count = Column(Integer, nullable=True, default=0)
    view_count = Column(Integer, nullable=True, default=0)
    dislike_count = Column(Integer, nullable=True, default=0)
    click_count = Column(Integer, nullable=True, default=0)

