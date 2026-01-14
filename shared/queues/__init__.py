"""
Queue message payload schemas.

These Pydantic models define the structure of messages passed between services
via RabbitMQ. All services should use these schemas for serialization/deserialization.
"""

from datetime import datetime, timezone
from typing import Optional
from pydantic import BaseModel, Field


class ScrapeResourceHubPayload(BaseModel):
    """Payload for scrape.resource_hub queue.
    
    Triggers the scraper service to fetch opportunities from a platform.
    """
    platform_name: str
    resource_hub_name: str
    triggered_by: str = "scheduler"
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class RankOpportunityPayload(BaseModel):
    """Payload for rank.opportunity queue.
    
    Triggers the ranker service to match an opportunity to users.
    """
    opportunity_id: int
    platform_name: str
    opportunity_type: str
    triggered_by: str = "scraper"
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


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
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class OpportunityNotificationPayload(BaseModel):
    """Payload for opportunity_notifications queue.

    Ready-to-send notification message.
    """
    username: str
    message: str
    opportunity_id: Optional[int] = None
    matched_skills: Optional[list[str]] = None
    opportunity_type: Optional[str] = None
    location_match: Optional[bool] = None
    application_url: Optional[str] = None
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class ProcessFeedbackPayload(BaseModel):
    """Payload for background.process_feedback queue.
    
    Processes user feedback (like/dislike) on opportunities.
    """
    user_id: str
    opportunity_id: int
    interaction_type: str  # 'like' or 'dislike'
    dislike_reason: Optional[str] = None
    dislike_feedback_text: Optional[str] = None
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class RecomputeForUserPayload(BaseModel):
    """Payload for background.recompute_for_user queue.
    
    Triggers recomputation of opportunity rankings for a user.
    """
    user_id: str
    reason: str = "manual_trigger"
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


__all__ = [
    "ScrapeResourceHubPayload",
    "RankOpportunityPayload",
    "NotificationIntentPayload",
    "OpportunityNotificationPayload",
    "ProcessFeedbackPayload",
    "RecomputeForUserPayload",
]
