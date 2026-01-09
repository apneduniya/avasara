import logging
from typing import Dict, Any
from datetime import datetime, timedelta

from repository.users_profile import UsersProfileRepository
from repository.user_opportunity_interaction import UserOpportunityInteractionRepository
from shared.queues import NotificationIntentPayload, OpportunityNotificationPayload
from shared.events import OPPORTUNITY_NOTIFICATIONS
from infra.rabbitmq import RabbitMQClient
from infra.redis_adapter import get_redis_client

logger = logging.getLogger(__name__)


class NotifierConsumer:
    """Consumer for notification.intent queue"""
    
    def __init__(self):
        self.rabbitmq = RabbitMQClient()
        self.users_repo = UsersProfileRepository()
        self.interaction_repo = UserOpportunityInteractionRepository()
    
    async def process_message(self, message: Dict[str, Any]):
        """Process notification intent"""
        try:
            intent = NotificationIntentPayload(**message)
            logger.info(f"Processing notification intent for user {intent.user_id}, opportunity {intent.opportunity_id}")
            
            # Load user profile
            user = await self.users_repo.get_profile_by_user_id(intent.user_id)
            if not user:
                logger.error(f"User {intent.user_id} not found")
                return
            
            # Check if notifications are paused
            if user.notifications_paused:
                logger.info(f"Notifications paused for user {intent.user_id}")
                return
            
            # Check notification frequency
            if not await self._should_notify(user, intent):
                logger.info(f"Skipping notification due to frequency settings")
                return
            
            # Check if user already interacted with this opportunity
            interaction = await self.interaction_repo.get_interaction(
                intent.user_id,
                str(intent.opportunity_id)
            )
            if interaction:
                logger.info(f"User already interacted with opportunity {intent.opportunity_id}")
                return
            
            # Apply rate limiting (max 10 notifications per hour per user)
            if not await self._check_rate_limit(intent.user_id):
                logger.info(f"Rate limit exceeded for user {intent.user_id}")
                return
            
            # Get delivery channel
            delivery_channel = user.opportunity_delivery_channel or {}
            telegram_username = delivery_channel.get('telegram_username')
            
            if not telegram_username:
                logger.warning(f"No telegram username for user {intent.user_id}")
                return
            
            # Build notification message
            message_text = self._build_message(intent, user)
            
            # Create notification payload
            notification = OpportunityNotificationPayload(
                username=telegram_username,
                message=message_text,
                opportunity_id=intent.opportunity_id,
                matched_skills=intent.matched_skills,
                opportunity_type=intent.opportunity_type,
                location_match=intent.location_match
            )
            
            # Publish to delivery queue
            await self.rabbitmq.publish(
                routing_key=OPPORTUNITY_NOTIFICATIONS,
                body=notification.model_dump()
            )
            
            # Update rate limit counter
            await self._increment_rate_limit(intent.user_id)
            
            logger.info(f"✅ Notification published for user {intent.user_id}")
            
        except Exception as e:
            logger.error(f"Error processing notification intent: {e}", exc_info=True)
            raise
    
    async def _should_notify(self, user, intent: NotificationIntentPayload) -> bool:
        """Check if user should be notified based on frequency settings"""
        frequency = user.notification_frequency or "realtime"
        
        if frequency == "realtime":
            return True
        
        # For daily/weekly, check last notification time
        redis = await get_redis_client()
        if not redis:
            return True  # If Redis unavailable, allow notification
        
        key = f"last_notification:{user.user_id}"
        last_notified = await redis.get(key)
        
        if not last_notified:
            return True
        
        last_time = datetime.fromisoformat(last_notified.decode())
        now = datetime.utcnow()
        
        if frequency == "daily":
            return (now - last_time) > timedelta(hours=24)
        elif frequency == "weekly":
            return (now - last_time) > timedelta(days=7)
        
        return True
    
    async def _check_rate_limit(self, user_id: str) -> bool:
        """Check if user has exceeded rate limit"""
        redis = await get_redis_client()
        if not redis:
            return True  # If Redis unavailable, allow notification
        
        key = f"notification_count:{user_id}"
        count = await redis.get(key)
        
        if not count:
            return True
        
        return int(count) < 10  # Max 10 per hour
    
    async def _increment_rate_limit(self, user_id: str):
        """Increment rate limit counter"""
        redis = await get_redis_client()
        if not redis:
            return
        
        key = f"notification_count:{user_id}"
        await redis.incr(key)
        await redis.expire(key, 3600)  # 1 hour TTL
    
    def _build_message(self, intent: NotificationIntentPayload, user) -> str:
        """Build notification message"""
        # Simple message for now - can be enhanced with templates
        skills_text = ", ".join(intent.matched_skills[:3]) if intent.matched_skills else "your skills"
        score_percent = int(intent.relevance_score * 100)
        
        return (
            f"🎯 New {intent.opportunity_type} opportunity matching {skills_text}!\n\n"
            f"Match score: {score_percent}%\n"
            f"{'📍 Location match!' if intent.location_match else ''}\n\n"
            f"Check it out now!"
        )
