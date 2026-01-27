"""
Rank consumer - processes ranking requests from the queue.
"""

import logging
from typing import Any

from shared.queues import RankOpportunityPayload, NotificationIntentPayload, RecomputeForUserPayload
from shared.schemas.opportunity import OpportunitySchema
from shared.events import NOTIFICATION_INTENT
from infra.rabbitmq import RabbitMQClient, RabbitMQMessage

from app.service.ranking import RankingService
from app.service.matcher import OpportunityMatcher
from app.repository.opportunity import OpportunityRepository
from infra.config import config

logger = logging.getLogger(__name__)


class RankConsumer:
    """Consumer for rank.opportunity queue."""
    
    def __init__(self):
        self.rabbitmq = RabbitMQClient()
        self.ranking_service = RankingService()
        self.matcher = OpportunityMatcher()
        self.opportunity_repo = OpportunityRepository()
    
    async def process_message(self, message: dict[str, Any]):
        """Process a ranking request message.
        
        Args:
            message: Raw message from the queue
        """
        try:
            # Check if this is a user-specific recompute request
            if message.get("recompute_type") == "user_specific":
                await self._process_user_recompute(message)
            else:
                # Standard opportunity ranking request
                await self._process_opportunity_ranking(message)
            
        except Exception as e:
            logger.error(f"Error processing rank message: {e}", exc_info=True)
            raise
    
    async def _process_user_recompute(self, message: dict[str, Any]):
        """Process user-specific ranking recompute request."""
        payload = RecomputeForUserPayload(**message)
        logger.info(f"📥 Processing user recompute | User ID: {payload.user_id} | Reason: {payload.reason}")
        
        success = await self.ranking_service.compute_and_persist_user_ranking(
            user_id=payload.user_id,
            reason=payload.reason
        )
        
        if success:
            logger.info(f"✅ User recompute complete | User: {payload.user_id}")
        else:
            logger.warning(f"⚠️ User recompute skipped (no skills) | User: {payload.user_id}")
    
    async def _process_opportunity_ranking(self, message: dict[str, Any]):
        """Process opportunity-specific ranking request."""
        payload = RankOpportunityPayload(**message)
        logger.info(
            f"📥 Processing rank request | "
            f"Opportunity ID: {payload.opportunity_id} | "
            f"Platform: {payload.platform_name}"
        )
        
        # Compute rankings for all users who match this opportunity
        updated_count = await self.ranking_service.compute_ranking_for_opportunity(
            opportunity_id=payload.opportunity_id,
            platform_name=payload.platform_name
        )
        
        logger.info(
            f"✅ Rank complete | Opportunity: {payload.opportunity_id} | "
            f"Updated rankings for {updated_count} users"
        )
        
        # Emit notification intents for matched users
        await self._emit_notification_intents(payload.opportunity_id, payload.platform_name)
    
    async def _emit_notification_intents(self, opportunity_id: int, platform_name: str):
        """Emit notification intents for users who match the opportunity."""
        try:
            # Load opportunity and convert to schema
            orm_opportunity = await self.opportunity_repo.get_by_id(opportunity_id)
            if not orm_opportunity:
                logger.error(f"Opportunity {opportunity_id} not found for notifications")
                return
            
            opportunity = OpportunitySchema.from_orm_entity(orm_opportunity)
            
            # Find users who match this opportunity (now includes scores and location filtering)
            matched_users = await self.matcher.match_opportunity_with_users_and_skills(
                opportunity,
                min_skill_overlap=1,
                rank_by_relevance=True
            )

            if not matched_users:
                logger.info(f"No users matched opportunity {opportunity_id} for notifications")
                return

            # Emit notification intent for each matched user
            notification_count = 0
            filtered_out_count = 0

            for user, matched_skills, match_score in matched_users:
                try:
                    # Use the enhanced match score from the matcher (already includes location check)
                    relevance_score = match_score

                    # Configurable threshold for notification relevance
                    threshold = config.NOTIFICATION_RELEVANCE_THRESHOLD
                    if relevance_score < threshold:
                        opp_skills = opportunity.key_skills or []
                        if not isinstance(opp_skills, list):
                            opp_skills = []
                        logger.debug(
                            f"User {user.user_id} filtered out: score {relevance_score:.3f} < {threshold} "
                            f"(matched {len(matched_skills)}/{len(opp_skills)} skills)"
                        )
                        filtered_out_count += 1
                        continue

                    # Create notification intent with enhanced data
                    intent = NotificationIntentPayload(
                        user_id=user.user_id,
                        opportunity_id=opportunity_id,
                        relevance_score=min(relevance_score, 1.0),
                        matched_skills=matched_skills,
                        opportunity_type=opportunity.opportunity_type or "" if isinstance(opportunity.opportunity_type, str) else "",
                        location_match=True  # Already verified by matcher
                    )

                    # Publish notification intent
                    await self.rabbitmq.publish(
                        RabbitMQMessage(
                            body=intent.model_dump(),
                            routing_key=NOTIFICATION_INTENT
                        )
                    )
                    notification_count += 1

                    logger.debug(
                        f"Emitted notification for user {user.user_id}: "
                        f"score {relevance_score:.3f}, matched skills: {matched_skills}"
                    )

                except Exception as e:
                    logger.error(f"Error emitting notification intent for user {user.user_id}: {e}")
                    continue

            logger.info(
                f"📤 Emitted {notification_count} notification intents for opportunity {opportunity_id} "
                f"({filtered_out_count} users filtered out by threshold)"
            )

        except Exception as e:
            logger.error(f"Error emitting notification intents for opportunity {opportunity_id}: {e}")
            # Don't raise - notification failure shouldn't break ranking
