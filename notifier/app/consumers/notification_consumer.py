"""
Notification consumer - processes notification intents from the queue.

The notifier service's responsibility:
1. Consume notification intents from the ranker
2. Apply rate limiting and budget policies
3. Build formatted notification messages
4. Publish to opportunity_notifications queue for telegram-bot to deliver

Note: The notifier does NOT send messages directly - that's the telegram-bot's job.
"""

import logging
from typing import Any

from shared.queues import NotificationIntentPayload, OpportunityNotificationPayload
from shared.events import OPPORTUNITY_NOTIFICATIONS
from infra.rabbitmq import RabbitMQClient, RabbitMQMessage

from policies.rate_limiter import RateLimiter
from policies.budget import NotificationBudget
from app.repository.opportunity import OpportunityRepository
from app.repository.users_profile import UsersProfileRepository
from app.formatters import format_enriched_opportunity

logger = logging.getLogger(__name__)


class NotificationConsumer:
    """Consumer for notification.intent queue.
    
    Applies policies and publishes to opportunity_notifications queue.
    The telegram-bot service consumes from that queue and delivers messages.
    """
    
    def __init__(self):
        self.rabbitmq = RabbitMQClient()
        self.opportunity_repo = OpportunityRepository()
        self.users_repo = UsersProfileRepository()
        self.rate_limiter = RateLimiter()
        self.budget = NotificationBudget()
    
    async def process_message(self, message: dict[str, Any]) -> None:
        """Process a notification intent message.
        
        Args:
            message: Raw message from the queue
        """
        try:
            payload = NotificationIntentPayload(**message)
            logger.info(
                f"📥 Processing notification intent | "
                f"User: {payload.user_id} | "
                f"Opportunity: {payload.opportunity_id} | "
                f"Relevance: {payload.relevance_score:.2f}"
            )
            
            # Check rate limit
            if not await self.rate_limiter.can_notify(payload.user_id):
                logger.info(f"Rate limited: user {payload.user_id}")
                return
            
            # Check daily budget
            budget_available = await self.budget.can_notify(payload.user_id)
            if not budget_available:
                # Check if this is a perfect match that can bypass budget limits
                if payload.relevance_score > 0.95:
                    bypass_allowed = await self._can_bypass_budget_for_perfect_match(payload.user_id)
                    if bypass_allowed:
                        logger.info(f"🎯 Perfect match bypass allowed for user {payload.user_id} (score: {payload.relevance_score:.2f})")
                    else:
                        logger.info(f"Budget exceeded (including bypass limit): user {payload.user_id}")
                        return
                else:
                    logger.info(f"Budget exceeded: user {payload.user_id}")
                    return
            
            # Get user profile
            user = await self.users_repo.get_by_user_id(payload.user_id)
            if not user:
                logger.warning(f"User {payload.user_id} not found")
                return
            
            # Get opportunity
            opportunity = await self.opportunity_repo.get_by_id(payload.opportunity_id)
            if not opportunity:
                logger.warning(f"Opportunity {payload.opportunity_id} not found")
                return
            
            # Build notification message
            message_text = await format_enriched_opportunity(
                opportunity=opportunity,
                user=user,
                matched_skills=payload.matched_skills
            )
            
            # Get user's telegram username from delivery channel
            telegram_username = None
            if user.opportunity_delivery_channel:
                telegram_username = user.opportunity_delivery_channel.telegram_username
            
            # Only send to telegram bot if user has telegram username
            if not telegram_username:
                logger.debug(f"User {payload.user_id} has no telegram username, skipping telegram notification")
                return
            
            # Publish to opportunity_notifications queue (for Telegram bot to handle)
            notification = OpportunityNotificationPayload(
                username=telegram_username,
                message=message_text,
                opportunity_id=payload.opportunity_id,
                slug=opportunity.slug,
                title=opportunity.title,
                matched_skills=payload.matched_skills,
                opportunity_type=payload.opportunity_type,
                location_match=payload.location_match,
                application_url=getattr(opportunity, 'know_more_link', None) or getattr(opportunity, 'application_url', None)
            )
            
            await self.rabbitmq.publish(
                RabbitMQMessage(
                    body=notification.model_dump(),
                    routing_key=OPPORTUNITY_NOTIFICATIONS
                )
            )
            
            # Update rate limiter and budget (or bypass counter)
            await self.rate_limiter.record_notification(payload.user_id)
            if budget_available:
                await self.budget.record_notification(payload.user_id)
            else:
                # This was a perfect match bypass - record it separately
                await self._record_perfect_match_bypass(payload.user_id)
            
            logger.info(
                f"✅ Notification published | User: {payload.user_id} | "
                f"Opportunity: {opportunity.title[:30]}..."
            )
            
        except Exception as e:
            logger.error(f"Error processing notification intent: {e}", exc_info=True)
            raise

    async def _can_bypass_budget_for_perfect_match(self, user_id: str) -> bool:
        """Check if user can bypass budget for perfect match (1-2 per day)."""
        try:
            from infra.redis_client import get_redis_client
            redis = await get_redis_client()
            if redis:
                key = f"budget:bypass:{user_id}"
                bypass_count = await redis.get(key)
                bypass_count = int(bypass_count) if bypass_count else 0

                # Allow up to 2 perfect match bypasses per day
                if bypass_count < 2:
                    return True

            return False
        except Exception as e:
            logger.warning(f"Bypass check error: {e}")
            return False

    async def _record_perfect_match_bypass(self, user_id: str):
        """Record a perfect match bypass against daily limit."""
        try:
            from infra.redis_client import get_redis_client
            redis = await get_redis_client()
            if redis:
                key = f"budget:bypass:{user_id}"
                await redis.incr(key)
                await redis.expire(key, 86400)  # 24 hours
        except Exception as e:
            logger.warning(f"Failed to record bypass: {e}")
