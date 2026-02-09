"""
Welcome Match Consumer - Processes initial matches after channel connection.
"""

import logging
import asyncio
from typing import Any, Dict, cast

from shared.queues import WelcomeMatchPayload
from infra.rabbitmq import RabbitMQClient
from app.repository.opportunity import OpportunityRepository
from app.repository.users_profile import UsersProfileRepository
from app.repository.ranking import RankingRepository
from app.formatters.welcome_match import WelcomeMatchFormatter
from app.delivery.dispatcher import DeliveryDispatcher
from shared.schemas.opportunity import OpportunitySchema

logger = logging.getLogger(__name__)

class WelcomeMatchConsumer:
    """Consumer for background.welcome_match queue."""

    def __init__(self):
        self.rabbitmq = RabbitMQClient()
        self.opportunity_repo = OpportunityRepository()
        self.users_repo = UsersProfileRepository()
        self.ranking_repo = RankingRepository()
        self.delivery_dispatcher = DeliveryDispatcher(self.rabbitmq)

    async def process_message(self, message: Dict[str, Any]) -> None:
        """Process a welcome match request."""
        try:
            payload = WelcomeMatchPayload(**message)
            logger.info(f"📥 Processing welcome match for user {payload.user_id}")

            # 1. Get user profile
            user = await self.users_repo.get_by_user_id(payload.user_id)
            if not user:
                logger.warning(f"User {payload.user_id} not found")
                return

            # 2. Get pre-computed rankings (Only if first connection)
            opportunities: list[OpportunitySchema] = []
            if payload.is_first_connection:
                rankings = await self.ranking_repo.get_user_ranked_opportunities(payload.user_id, limit=3)
                
                if rankings:
                    # 3. Fetch opportunity details
                    for r in rankings:
                        opp = await self.opportunity_repo.get_by_id(cast(int, r.opportunity_id))
                        if opp:
                            setattr(opp, '_relevance_score', r.score)
                            opportunities.append(opp)
                else:
                    logger.info(f"No pre-computed rankings found for user {payload.user_id}.")

            # 4. Format and Dispatch
            messages = WelcomeMatchFormatter.get_welcome_sequence(
                user=user, 
                opportunities=opportunities,
                channel_type=payload.channel_type,
                is_first_connection=payload.is_first_connection
            )

            for i, msg_text in enumerate(messages):
                from shared.queues import NotificationIntentPayload
                from shared.constants.timestamp import utc_now
                
                # Safely assign current opportunity context
                # indices: 0=Confirmation, 1=Intro, 2..2+len=Matches, last=Outro [1st msg -> Confirmation, 2nd msg -> Intro, 3rd msg -> Matches, last msg -> Outro]
                current_opp = None
                if opportunities and payload.is_first_connection:
                    # Only messages at indices 2, 3, 4 are specific opportunities
                    if 2 <= i < 2 + len(opportunities):
                        current_opp = opportunities[i - 2]
                
                mock_payload = NotificationIntentPayload(
                    user_id=user.user_id,
                    opportunity_id=cast(int, current_opp.id) if current_opp else 0,
                    relevance_score=getattr(current_opp, '_relevance_score', 0.9) if current_opp else 0.0,
                    matched_skills=user.key_skills or [],
                    opportunity_type=current_opp.opportunity_type if current_opp else "connection_confirmation",
                    location_match=True,
                    timestamp=utc_now()
                )

                # Build tracking parameters for analytics
                tracking_params = {
                    "utm_source": "telegram",
                    "utm_medium": "notification",
                    "utm_campaign": "welcome_match",
                }
                
                if current_opp:
                    score = getattr(current_opp, '_relevance_score', 0.9)
                    tracking_params.update({
                        "opportunity_id": str(current_opp.id or 0),
                        "match_score": str(int(score * 100))
                    })
                
                if user.opportunity_delivery_channel and user.opportunity_delivery_channel.telegram_username:
                    tracking_params["telegram_username"] = user.opportunity_delivery_channel.telegram_username

                await self.delivery_dispatcher.dispatch(
                    user=user,
                    opportunity=current_opp,
                    message_text=msg_text,
                    payload=mock_payload,
                    tracking_params=tracking_params
                )
                
                if i < len(messages) - 1:
                    await asyncio.sleep(0.8)

            logger.info(f"✅ Welcome sequence dispatched for user {payload.user_id}")

        except Exception as e:
            logger.error(f"Error processing welcome match: {e}", exc_info=True)
            raise
