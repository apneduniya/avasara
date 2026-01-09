import logging
from typing import Dict, Any

from matcher import OpportunityMatcher
from ranker import OpportunityRanker
from repository.opportunity import OpportunityRepository
from repository.users_profile import UsersProfileRepository
from shared.queues import RankOpportunityPayload, NotificationIntentPayload
from shared.events import NOTIFICATION_INTENT
from infra.rabbitmq import RabbitMQClient

logger = logging.getLogger(__name__)


class RankConsumer:
    """Consumer for rank.opportunity queue"""
    
    def __init__(self):
        self.rabbitmq = RabbitMQClient()
        self.opportunity_repo = OpportunityRepository()
        self.users_repo = UsersProfileRepository()
        self.matcher = OpportunityMatcher()
        self.ranker = OpportunityRanker()
    
    async def process_message(self, message: Dict[str, Any]):
        """Process rank message"""
        try:
            payload = RankOpportunityPayload(**message)
            logger.info(f"Processing rank request for opportunity {payload.opportunity_id}")
            
            # Load opportunity from database
            opportunity = await self.opportunity_repo.get_opportunity_by_id(payload.opportunity_id)
            if not opportunity:
                logger.error(f"Opportunity {payload.opportunity_id} not found")
                return
            
            logger.info(f"Loaded opportunity: {opportunity.title}")
            
            # Match users to opportunity
            logger.info("Matching users to opportunity...")
            matched_users = await self.matcher.match_users_to_opportunity(opportunity)
            
            if not matched_users:
                logger.info("No users matched for this opportunity")
                return
            
            logger.info(f"Matched {len(matched_users)} users")
            
            # Rank matched users
            logger.info("Ranking matched users...")
            ranked_users = await self.ranker.rank_opportunities(
                opportunities=[opportunity],
                users=matched_users
            )
            
            # Publish notification intents for each matched user
            notification_count = 0
            for user_ranking in ranked_users:
                try:
                    # Only notify if relevance score is above threshold
                    if user_ranking.relevance_score < 0.5:
                        logger.debug(f"Skipping user {user_ranking.user_id} - low relevance score")
                        continue
                    
                    # Create notification intent
                    intent = NotificationIntentPayload(
                        user_id=user_ranking.user_id,
                        opportunity_id=opportunity.id,
                        relevance_score=user_ranking.relevance_score,
                        matched_skills=user_ranking.matched_skills,
                        opportunity_type=opportunity.opportunity_type,
                        location_match=user_ranking.location_match
                    )
                    
                    # Publish to notification intent queue
                    await self.rabbitmq.publish(
                        routing_key=NOTIFICATION_INTENT,
                        body=intent.model_dump()
                    )
                    notification_count += 1
                    logger.debug(f"Published notification intent for user {user_ranking.user_id}")
                    
                except Exception as e:
                    logger.error(f"Error publishing notification intent: {e}", exc_info=True)
                    continue
            
            logger.info(
                f"✅ Rank complete: {notification_count} notification intents published "
                f"for opportunity {opportunity.id}"
            )
            
        except Exception as e:
            logger.error(f"Error processing rank message: {e}", exc_info=True)
            raise
