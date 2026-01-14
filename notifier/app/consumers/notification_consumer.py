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
    
    async def process_message(self, message: dict[str, Any]):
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
            if not await self.budget.can_notify(payload.user_id):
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
            message_text = self._build_notification_message(
                opportunity=opportunity,
                matched_skills=payload.matched_skills,
                relevance_score=payload.relevance_score
            )
            
            # Get user's telegram username from delivery channel
            telegram_username = None
            if user.opportunity_delivery_channel:
                telegram_username = user.opportunity_delivery_channel.telegram_username
            
            if not telegram_username:
                logger.debug(f"User {payload.user_id} has no telegram username")
                # Still publish to the notifications queue for other handlers
            
            # Publish to opportunity_notifications queue (for Telegram bot to handle)
            notification = OpportunityNotificationPayload(
                username=telegram_username or payload.user_id,
                message=message_text,
                opportunity_id=payload.opportunity_id,
                matched_skills=payload.matched_skills,
                opportunity_type=payload.opportunity_type,
                location_match=payload.location_match
            )
            
            await self.rabbitmq.publish(
                RabbitMQMessage(
                    body=notification.model_dump(),
                    routing_key=OPPORTUNITY_NOTIFICATIONS
                )
            )
            
            # Update rate limiter and budget
            await self.rate_limiter.record_notification(payload.user_id)
            await self.budget.record_notification(payload.user_id)
            
            logger.info(
                f"✅ Notification published | User: {payload.user_id} | "
                f"Opportunity: {opportunity.title[:30]}..."
            )
            
        except Exception as e:
            logger.error(f"Error processing notification intent: {e}", exc_info=True)
            raise
    
    def _build_notification_message(
        self,
        opportunity,
        matched_skills: list[str],
        relevance_score: float
    ) -> str:
        """Build a notification message for the user."""
        skills_text = ", ".join(matched_skills[:5])
        if len(matched_skills) > 5:
            skills_text += f" (+{len(matched_skills) - 5} more)"
        
        reward_text = ""
        if opportunity.reward_amount:
            reward_text = f"\n💰 Reward: {opportunity.currency or 'USD'} {opportunity.reward_amount:,.0f}"
        
        message = f"""🎯 **New Opportunity Match!**

**{opportunity.title}**

📍 Platform: {opportunity.platform_name}
🏷️ Type: {opportunity.opportunity_type}
🎯 Match: {int(relevance_score * 100)}%
🔧 Skills: {skills_text}{reward_text}

🔗 [View Opportunity]({opportunity.know_more_link})
"""
        return message
