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

from app.formatters import FormatResolver, CompactFormat, RichFormat
from shared.queues import NotificationIntentPayload
from infra.rabbitmq import RabbitMQClient
from infra.redis_client import get_redis_client

from policies.rate_limiter import RateLimiter
from policies.budget import NotificationBudget
from app.repository.opportunity import OpportunityRepository
from app.repository.users_profile import UsersProfileRepository
from app.delivery.dispatcher import DeliveryDispatcher
from infra.config import config

logger = logging.getLogger(__name__)


class NotificationConsumer:
    """Consumer for notification.intent queue.
    
    Applies policies and dispatches to various delivery channels (Telegram, Email, etc.).
    """
    
    def __init__(self):
        self.rabbitmq = RabbitMQClient()
        self.opportunity_repo = OpportunityRepository()
        self.users_repo = UsersProfileRepository()
        self.rate_limiter = RateLimiter()
        self.budget = NotificationBudget()
        self.delivery_dispatcher = DeliveryDispatcher(self.rabbitmq)
        
        # Initialize format resolver with available formatters
        self.format_resolver = FormatResolver()
        self.format_resolver.register(CompactFormat())
        self.format_resolver.register(RichFormat())
    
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

            if config.OPPORTUNITY_NOTIFICATIONS_PAUSED:
                logger.info(
                    "Opportunity notifications paused (OPPORTUNITY_NOTIFICATIONS_PAUSED); skipping notification intent"
                )
                return

            # Check rate limit
            if not await self.rate_limiter.can_notify(payload.user_id):
                logger.info(f"Rate limited: user {payload.user_id}")
                return
            
            # Check daily budget
            budget_available = await self.budget.can_notify(payload.user_id)
            if not budget_available:
                # BYPASS BUDGET LOGIC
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
            
            # Get platform for format selection
            platform = user.opportunity_delivery_channel.preferred_channel if user.opportunity_delivery_channel else None
            if not platform:
                logger.debug(f"User {payload.user_id} has no preferred delivery channel, skipping")
                return
            
            # Get formatter based on platform and A/B testing
            formatter = self.format_resolver.get_formatter(platform, user_id=user.user_id)
            
            # Get variant info for tracking
            format_variant, is_ab_test = self.format_resolver.get_variant_info(user_id=user.user_id)
            
            # Build notification message
            message_text, tracking_params = await formatter.format(
                opportunity=opportunity,
                user=user,
                matched_skills=payload.matched_skills,
                **{
                    "location_match": payload.location_match,
                    "platform": platform,
                    "format_variant": format_variant,
                    "is_ab_test": is_ab_test
                }
            )
            
            # Dispatch to enabled delivery channels
            dispatched_count = await self.delivery_dispatcher.dispatch(
                user=user,
                opportunity=opportunity,
                message_text=message_text,
                payload=payload,
                tracking_params=tracking_params
            )
            
            if dispatched_count == 0:
                logger.info(f"No delivery channels enabled or available for user {payload.user_id}")
                return
            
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
            redis = await get_redis_client()
            if redis:
                key = f"budget:bypass:{user_id}"
                await redis.incr(key)
                await redis.expire(key, 86400)  # 24 hours
        except Exception as e:
            logger.warning(f"Failed to record bypass: {e}")
