"""
PostHog HTTP client for backend event tracking.

This module provides a simple HTTP client to send events to PostHog
from the backend (Python/FastAPI) without requiring the PostHog Python SDK.

Used for tracking critical product metrics:
- Notification sends/clicks
- User feedback
- Retention events
- TTFVN (Time to First Valuable Notification)
"""

import httpx
import typing as t
from datetime import datetime
from app.core.logging import logger
from app.config.settings import config


class PostHogClient:
    """HTTP client for PostHog event tracking from backend."""
    
    def __init__(self):
        self.api_key = getattr(config, "POSTHOG_API_KEY", None)
        self.host = getattr(config, "POSTHOG_HOST", "https://us.i.posthog.com")
        self.enabled = bool(self.api_key) and config.ENVIRONMENT == "production"
        
        if not self.api_key and config.ENVIRONMENT == "production":
            logger.warning("PostHog API key not configured. Metrics tracking disabled.")
    
    async def capture(
        self,
        distinct_id: str,
        event: str,
        properties: t.Optional[t.Dict[str, t.Any]] = None,
        timestamp: t.Optional[datetime] = None,
    ) -> bool:
        """
        Capture an event in PostHog.
        
        Args:
            distinct_id: User identifier (user_id or telegram_username)
            event: Event name (e.g., "notification_sent", "notification_clicked")
            properties: Optional event properties
            timestamp: Optional event timestamp (defaults to now)
            
        Returns:
            True if event was sent successfully, False otherwise
        """
        if not self.enabled:
            if config.ENVIRONMENT == "development":
                logger.debug(f"[PostHog] Would capture: {event} for {distinct_id}", extra={"properties": properties})
            return False
        
        try:
            url = f"{self.host}/capture/"
            payload = {
                "api_key": self.api_key,
                "event": event,
                "distinct_id": distinct_id,
                "properties": properties or {},
            }
            
            if timestamp:
                payload["timestamp"] = timestamp.isoformat()
            
            async with httpx.AsyncClient(timeout=5.0) as client:
                response = await client.post(url, json=payload)
                response.raise_for_status()
                
            logger.debug(f"PostHog event captured: {event} for {distinct_id}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to capture PostHog event {event}: {e}", exc_info=True)
            return False
    
    async def identify(
        self,
        distinct_id: str,
        properties: t.Optional[t.Dict[str, t.Any]] = None,
    ) -> bool:
        """
        Identify a user in PostHog.
        
        Args:
            distinct_id: User identifier
            properties: User properties (email, name, etc.)
            
        Returns:
            True if identification was successful, False otherwise
        """
        if not self.enabled:
            if config.ENVIRONMENT == "development":
                logger.debug(f"[PostHog] Would identify: {distinct_id}", extra={"properties": properties})
            return False
        
        try:
            url = f"{self.host}/capture/"
            payload = {
                "api_key": self.api_key,
                "event": "$identify",
                "distinct_id": distinct_id,
                "$set": properties or {},
            }
            
            async with httpx.AsyncClient(timeout=5.0) as client:
                response = await client.post(url, json=payload)
                response.raise_for_status()
                
            logger.debug(f"PostHog user identified: {distinct_id}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to identify user in PostHog: {e}", exc_info=True)
            return False


# Singleton instance
_posthog_client: t.Optional[PostHogClient] = None


def get_posthog_client() -> PostHogClient:
    """Get or create PostHog client singleton."""
    global _posthog_client
    if _posthog_client is None:
        _posthog_client = PostHogClient()
    return _posthog_client


async def track_notification_sent(
    user_id: str,
    opportunity_id: int,
    opportunity_type: str,
    matched_skills: t.List[str],
    telegram_username: t.Optional[str] = None,
) -> None:
    """Track notification sent event."""
    client = get_posthog_client()
    await client.capture(
        distinct_id=user_id,
        event="notification_sent",
        properties={
            "opportunity_id": opportunity_id,
            "opportunity_type": opportunity_type,
            "matched_skills": matched_skills,
            "matched_skills_count": len(matched_skills),
            "telegram_username": telegram_username,
            "channel": "telegram",
        },
    )


async def track_notification_clicked(
    user_id: str,
    opportunity_id: int,
    source: str = "telegram",
) -> None:
    """Track notification click event (NCR metric)."""
    client = get_posthog_client()
    await client.capture(
        distinct_id=user_id,
        event="notification_clicked",
        properties={
            "opportunity_id": opportunity_id,
            "source": source,
        },
    )


async def track_feedback(
    user_id: str,
    opportunity_id: int,
    feedback_type: str,  # "helpful", "not_relevant", "saved"
    rating: t.Optional[int] = None,
) -> None:
    """Track user feedback on notification."""
    client = get_posthog_client()
    await client.capture(
        distinct_id=user_id,
        event="notification_feedback",
        properties={
            "opportunity_id": opportunity_id,
            "feedback_type": feedback_type,
            "rating": rating,
        },
    )


async def track_user_signup(
    user_id: str,
    email: str,
    telegram_username: t.Optional[str] = None,
    invited_by_user_id: t.Optional[str] = None,
) -> None:
    """Track user signup for retention calculation."""
    client = get_posthog_client()
    
    # Identify user
    await client.identify(
        distinct_id=user_id,
        properties={
            "email": email,
            "telegram_username": telegram_username,
            "invited_by_user_id": invited_by_user_id,
        },
    )
    
    # Track signup event
    await client.capture(
        distinct_id=user_id,
        event="user_signed_up",
        properties={
            "email": email,
            "telegram_username": telegram_username,
            "invited_by_user_id": invited_by_user_id,
        },
    )


async def track_first_notification(
    user_id: str,
    opportunity_id: int,
    days_since_signup: float,
) -> None:
    """Track Time to First Valuable Notification (TTFVN)."""
    client = get_posthog_client()
    await client.capture(
        distinct_id=user_id,
        event="first_notification_received",
        properties={
            "opportunity_id": opportunity_id,
            "days_since_signup": round(days_since_signup, 2),
            "hours_since_signup": round(days_since_signup * 24, 2),
        },
    )


async def track_onboarding_completed(
    user_id: str,
    skills_count: int,
    professional_status: str,
) -> None:
    """Track onboarding completion."""
    client = get_posthog_client()
    await client.capture(
        distinct_id=user_id,
        event="onboarding_completed",
        properties={
            "skills_count": skills_count,
            "professional_status": professional_status,
        },
    )

