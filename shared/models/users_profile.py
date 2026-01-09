from sqlalchemy import Column, String, Integer, Text, Boolean, JSON, ForeignKey, UniqueConstraint, Index, DateTime

from models.base import BaseOrm


class UserProfileOrm(BaseOrm):
    __tablename__ = "users_profiles"

    user_id = Column(String, ForeignKey('user.id', ondelete='CASCADE'), nullable=False, index=True, unique=True)
    full_name = Column(String, nullable=False)
    email = Column(String, nullable=False, unique=True, index=True)
    city = Column(String, nullable=True)
    country = Column(String, nullable=True)
    professional_status = Column(String, nullable=False)
    years_of_experience = Column(Integer, nullable=True)
    key_skills = Column(Text, nullable=False)
    language = Column(String, nullable=True)
    linkedin_url = Column(String, nullable=True)
    twitter_url = Column(String, nullable=True)
    portfolio_link = Column(String, nullable=True)
    additional_information = Column(JSON, nullable=True)
    opportunity_delivery_channel = Column(JSON, nullable=True)
    invited_by_user_id = Column(String, ForeignKey('user.id', ondelete='SET NULL'), nullable=True, index=True)
    preferred_currency = Column(String, nullable=False, default="USD")
    status = Column(String, nullable=False, default="inactive")
    onboarding_completed = Column(Boolean, nullable=False, default=False)
    onboarding_completed_at = Column(DateTime(timezone=True), nullable=True)
    notifications_paused = Column(Boolean, nullable=False, default=False)
    notification_frequency = Column(String, nullable=False, default="realtime")

    __table_args__ = (
        UniqueConstraint("email", name="uq_users_profiles_email"),
        UniqueConstraint("user_id", name="uq_users_profiles_user_id"),
        Index("ix_users_profiles_user_id", "user_id"),
        Index("ix_users_profiles_email", "email"),
        Index("ix_users_profiles_invited_by_user_id", "invited_by_user_id"),
    )
