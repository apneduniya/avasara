from typing import Optional, List
from pydantic import BaseModel
from datetime import datetime


class ScrapeResourceHubPayload(BaseModel):
    """Payload for scrape.resource_hub queue"""
    platform_name: str
    resource_hub_name: str
    triggered_by: str = "scheduler"
    timestamp: datetime = datetime.utcnow()


class RankOpportunityPayload(BaseModel):
    """Payload for rank.opportunity queue"""
    opportunity_id: int
    platform_name: str
    opportunity_type: str
    triggered_by: str = "scraper"
    timestamp: datetime = datetime.utcnow()


class NotificationIntentPayload(BaseModel):
    """Payload for notification.intent queue"""
    user_id: str
    opportunity_id: int
    relevance_score: float
    matched_skills: List[str]
    opportunity_type: str
    location_match: bool
    timestamp: datetime = datetime.utcnow()


class OpportunityNotificationPayload(BaseModel):
    """Payload for opportunity_notifications queue"""
    username: str
    message: str
    opportunity_id: Optional[int] = None
    matched_skills: Optional[List[str]] = None
    opportunity_type: Optional[str] = None
    location_match: Optional[bool] = None
    timestamp: datetime = datetime.utcnow()


class ProcessFeedbackPayload(BaseModel):
    """Payload for background.process_feedback queue"""
    user_id: str
    opportunity_id: int
    interaction_type: str  # 'like' or 'dislike'
    dislike_reason: Optional[str] = None
    dislike_feedback_text: Optional[str] = None
    timestamp: datetime = datetime.utcnow()


class RecomputeForUserPayload(BaseModel):
    """Payload for background.recompute_for_user queue"""
    user_id: str
    reason: str = "manual_trigger"
    timestamp: datetime = datetime.utcnow()
