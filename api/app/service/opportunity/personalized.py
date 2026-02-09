"""
Personalized opportunity service for /for-you endpoint.
"""

import logging
from typing import List, Optional, Literal

from shared.schemas.opportunity import OpportunitySchema
from shared.models.core.pageable import PageRequestSchema, PageResponseSchema
from app.service.opportunity.ranking_read import RankingReadService
from app.service.opportunity.filter.deadline import get_deadline_range
from app.service.opportunity.filter.type import get_opportunity_types_for_category
from app.service.core.queue_publisher import QueuePublisher
from app.service.opportunity.data import OpportunityService
from app.service.users.profile import UsersProfileService, UserProfileNotFoundError
from infra.config import config
from shared.constants.timestamp import utc_now
from sqlalchemy.ext.asyncio import AsyncSession
from fastapi import BackgroundTasks

logger = logging.getLogger(__name__)


class PersonalizedOpportunityService:
    """Service for handling personalized opportunity retrieval."""
    
    def __init__(self):
        self.ranking_service = RankingReadService()
        self.queue_publisher = QueuePublisher()
        self.opportunity_service = OpportunityService()
        self.users_profile_service = UsersProfileService()
    
    async def get_for_user(
        self,
        user_id: str,
        pageable: PageRequestSchema,
        background_tasks: BackgroundTasks,
        deadline: Literal['day', 'week', 'month', 'year'] | None = None,
        expired: bool = False,
        type_category: str | None = None,
        session: AsyncSession | None = None
    ) -> PageResponseSchema[OpportunitySchema]:
        """
        Get personalized opportunities for a user.

        Args:
            user_id: User ID
            pageable: Pagination parameters
            deadline: Deadline filter ('day', 'week', 'month', 'year')
            expired: Show expired opportunities
            type_category: Opportunity type filter  
            session: Database session

        Returns:
            Paginated personalized opportunities
        """
        try:
            # Get precomputed ranking
            ranked_opportunities = await self.ranking_service.get_user_ranked_opportunities(
                user_id=user_id,
                limit=config.FOR_YOU_RANKING_LIMIT,
                session=session
            )

            # Recompute if no ranking found
            if not ranked_opportunities:
                logger.info(f"No precomputed ranking found or empty for user {user_id}. Triggering recompute.")

                # Trigger background recompute
                background_tasks.add_task(
                    self.queue_publisher.publish_recompute_job,
                    user_id=user_id,
                    reason="no_ranked_opportunities"
                )
                return self._empty_response(pageable)
            
            logger.info(f"Retrieved {len(ranked_opportunities)} ranked opportunities for user {user_id}")

            # Apply filters
            filtered_opportunities = self._apply_filters(
                [opp for opp in ranked_opportunities if opp is not None],
                deadline,
                expired,
                type_category
            )

            # Optimized: Apply pagination BEFORE expensive currency conversion
            page_response = self._paginate_opportunities(filtered_opportunities, pageable)

            # Get user's preferred currency and convert opportunity rewards
            user_profile = await self.users_profile_service.get_user_profile(user_id, session=session)
            effective_currency = await self.opportunity_service._get_effective_currency(
                user_id, user_profile.preferred_currency, session
            )

            # Convert only the items on the current page
            page_response.data = await self.opportunity_service._convert_and_format_opportunities(
                page_response.data, effective_currency
            )

            # Populate interaction status
            await self.opportunity_service._populate_user_interactions(
                page_response.data, user_id, session
            )

            return page_response
            
        except UserProfileNotFoundError:
            raise

        except Exception as e:
            logger.error(f"Error getting personalized opportunities for user {user_id}: {e}", exc_info=True)
            raise
    
    def _apply_filters(
        self,
        opportunities: List[OpportunitySchema],
        deadline: Literal['day', 'week', 'month', 'year'] | None,
        expired: bool,
        type_category: str | None
    ) -> List[OpportunitySchema]:
        """Apply filtering logic to opportunities."""
        filtered = opportunities
        
        # Filter by deadline window
        if deadline:
            deadline_range = get_deadline_range(deadline)
            if deadline_range:
                _, end_dt = deadline_range
                filtered = [
                    opp for opp in filtered 
                    if opp.deadline and opp.deadline <= end_dt
                ]
        
        # Filter by opportunity type
        if type_category:
            allowed_types = get_opportunity_types_for_category(type_category)
            if allowed_types:
                filtered = [
                    opp for opp in filtered 
                    if opp.opportunity_type in allowed_types
                ]
        
        # Filter by expired status
        now = utc_now()
        if expired:
            filtered = [
                opp for opp in filtered 
                if opp.deadline and opp.deadline < now
            ]
        else:
            filtered = [
                opp for opp in filtered 
                if not opp.deadline or opp.deadline >= now
            ]
        
        return filtered
    
    def _paginate_opportunities(
        self,
        opportunities: List[OpportunitySchema],
        pageable: PageRequestSchema
    ) -> PageResponseSchema[OpportunitySchema]:
        """Apply pagination to opportunities."""
        total_count = len(opportunities)
        page_size = pageable.size or 25
        page = pageable.page or 1
        total_pages = (total_count + page_size - 1) // page_size if total_count > 0 else 0
        
        # Slice for requested page
        start_idx = (page - 1) * page_size
        end_idx = start_idx + page_size
        paged_data = opportunities[start_idx:end_idx]
        
        return PageResponseSchema[OpportunitySchema](
            data=paged_data,
            total_count=total_count,
            page_size=page_size,
            total_pages=total_pages
        )
    
    def _empty_response(self, pageable: PageRequestSchema) -> PageResponseSchema[OpportunitySchema]:
        """Return empty response."""
        return PageResponseSchema[OpportunitySchema](
            data=[],
            total_count=0,
            page_size=pageable.size or 25,
            total_pages=0
        )
