"""
Service for triggering ranking recomputation with priority and debouncing.
"""

import logging
from typing import Optional
from datetime import datetime, timezone

from shared.events import RANK_OPPORTUNITY
from infra.rabbitmq import RabbitMQClient, RabbitMQMessage
from app.service.debounce import RankingDebounceService

logger = logging.getLogger(__name__)


class RankingTriggerService:
    """Service for triggering ranking recomputation with proper debouncing and priority."""
    
    # Priority levels (higher number = higher priority)
    PRIORITY_SCRAPE = 3  # New opportunities scraped
    PRIORITY_FEEDBACK = 2  # User feedback accumulated
    PRIORITY_PROFILE = 1  # Profile changes
    PRIORITY_NO_RANKED_OPPORTUNITIES = 0  # No ranked opportunities
    
    def __init__(self):
        self.rabbitmq = RabbitMQClient()
        self.debounce_service = RankingDebounceService()
    
    async def trigger_profile_change_recompute(
        self,
        user_id: str,
        change_type: str  # 'skills' or 'preferences'
    ) -> bool:
        """
        Trigger recompute due to profile changes.
        
        Args:
            user_id: User whose profile changed
            change_type: Type of change ('skills' or 'preferences')
            
        Returns:
            True if recompute was triggered, False if debounced
        """
        try:
            # Check debouncing
            should_trigger = await self.debounce_service.should_trigger_recompute(
                user_id=user_id,
                trigger_type="profile_change",
                change_type=change_type
            )
            
            if not should_trigger:
                logger.debug(f"Profile change recompute debounced for user {user_id}")
                return False
            
            # Create payload for ranker
            rank_payload = {
                "user_id": user_id,
                "reason": f"profile_change_{change_type}",
                "recompute_type": "user_specific"
            }
            
            # Publish directly to ranker with priority
            await self._publish_to_ranker(rank_payload, self.PRIORITY_PROFILE)
            
            logger.info(f"Triggered profile change recompute for user {user_id}, type: {change_type}")
            return True
            
        except Exception as e:
            logger.error(f"Error triggering profile change recompute for user {user_id}: {e}")
            return False
    
    async def trigger_feedback_recompute(
        self,
        user_id: str,
        feedback_count: int
    ) -> bool:
        """
        Trigger recompute due to accumulated feedback.
        
        Args:
            user_id: User who provided feedback
            feedback_count: Number of feedback items accumulated
            
        Returns:
            True if recompute was triggered, False if debounced
        """
        try:
            # Check debouncing
            should_trigger = await self.debounce_service.should_trigger_recompute(
                user_id=user_id,
                trigger_type="feedback"
            )
            
            if not should_trigger:
                logger.debug(f"Feedback recompute debounced for user {user_id}")
                return False
            
            # Create payload for ranker
            rank_payload = {
                "user_id": user_id,
                "reason": f"feedback_accumulated_{feedback_count}",
                "recompute_type": "user_specific"
            }
            
            # Publish directly to ranker with priority
            await self._publish_to_ranker(rank_payload, self.PRIORITY_FEEDBACK)
            
            logger.info(f"Triggered feedback recompute for user {user_id}, count: {feedback_count}")
            return True
            
        except Exception as e:
            logger.error(f"Error triggering feedback recompute for user {user_id}: {e}")
            return False
    
    async def trigger_scrape_recompute(
        self,
        user_id: str,
        platform_name: str
    ) -> bool:
        """
        Trigger recompute due to new opportunities from scraping.
        
        Args:
            user_id: User to recompute for
            platform_name: Platform where new opportunities were found
            
        Returns:
            True if recompute was triggered
        """
        try:
            # No debouncing for scrape triggers (highest priority)
            rank_payload = {
                "user_id": user_id,
                "reason": f"new_opportunities_{platform_name}",
                "recompute_type": "user_specific"
            }
            
            # Publish directly to ranker with highest priority
            await self._publish_to_ranker(rank_payload, self.PRIORITY_SCRAPE)
            
            logger.info(f"Triggered scrape recompute for user {user_id}, platform: {platform_name}")
            return True
            
        except Exception as e:
            logger.error(f"Error triggering scrape recompute for user {user_id}: {e}")
            return False
    
    async def trigger_no_ranked_opportunities_recompute(
        self,
        user_id: str,
    ) -> bool:
        """
        Trigger recompute due to no ranked opportunities.
        """
        try:
            should_trigger = await self.debounce_service.should_trigger_recompute(
                user_id=user_id,
                trigger_type="no_ranked_opportunities"
            )
            
            if not should_trigger:
                logger.debug(f"No ranked opportunities recompute debounced for user {user_id}")
                return False

            rank_payload = {
                "user_id": user_id,
                "reason": f"no_ranked_opportunities",
                "recompute_type": "user_specific"
            }
            
            # Publish directly to ranker with highest priority
            await self._publish_to_ranker(rank_payload, self.PRIORITY_NO_RANKED_OPPORTUNITIES)
            
            logger.info(f"Triggered no ranked opportunities recompute for user {user_id}")
            return True
            
        except Exception as e:
            logger.error(f"Error triggering no ranked opportunities recompute for user {user_id}: {e}")
            return False
    

    async def _publish_to_ranker(
        self,
        payload: dict,
        priority: int
    ) -> None:
        """
        Publish recompute message directly to ranker with priority.
        
        Args:
            payload: Rank payload
            priority: Priority level (higher = more important)
        """
        message = RabbitMQMessage(
            body=payload,
            routing_key=RANK_OPPORTUNITY,
            priority=priority
        )
        
        await self.rabbitmq.publish(message)
