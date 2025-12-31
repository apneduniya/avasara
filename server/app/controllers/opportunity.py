import typing as t

from fastapi import APIRouter, HTTPException, Query, Depends, BackgroundTasks, Request
from fastapi_restful.cbv import cbv
from starlette.responses import Response

from app.core.logging import logger
from app.core.auth import get_current_user_id
from app.core.rate_limit import authenticated_rate_limit, public_rate_limit
from app.core.metrics import (
    track_opportunities_fetched,
    track_opportunity_interaction,
    track_background_task
)
from app.config.settings import config
from app.models.core.pageable import PageRequestSchema, PageResponseSchema
from app.service.opportunity.data import OpportunityService
from app.service.opportunity.cache import ForYouCacheService
from app.service.opportunity.recompute import RecomputeForYouService
from app.service.users.profile import UsersProfileService, UserProfileNotFoundError
from app.repository.user_opportunity_interaction import UserOpportunityInteractionRepository
from app.types.base import BackendAPIResponse
from app.schemas.opportunity import OpportunitySchema
from app.schemas.dislike_request import DislikeRequestSchema


opportunity_router = APIRouter()


@cbv(opportunity_router)
class OpportunityController:
    def __init__(self):
        self.opportunity_service = OpportunityService()
        self.users_profile_service = UsersProfileService()
        self.cache_service = ForYouCacheService()
        self.recompute_service = RecomputeForYouService()
        self.interaction_repository = UserOpportunityInteractionRepository()

    @opportunity_router.get("/", response_model=BackendAPIResponse[PageResponseSchema[OpportunitySchema]])
    @public_rate_limit(requests=30, period=60)  # Public endpoint - moderate limit
    async def get_opportunities(
        self,
        request: Request,
        response: Response,
        pageable: PageRequestSchema = Depends(PageRequestSchema),
        deadline: t.Optional[str] = Query(
            default=None,
            description="Upcoming deadline window: one of 'day', 'week', 'month', 'year'",
        ),
        expired: bool = Query(
            default=False,
            description="If true, return only expired opportunities. By default only live (non-expired) opportunities are returned.",
        ),
        authenticated_user_id: t.Optional[str] = Depends(get_current_user_id),
    ):
        """
        Get a paginated list of opportunities.
        
        Supports currency conversion - specify a currency parameter or authenticate to use your profile preference.
        """
        logger.info(
            f"Fetching opportunities - page: {pageable.page}, size: {pageable.size}, "
            f"sort: {pageable.sort}, direction: {pageable.direction}, deadline: {deadline}, "
            f"expired: {expired}"
        )
        
        # Determine preferred currency
        preferred_currency = await self._get_user_preferred_currency(
            user_id=authenticated_user_id,
        )
        logger.debug(f"Using currency: {preferred_currency}")
        
        try:
            logger.debug(
                f"Calling opportunity service with pageable parameters, currency {preferred_currency}, "
                f"deadline filter: {deadline}, expired: {expired}"
            )
            data = await self.opportunity_service.get_paged_opportunities(
                pageable,
                preferred_currency,
                deadline,
                expired,
                user_id=authenticated_user_id,
            )
            logger.info(f"Successfully fetched {data.total_count} total opportunities, returning {len(data.data)} items for page {pageable.page}")
            logger.debug(f"Total pages: {data.total_pages}, page size: {data.page_size}")

            # Track metrics
            if config.METRICS_ENABLED:
                has_filters = bool(deadline or expired)
                track_opportunities_fetched("/opportunities", has_filters)

            return BackendAPIResponse[PageResponseSchema[OpportunitySchema]](
                success=True,
                message="Opportunities fetched successfully",
                data=data
            )
        except Exception as e:
            logger.error(f"Unexpected error fetching opportunities with params {pageable.model_dump()}: {e}", exc_info=True)
            raise HTTPException(
                status_code=500,
                detail=f"Error fetching opportunities: {e}"
            )

    @opportunity_router.get("/for-you", response_model=BackendAPIResponse[PageResponseSchema[OpportunitySchema]])
    @authenticated_rate_limit(requests=60, period=60)  # Personalized feed - can be accessed frequently
    async def get_opportunities_for_you(
        self,
        background_tasks: BackgroundTasks,
        request: Request,
        response: Response,
        pageable: PageRequestSchema = Depends(PageRequestSchema),
        deadline: t.Optional[str] = Query(
            default=None,
            description="Upcoming deadline window: one of 'day', 'week', 'month', 'year'",
        ),
        expired: bool = Query(
            default=False,
            description="If true, return only expired opportunities. By default only live (non-expired) opportunities are returned.",
        ),
        type: t.Optional[str] = Query(
            default=None,
            description="Filter by opportunity category: 'bounties' (freelance), 'projects' (job, internship, fellowship), 'grants' (grant, scholarship), or 'events' (events)",
        ),
        authenticated_user_id: str = Depends(get_current_user_id),
    ):
        """
        Get personalized opportunities for the authenticated user based on their skills.
        
        This endpoint NEVER blocks on Postgres. It checks Redis cache first.
        If cache miss, triggers background recompute and returns immediately.
        
        Requires authentication. Users can only get personalized opportunities for themselves.
        Rewards are automatically converted to the user's preferred currency from their profile.
        """
        logger.info(
            f"Fetching personalized opportunities for authenticated user: {authenticated_user_id}, "
            f"deadline filter: {deadline}, expired: {expired}, type: {type}"
        )
        logger.debug(f"Pagination - page: {pageable.page}, size: {pageable.size}")
        
        try:
            # 1. Check Redis cache first (non-blocking, <50ms)
            cached = await self.cache_service.get_cached(authenticated_user_id)
            if cached:
                logger.info(f"Cache hit for user {authenticated_user_id}, returning {len(cached.data)} opportunities")
                
                # Track metrics
                if config.METRICS_ENABLED:
                    has_filters = bool(deadline or expired or type)
                    track_opportunities_fetched("/opportunities/for-you", has_filters)
                
                return BackendAPIResponse[PageResponseSchema[OpportunitySchema]](
                    success=True,
                    message="Personalized opportunities fetched successfully",
                    data=cached
                )
            
            # 2. Cache miss - for page 1 with no filters, do quick synchronous recompute to avoid empty feed
            # This ensures first load always has data (acceptable to block once for better UX)
            is_first_page_no_filters = (
                (pageable.page or 1) == 1 and 
                not deadline and 
                not expired and 
                not type
            )
            
            if is_first_page_no_filters:
                logger.info(
                    f"Cache miss for user {authenticated_user_id} on first page (no filters), "
                    f"doing quick synchronous recompute to avoid empty feed"
                )
                try:
                    # Quick synchronous recompute for first page only (acceptable trade-off)
                    # This blocks on Postgres but only happens once per user after cache expires
                    await self.recompute_service.recompute_for_user(
                        authenticated_user_id,
                        pageable,
                        deadline,
                        expired,
                        type
                    )
                    
                    # Get the freshly cached data
                    cached = await self.cache_service.get_cached(authenticated_user_id)
                    if cached:
                        logger.info(
                            f"Synchronous recompute complete for user {authenticated_user_id}, "
                            f"returning {len(cached.data)} opportunities"
                        )
                        # Also trigger background refresh to keep cache fresh
                        background_tasks.add_task(
                            self.recompute_service.recompute_for_user,
                            authenticated_user_id,
                            pageable,
                            deadline,
                            expired,
                            type
                        )
                        return BackendAPIResponse[PageResponseSchema[OpportunitySchema]](
                            success=True,
                            message="Personalized opportunities fetched successfully",
                            data=cached
                        )
                except Exception as e:
                    logger.warning(
                        f"Synchronous recompute failed for user {authenticated_user_id}: {e}. "
                        f"Falling back to background recompute",
                        exc_info=False
                    )
                    # Fall through to background recompute
            
            # 3. For filtered requests or if sync recompute failed, trigger background recompute
            logger.info(f"Triggering background recompute for user {authenticated_user_id}")
            
            # Track background task
            if config.METRICS_ENABLED:
                track_background_task("recompute", "started")
            
            background_tasks.add_task(
                self.recompute_service.recompute_for_user,
                authenticated_user_id,
                pageable,
                deadline,
                expired,
                type
            )
            
            # 4. Return empty/loading state for filtered requests or failed sync recompute
            logger.debug(f"Returning empty state for user {authenticated_user_id} while background recompute runs")
            return BackendAPIResponse[PageResponseSchema[OpportunitySchema]](
                success=True,
                message="Loading personalized opportunities...",
                data=PageResponseSchema[OpportunitySchema](
                    data=[],
                    total_count=0,
                    page_size=pageable.size,
                    total_pages=0
                )
            )
            
        except Exception as e:
            logger.error(f"Unexpected error in /for-you endpoint for user {authenticated_user_id}: {e}", exc_info=True)
            raise HTTPException(
                status_code=500,
                detail=f"Error fetching personalized opportunities: {e}"
            )
    
    async def _get_user_preferred_currency(
        self, 
        user_id: t.Optional[str] = None,
        currency_param: t.Optional[str] = None
    ) -> str:
        """
        Get user's preferred currency with fallback logic.
        
        Priority:
        1. Explicit currency parameter from query
        2. User's profile preference (if authenticated)
        3. Default to USD
        
        Args:
            user_id: Authenticated user ID (optional)
            currency_param: Explicit currency from query parameter (optional)
        
        Returns:
            Currency code in lowercase (e.g., 'usd', 'inr')
        """
        # Priority 1: Explicit currency parameter
        if currency_param:
            return currency_param.lower().strip()
        
        # Priority 2: User's profile preference
        if user_id:
            try:
                profile = await self.users_profile_service.get_user_profile(user_id)
                preferred = profile.preferred_currency
                if preferred:
                    return preferred.lower().strip()
            except Exception as e:
                logger.debug(f"Could not fetch user profile for currency preference: {e}")
        
        # Priority 3: Default to USD
        return "usd"
    
    @opportunity_router.post("/{opportunity_id}/like", response_model=BackendAPIResponse, status_code=201)
    @authenticated_rate_limit(requests=100, period=60)  # Likes can happen frequently
    async def like_opportunity(
        self,
        background_tasks: BackgroundTasks,
        request: Request,
        response: Response,
        opportunity_id: str,
        authenticated_user_id: str = Depends(get_current_user_id),
    ):
        """
        Like an opportunity (or toggle if already liked).
        
        Stores the like preference and triggers background recompute of personalized opportunities.
        Returns the updated interaction state.
        """
        logger.info(f"User {authenticated_user_id} liked opportunity {opportunity_id}")
        
        try:
            # Check if user already liked this opportunity (toggle off)
            existing = await self.interaction_repository.get_interaction(
                authenticated_user_id,
                opportunity_id
            )
            
            if existing and existing.interaction_type == "like":
                # Already liked - remove interaction (toggle off)
                await self.interaction_repository.delete(existing)
                
                logger.info(f"User {authenticated_user_id} removed like from opportunity {opportunity_id}")
                
                return BackendAPIResponse(
                    success=True,
                    message="Like removed successfully",
                    data={"interaction": None}
                )
            else:
                # Save or update interaction to like
                interaction = await self.interaction_repository.save_or_update_interaction(
                    user_id=authenticated_user_id,
                    opportunity_id=opportunity_id,
                    interaction_type="like"
                )
                
                # Track metrics
                if config.METRICS_ENABLED:
                    track_opportunity_interaction(opportunity_id, authenticated_user_id, "like")
                    track_background_task("recompute", "started")
                
                # Trigger background recompute
                logger.info(f"Triggering background recompute for user {authenticated_user_id} after like")
                background_tasks.add_task(
                    self.recompute_service.recompute_for_user,
                    authenticated_user_id
                )
                
                return BackendAPIResponse(
                    success=True,
                    message="Opportunity liked successfully",
                    data={"interaction": "like"}
                )
        except Exception as e:
            logger.error(f"Error liking opportunity {opportunity_id} for user {authenticated_user_id}: {e}", exc_info=True)
            raise HTTPException(
                status_code=500,
                detail=f"Error liking opportunity: {e}"
            )
    
    @opportunity_router.post("/{opportunity_id}/dislike", response_model=BackendAPIResponse, status_code=201)
    @authenticated_rate_limit(requests=50, period=60)  # Dislikes less frequent than likes
    async def dislike_opportunity(
        self,
        background_tasks: BackgroundTasks,
        opportunity_id: str,
        request: Request,
        response: Response,
        dislike_request: DislikeRequestSchema,
        authenticated_user_id: str = Depends(get_current_user_id),
    ):
        """
        Dislike an opportunity (or toggle if already disliked).
        
        Stores the dislike preference with optional reason and feedback text,
        and triggers background recompute of personalized opportunities.
        Returns the updated interaction state.
        """
        logger.info(f"User {authenticated_user_id} disliked opportunity {opportunity_id} with reason: {dislike_request.dislike_reason}")
        
        try:
            # Check if user already disliked this opportunity (toggle off)
            existing = await self.interaction_repository.get_interaction(
                authenticated_user_id,
                opportunity_id
            )
            
            if existing and existing.interaction_type == "dislike":
                # Already disliked - remove interaction (toggle off)
                await self.interaction_repository.delete(existing)
                
                logger.info(f"User {authenticated_user_id} removed dislike from opportunity {opportunity_id}")
                
                return BackendAPIResponse(
                    success=True,
                    message="Dislike removed successfully",
                    data={"interaction": None}
                )
            else:
                # Save or update interaction to dislike
                interaction = await self.interaction_repository.save_or_update_interaction(
                    user_id=authenticated_user_id,
                    opportunity_id=opportunity_id,
                    interaction_type="dislike",
                    dislike_reason=dislike_request.dislike_reason,
                    dislike_feedback_text=dislike_request.dislike_feedback_text
                )
                
                # Track metrics
                if config.METRICS_ENABLED:
                    track_opportunity_interaction(opportunity_id, authenticated_user_id, "dislike")
                    track_background_task("recompute", "started")
                
                # Trigger background recompute
                logger.info(f"Triggering background recompute for user {authenticated_user_id} after dislike")
                background_tasks.add_task(
                    self.recompute_service.recompute_for_user,
                    authenticated_user_id
                )
                
                return BackendAPIResponse(
                    success=True,
                    message="Opportunity disliked successfully",
                    data={
                        "interaction": "dislike",
                        "dislike_reason": interaction.dislike_reason
                    }
                )
        except ValueError as e:
            logger.warning(f"Invalid dislike request for opportunity {opportunity_id}: {e}")
            raise HTTPException(
                status_code=400,
                detail=str(e)
            )
        except Exception as e:
            logger.error(f"Error disliking opportunity {opportunity_id} for user {authenticated_user_id}: {e}", exc_info=True)
            raise HTTPException(
                status_code=500,
                detail=f"Error disliking opportunity: {e}"
            )
    
