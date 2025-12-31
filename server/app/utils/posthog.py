"""
PostHog analytics integration for product metrics tracking.

Tracks key product metrics:
- NCR (Notification Click Rate)
- Day 7 Retention
- User onboarding events
- Opportunity interactions
"""

import posthog
from typing import Optional, Dict, Any
from datetime import datetime, timezone

from app.core.logging import logger
from app.config.settings import config


class PostHogService:
    """
    PostHog service for tracking product metrics.
    
    Handles initialization and safe event tracking with fallbacks.
    """
    
    _initialized = False
    
    @classmethod
    def initialize(cls) -> None:
        """Initialize PostHog client if enabled and configured."""
        if not config.POSTHOG_ENABLED:
            logger.debug("PostHog is disabled in config")
            return
        
        if not config.POSTHOG_API_KEY:
            logger.warning("PostHOG_API_KEY not set, PostHog tracking disabled")
            return
        
        try:
            posthog.api_key = config.POSTHOG_API_KEY
            posthog.host = config.POSTHOG_HOST or "https://us.i.posthog.com"
            
            # Disable automatic feature flags and session recording for backend
            posthog.disabled = False
            
            cls._initialized = True
            logger.info(f"PostHog initialized with host: {posthog.host}")
        except Exception as e:
            logger.error(f"Error initializing PostHog: {e}", exc_info=True)
            cls._initialized = False
    
    @classmethod
    def is_initialized(cls) -> bool:
        """Check if PostHog is initialized and ready."""
        return cls._initialized and config.POSTHOG_ENABLED
    
    @classmethod
    def capture(
        cls,
        distinct_id: str,
        event_name: str,
        properties: Optional[Dict[str, Any]] = None
    ) -> None:
        """
        Capture a PostHog event.
        
        Args:
            distinct_id: User identifier (user_id or telegram_username)
            event_name: Event name
            properties: Optional event properties
        """
        if not cls.is_initialized():
            if config.ENVIRONMENT == "development":
                logger.debug(f"[PostHog] Event not captured (not initialized): {event_name}", extra={"properties": properties})
            return
        
        try:
            properties = properties or {}
            properties["environment"] = config.ENVIRONMENT
            properties["timestamp"] = datetime.now(timezone.utc).isoformat()
            
            posthog.capture(
                distinct_id=distinct_id,
                event=event_name,
                properties=properties
            )
            logger.debug(f"PostHog event captured: {event_name} for user {distinct_id}")
        except Exception as e:
            logger.error(f"Error capturing PostHog event {event_name}: {e}", exc_info=True)
    
    @classmethod
    def identify(
        cls,
        distinct_id: str,
        properties: Optional[Dict[str, Any]] = None
    ) -> None:
        """
        Identify a user in PostHog.
        
        Args:
            distinct_id: User identifier
            properties: User properties (email, name, etc.)
        """
        if not cls.is_initialized():
            return
        
        try:
            posthog.identify(
                distinct_id=distinct_id,
                properties=properties or {}
            )
            logger.debug(f"PostHog user identified: {distinct_id}")
        except Exception as e:
            logger.error(f"Error identifying user in PostHog: {e}", exc_info=True)
    
    @classmethod
    def shutdown(cls) -> None:
        """Shutdown PostHog client."""
        if cls._initialized:
            try:
                posthog.shutdown()
                logger.info("PostHog client shut down")
            except Exception as e:
                logger.error(f"Error shutting down PostHog: {e}", exc_info=True)


# Product metrics tracking functions

def track_notification_sent(
    user_id: str,
    telegram_username: Optional[str],
    opportunity_id: int,
    matched_skills: Optional[list] = None,
    opportunity_type: Optional[str] = None
) -> None:
    """
    Track when a notification is sent to a user.
    
    Args:
        user_id: User ID
        telegram_username: Telegram username (for identification)
        opportunity_id: Opportunity ID
        matched_skills: List of matched skills
        opportunity_type: Type of opportunity
    """
    distinct_id = telegram_username or user_id
    
    PostHogService.capture(
        distinct_id=distinct_id,
        event_name="notification_sent",
        properties={
            "user_id": user_id,
            "telegram_username": telegram_username,
            "opportunity_id": opportunity_id,
            "matched_skills_count": len(matched_skills) if matched_skills else 0,
            "matched_skills": matched_skills,
            "opportunity_type": opportunity_type,
        }
    )


def track_notification_clicked(
    user_id: str,
    telegram_username: Optional[str],
    opportunity_id: int,
    click_type: str = "link"  # "link", "feedback_helpful", "feedback_not_relevant", "save"
) -> None:
    """
    Track when a user clicks/interacts with a notification.
    
    Args:
        user_id: User ID
        telegram_username: Telegram username
        opportunity_id: Opportunity ID
        click_type: Type of click/interaction
    """
    distinct_id = telegram_username or user_id
    
    PostHogService.capture(
        distinct_id=distinct_id,
        event_name="notification_clicked",
        properties={
            "user_id": user_id,
            "telegram_username": telegram_username,
            "opportunity_id": opportunity_id,
            "click_type": click_type,
        }
    )


def track_user_onboarding_completed(
    user_id: str,
    telegram_username: Optional[str],
    skills_count: int,
    onboarding_completed_at: datetime
) -> None:
    """
    Track when a user completes onboarding.
    
    Args:
        user_id: User ID
        telegram_username: Telegram username
        skills_count: Number of skills added
        onboarding_completed_at: When onboarding was completed
    """
    distinct_id = telegram_username or user_id
    
    PostHogService.identify(
        distinct_id=distinct_id,
        properties={
            "user_id": user_id,
            "telegram_username": telegram_username,
            "onboarding_completed": True,
            "onboarding_completed_at": onboarding_completed_at.isoformat(),
            "skills_count": skills_count,
        }
    )
    
    PostHogService.capture(
        distinct_id=distinct_id,
        event_name="onboarding_completed",
        properties={
            "user_id": user_id,
            "telegram_username": telegram_username,
            "skills_count": skills_count,
            "onboarding_completed_at": onboarding_completed_at.isoformat(),
        }
    )


def track_user_registered(
    user_id: str,
    telegram_username: Optional[str],
    registered_at: datetime
) -> None:
    """
    Track when a user registers (for Day 7 retention calculation).
    
    Args:
        user_id: User ID
        telegram_username: Telegram username
        registered_at: Registration timestamp
    """
    distinct_id = telegram_username or user_id
    
    PostHogService.identify(
        distinct_id=distinct_id,
        properties={
            "user_id": user_id,
            "telegram_username": telegram_username,
            "registered_at": registered_at.isoformat(),
        }
    )
    
    PostHogService.capture(
        distinct_id=distinct_id,
        event_name="user_registered",
        properties={
            "user_id": user_id,
            "telegram_username": telegram_username,
            "registered_at": registered_at.isoformat(),
        }
    )


def track_feedback_submitted(
    user_id: str,
    telegram_username: Optional[str],
    opportunity_id: int,
    rating: Optional[int],
    reason: str
) -> None:
    """
    Track when a user submits feedback on an opportunity.
    
    Args:
        user_id: User ID
        telegram_username: Telegram username
        opportunity_id: Opportunity ID
        rating: Rating (1-5) or None
        reason: Feedback reason
    """
    distinct_id = telegram_username or user_id
    
    PostHogService.capture(
        distinct_id=distinct_id,
        event_name="feedback_submitted",
        properties={
            "user_id": user_id,
            "telegram_username": telegram_username,
            "opportunity_id": opportunity_id,
            "rating": rating,
            "reason": reason,
        }
    )
    
    # Also track as notification click (feedback is a form of engagement)
    track_notification_clicked(
        user_id=user_id,
        telegram_username=telegram_username,
        opportunity_id=opportunity_id,
        click_type=f"feedback_{reason}"
    )

