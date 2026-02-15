from typing import ClassVar

from sqlalchemy import Column, String, Integer, Text, Boolean, JSON, ForeignKey, UniqueConstraint, Index, DateTime

from shared.models.core.base import BaseOrm


class UserProfileOrm(BaseOrm):
    __tablename__ = "users_profiles"

    # One-to-one with Better Auth "user" table (string id)
    # Note: external table name is "user" (quoted). We don't manage that ORM here.
    user_id = Column(String, ForeignKey('user.id', ondelete='CASCADE'), nullable=False, index=True, unique=True)

    # Identity
    full_name = Column(String, nullable=False)
    email = Column(String, nullable=False, unique=True, index=True)

    # Professional summary
    city = Column(String, nullable=True)  # Base city
    country = Column(String, nullable=True)  # Base country
    latitude = Column(String, nullable=True)  # Base latitude
    longitude = Column(String, nullable=True)  # Base longitude
    current_city = Column(String, nullable=True)
    current_country = Column(String, nullable=True)
    current_latitude = Column(String, nullable=True)
    current_longitude = Column(String, nullable=True)
    last_location_update_at = Column(DateTime(timezone=True), nullable=True)
    professional_status = Column(String, nullable=False)  # one of: student/employed/freelancer/intern/indie hacker/other
    years_of_experience = Column(Integer, nullable=True)

    # Skills
    # Store as comma-separated values for simplicity (aligns with OpportunityOrm.key_skills pattern)
    key_skills = Column(Text, nullable=False)
    technical_skills = Column(Text, nullable=True)
    language = Column(String, nullable=True)

    # Links
    linkedin_url = Column(String, nullable=True)
    twitter_url = Column(String, nullable=True)
    portfolio_link = Column(String, nullable=True)

    # Additional information per role (store as JSON blob)
    additional_information = Column(JSON, nullable=True)

    # Delivery channel (store as JSON: { telegram_username, is_email })
    opportunity_delivery_channel = Column(JSON, nullable=True)

    # Invitation tracking: if user was invited by someone, store the inviter's user_id
    # If null/empty, user came on their own (not invited)
    invited_by_user_id = Column(String, ForeignKey('user.id', ondelete='SET NULL'), nullable=True, index=True)

    # Currency preference for displaying opportunity rewards
    preferred_currency = Column(String, nullable=False, default="USD")

    # Activity status: active/inactive
    status = Column(String, nullable=False, default="inactive")
    
    # Onboarding status
    onboarding_completed = Column(Boolean, nullable=False, default=False)
    onboarding_completed_at = Column(DateTime(timezone=True), nullable=True)
    
    # Notification preferences
    notifications_paused = Column(Boolean, nullable=False, default=False)
    notification_frequency = Column(String, nullable=False, default="realtime")  # realtime/daily/weekly

    __table_args__: ClassVar[tuple[UniqueConstraint, UniqueConstraint, Index, Index, Index]] = (
        UniqueConstraint("email", name="uq_users_profiles_email"),
        UniqueConstraint("user_id", name="uq_users_profiles_user_id"),
        Index("ix_users_profiles_user_id", "user_id"),
        Index("ix_users_profiles_email", "email"),
        Index("ix_users_profiles_invited_by_user_id", "invited_by_user_id")
    )


