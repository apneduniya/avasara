"""
Rank consumer - processes ranking requests from the queue.
"""

import logging
from typing import Any

from shared.schemas.opportunity import OpportunitySchema
from shared.schemas.users_profile import UserProfileSchema
from shared.queues import RankOpportunityPayload, NotificationIntentPayload
from shared.events import NOTIFICATION_INTENT
from infra.rabbitmq import RabbitMQClient, RabbitMQMessage

from app.service.matcher import OpportunityMatcher
from app.service.ranker import OpportunityRanker
from app.repository.opportunity import OpportunityRepository
from app.repository.users_profile import UsersProfileRepository

logger = logging.getLogger(__name__)


class RankConsumer:
    """Consumer for rank.opportunity queue."""
    
    def __init__(self):
        self.rabbitmq = RabbitMQClient()
        self.opportunity_repo = OpportunityRepository()
        self.users_repo = UsersProfileRepository()
        self.matcher = OpportunityMatcher()
        self.ranker = OpportunityRanker()
    
    async def process_message(self, message: dict[str, Any]):
        """Process a ranking request message.
        
        Args:
            message: Raw message from the queue
        """
        try:
            payload = RankOpportunityPayload(**message)
            logger.info(
                f"📥 Processing rank request | "
                f"Opportunity ID: {payload.opportunity_id} | "
                f"Platform: {payload.platform_name}"
            )
            
            # Load opportunity from database
            opportunity = await self.opportunity_repo.get_by_id(payload.opportunity_id)
            if not opportunity:
                logger.error(f"Opportunity {payload.opportunity_id} not found")
                return
            
            logger.info(f"Loaded opportunity: {opportunity.title}")
            
            # Match users to opportunity
            logger.info("🔍 Matching users to opportunity...")
            matched_users_with_skills = await self.matcher.match_opportunity_with_users_and_skills(
                opportunity,
                min_skill_overlap=1,
                rank_by_relevance=True
            )
            
            if not matched_users_with_skills:
                logger.info("No users matched for this opportunity")
                return
            
            logger.info(f"Matched {len(matched_users_with_skills)} users")
            
            # Publish notification intents for each matched user
            notification_count = 0
            for user, matched_skills in matched_users_with_skills:
                try:
                    # Calculate a simple relevance score based on skill overlap
                    relevance_score = len(matched_skills) / max(len(opportunity.key_skills), 1)
                    
                    # Only notify if relevance score is above threshold
                    if relevance_score < 0.3:
                        logger.debug(f"Skipping user {user.user_id} - low relevance score {relevance_score}")
                        continue
                    
                    if opportunity.id is None:
                        logger.error(f"Opportunity ID is None for opportunity: {opportunity.title}")
                        continue
                    
                    # Check location match
                    is_location_match = self._check_location_match(user, opportunity)
                    if not is_location_match:
                        logger.debug(f"Skipping user {user.user_id} - location mismatch")
                        continue

                    # Create notification intent
                    intent = NotificationIntentPayload(
                        user_id=user.user_id,
                        opportunity_id=opportunity.id,
                        relevance_score=min(relevance_score, 1.0),
                        matched_skills=matched_skills,
                        opportunity_type=opportunity.opportunity_type,
                        location_match=is_location_match
                    )
                    
                    # Publish to notification intent queue
                    await self.rabbitmq.publish(
                        RabbitMQMessage(
                            body=intent.model_dump(),
                            routing_key=NOTIFICATION_INTENT
                        )
                    )
                    notification_count += 1
                    logger.debug(f"Published notification intent for user {user.user_id}")
                    
                except Exception as e:
                    logger.error(f"Error publishing notification intent: {e}", exc_info=True)
                    continue
            
            logger.info(
                f"✅ Rank complete | Opportunity: {opportunity.id} | "
                f"Matched users: {len(matched_users_with_skills)} | "
                f"Notification intents: {notification_count}"
            )
            
        except Exception as e:
            logger.error(f"Error processing rank message: {e}", exc_info=True)
            raise
    
    def _check_location_match(self, user: UserProfileSchema, opportunity: OpportunitySchema) -> bool:
        """Check if user location matches opportunity location.
        
        Returns True if:
        - Opportunity is remote
        - User city matches opportunity location (substring match)
        
        Returns False if:
        - User has no city set and opportunity is not remote
        """
        opp_location = (opportunity.location or "").lower().strip()
        
        # Remote opportunities match everyone
        if not opp_location or opp_location == "remote":
            return True
        
        # Build user location from city (and optionally country)
        user_city = (user.city or "").lower().strip() if user.city else ""
        user_country = (user.country or "").lower().strip() if user.country else ""
        
        # If user has no city set, only match remote opportunities
        if not user_city:
            return False
        
        # Build full user location string for matching
        user_location_parts = [user_city]
        if user_country:
            user_location_parts.append(user_country)
        user_location = ", ".join(user_location_parts)
        
        # Simple substring match
        return opp_location in user_location or user_location in opp_location
