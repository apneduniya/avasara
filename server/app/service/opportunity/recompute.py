"""
Background recompute service for /for-you endpoint.

Handles asynchronous computation and caching of personalized opportunities.
"""

from typing import Optional

from app.service.opportunity.data import OpportunityService
from app.service.opportunity.cache import ForYouCacheService
from app.service.users.profile import UsersProfileService, UserProfileNotFoundError
from app.models.core.pageable import PageRequestSchema
from app.core.logging import logger


class RecomputeForYouService:
    """
    Service for recomputing and caching personalized opportunities.
    
    This service runs asynchronously in the background to:
    1. Fetch user profile from Postgres
    2. Get opportunities matching user skills
    3. Apply ranking algorithm
    4. Convert currencies
    5. Store full response in Redis cache
    """
    
    def __init__(self):
        self.opportunity_service = OpportunityService()
        self.users_profile_service = UsersProfileService()
        self.cache_service = ForYouCacheService()
    
    async def recompute_for_user(
        self,
        user_id: str,
        pageable: Optional[PageRequestSchema] = None,
        deadline: Optional[str] = None,
        expired: bool = False,
        type_category: Optional[str] = None
    ) -> None:
        """
        Recompute and cache personalized opportunities for a user.
        
        This method runs asynchronously and should not block the request.
        
        Args:
            user_id: User ID to recompute for
            pageable: Pagination parameters (defaults to page 1, size 25)
            deadline: Optional deadline filter
            expired: Whether to include expired opportunities
            type_category: Optional category filter
        """
        logger.info(f"Starting background recompute for user: {user_id}")
        
        try:
            # Default pagination if not provided
            if pageable is None:
                pageable = PageRequestSchema(page=1, size=25, sort='created_at', direction='DESC')
            
            # 1. Fetch user profile from Postgres
            try:
                user_profile = await self.users_profile_service.get_user_profile(user_id)
                user_skills = user_profile.key_skills
                preferred_currency = (user_profile.preferred_currency or "USD").lower()
            except UserProfileNotFoundError:
                logger.warning(f"User profile not found for {user_id}, skipping recompute")
                return
            except Exception as e:
                logger.error(f"Error fetching user profile for {user_id}: {e}", exc_info=True)
                return
            
            if not user_skills:
                logger.warning(f"No skills found for user {user_id}, caching empty result")
                from app.models.core.pageable import PageResponseSchema
                from app.schemas.opportunity import OpportunitySchema
                empty_result = PageResponseSchema[OpportunitySchema](
                    data=[],
                    total_count=0,
                    page_size=pageable.size,
                    total_pages=0
                )
                await self.cache_service.set_cached(user_id, empty_result)
                return
            
            # 2. Get opportunities matching user skills (from Postgres)
            # 3. Apply ranking algorithm
            # 4. Convert currencies
            # All handled by OpportunityService.get_opportunities_for_user
            data = await self.opportunity_service.get_opportunities_for_user(
                user_skills,
                pageable,
                preferred_currency,
                deadline,
                expired,
                type_category,
                user_id=user_id,
            )
            
            # 5. Store full response in Redis cache
            await self.cache_service.set_cached(user_id, data)
            
            logger.info(
                f"Background recompute complete for user {user_id}: "
                f"{len(data.data)} opportunities cached"
            )
            
        except Exception as e:
            logger.error(
                f"Error during background recompute for user {user_id}: {e}",
                exc_info=True
            )
            # Don't raise - this is a background task, errors should be logged but not crash

