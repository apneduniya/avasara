"""
Queue message payload schemas.

These Pydantic models define the structure of messages passed between services
via RabbitMQ. All services should use these schemas for serialization/deserialization.
"""

from typing import Optional
from pydantic import BaseModel, Field

from shared.constants.timestamp import UTCDateTime, default_utc_factory


class ScrapeResourceHubPayload(BaseModel):
    """Payload for scrape.resource_hub queue.
    
    Triggers the scraper service to fetch opportunities from a platform.
    """
    platform_name: str
    resource_hub_name: str
    triggered_by: str = "scheduler"
    timestamp: UTCDateTime = Field(default_factory=default_utc_factory)


class RankOpportunityPayload(BaseModel):
    """Payload for rank.opportunity queue.
    
    Triggers the ranker service to match an opportunity to users.
    """
    opportunity_id: int
    platform_name: str
    opportunity_type: str
    triggered_by: str = "scraper"
    timestamp: UTCDateTime = Field(default_factory=default_utc_factory)


class NotificationIntentPayload(BaseModel):
    """Payload for notification.intent queue.
    
    Represents a user-opportunity match that should be notified.
    """
    user_id: str
    opportunity_id: int
    relevance_score: float
    matched_skills: list[str]
    opportunity_type: str
    location_match: bool
    timestamp: UTCDateTime = Field(default_factory=default_utc_factory)


class OpportunityNotificationPayload(BaseModel):
    """Payload for opportunity_notifications queue.

    Ready-to-send notification message.
    Telegram bot only works with telegram username.
    """
    username: str  # Telegram username (required)
    message: str
    opportunity_id: Optional[int] = None
    slug: Optional[str] = None  # SEO-friendly slug for opportunity URL
    title: Optional[str] = None  # Opportunity title (for slug generation fallback)
    matched_skills: Optional[list[str]] = None
    opportunity_type: Optional[str] = None
    location_match: Optional[bool] = None
    application_url: Optional[str] = None
    tracking_params: Optional[dict[str, str]] = None
    timestamp: UTCDateTime = Field(default_factory=default_utc_factory)


class ProcessFeedbackPayload(BaseModel):
    """Payload for background.process_feedback queue.
    
    Processes user feedback (like/dislike) on opportunities.
    """
    user_id: str
    opportunity_id: int
    interaction_type: str  # 'like' or 'dislike'
    previous_interaction_type: Optional[str] = None
    dislike_reason: Optional[str] = None
    dislike_feedback_text: Optional[str] = None
    skip_persistence: bool = False # If True, only update counts, not persistence
    timestamp: UTCDateTime = Field(default_factory=default_utc_factory)


class RecomputeForUserPayload(BaseModel):
    """Payload for background.recompute_for_user queue.
    
    Triggers recomputation of opportunity rankings for a user.
    """
    user_id: str
    reason: str = "manual_trigger"
    timestamp: UTCDateTime = Field(default_factory=default_utc_factory)


class WelcomeMatchPayload(BaseModel):
    """Payload for background.welcome_match queue.
    
    Triggers sending welcome/initial matches after channel connection.
    """
    user_id: str
    channel_type: str  # 'telegram' or 'whatsapp'
    is_first_connection: bool = False
    timestamp: UTCDateTime = Field(default_factory=default_utc_factory)


__all__ = [
    "ScrapeResourceHubPayload",
    "RankOpportunityPayload",
    "NotificationIntentPayload",
    "OpportunityNotificationPayload",
    "ProcessFeedbackPayload",
    "RecomputeForUserPayload",
    "WelcomeMatchPayload",
]
