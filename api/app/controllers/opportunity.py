from shared.models.core.pageable import PageResponseSchema
from typing import cast, Literal, List

from fastapi import APIRouter, HTTPException, Query, Depends, BackgroundTasks, Request
from fastapi_restful.cbv import cbv
from starlette.responses import Response

from sqlalchemy.ext.asyncio import AsyncSession
from infra.postgres import get_db
from app.core.logging import logger
from app.core.auth import get_current_user_id, get_optional_user_id
from app.core.rate_limit import authenticated_rate_limit, public_rate_limit, dynamic_rate_limit
from app.core.cache import cached, invalidate_cache
from app.core.metrics import (
    track_opportunities_fetched,
    track_opportunity_interaction,
)
from infra.config import config
from shared.models.core.pageable import PageRequestSchema, PageResponseSchema
from app.service.opportunity.data import OpportunityService
from app.service.opportunity.personalized import PersonalizedOpportunityService
from app.service.users.profile import UsersProfileService
from app.service.core.queue_publisher import QueuePublisher
from app.service.user_interaction import UserInteractionService
from app.type_defs.base import BackendAPIResponse
from shared.schemas.dislike_request import DislikeRequestSchema
from shared.utils.opportunity_link import get_custom_opportunity_link
from app.schema.opportunity import PublicOpportunityResponse, SingleOpportunityResponse
from app.service.monitoring.pulse import APIMonitor


opportunity_router = APIRouter()


@cbv(opportunity_router)
class OpportunityController:
    def __init__(self):
        self.opportunity_service = OpportunityService()
        self.personalized_service = PersonalizedOpportunityService()
        self.users_profile_service = UsersProfileService()
        self.interaction_service = UserInteractionService()
        self.queue_publisher = QueuePublisher()

    @opportunity_router.get("/", response_model=BackendAPIResponse[PageResponseSchema[PublicOpportunityResponse]])
    @public_rate_limit(requests=30, period=60)
    @cached(key_prefix="opportunities", skip_if_empty=True)
    async def get_opportunities(
        self,
        request: Request,
        response: Response,
        pageable: PageRequestSchema = Depends(PageRequestSchema),
        deadline: Literal['day', 'week', 'month', 'year'] | None = Query(
            default=None,
            description="Upcoming deadline window: one of 'day', 'week', 'month', 'year'",
        ),
        expired: bool = Query(
            default=False,
            description="If true, return only expired opportunities. By default only live (non-expired) opportunities are returned.",
        ),
        type: str | None = Query(
            default=None,
            description="Filter by opportunity category: 'bounties' (freelance), 'projects' (job, internship, fellowship), 'grants' (grant, scholarship), or 'events' (events)",
        ),
        currency: str | None = Query(
            default=None,
            description="Target currency for reward conversion (e.g., 'USD', 'INR')"
        ),
        authenticated_user_id: str | None = Depends(get_optional_user_id),
        db: AsyncSession = Depends(get_db)
    ):
        """
        Get a paginated list of opportunities. Its a public endpoint.
        """
        # Defensive: Don't cache deep pages to prevent Redis bloat
        if pageable.page and pageable.page > 3:
            request.state.skip_cache = True

        try:
            # Let the service handle currency preference and parallel data fetching
            data = await self.opportunity_service.get_paged_opportunities(
                pageable=pageable,
                preferred_currency=currency,
                deadline=deadline,
                expired=expired,
                type_category=type,
                user_id=authenticated_user_id,
                session=db
            )

            # Track metrics
            if config.METRICS_ENABLED:
                track_opportunities_fetched("/opportunities", bool(deadline or expired or type))

            data_schema: list[PublicOpportunityResponse] = []
            for opp in data.data:
                # Calculate the custom view link
                view_link = get_custom_opportunity_link(
                    opportunity_id=cast(int, opp.id),
                    title=cast(str, opp.title),
                    slug=cast(str, opp.slug) or ""
                )

                # Create a dictionary and add view_link before validation
                opp_data = opp.model_dump()
                opp_data["view_link"] = view_link

                # Validate as PublicOpportunityResponse
                data_schema.append(PublicOpportunityResponse.model_validate(opp_data))

            return BackendAPIResponse(
                success=True,
                message="Opportunities fetched successfully",
                data=PageResponseSchema[PublicOpportunityResponse](
                    data=data_schema,
                    total_count=data.total_count,
                    page_size=data.page_size,
                    total_pages=data.total_pages
                )
            )
        except Exception as e:
            logger.error(f"Error in get_opportunities: {e}", exc_info=True)
            raise HTTPException(status_code=500, detail="Internal server error")

    @opportunity_router.get("/for-you", response_model=BackendAPIResponse[PageResponseSchema[PublicOpportunityResponse]])
    @cached(ttl=config.REDIS_FOR_YOU_TTL, key_prefix="opportunities:for-you", skip_if_empty=True)
    @authenticated_rate_limit(requests=60, period=60)  # Personalized feed - can be accessed frequently
    async def get_opportunities_for_you(
        self,
        background_tasks: BackgroundTasks,
        request: Request,
        response: Response,
        pageable: PageRequestSchema = Depends(PageRequestSchema),
        deadline: Literal['day', 'week', 'month', 'year'] | None = Query(
            default=None,
            description="Upcoming deadline window: one of 'day', 'week', 'month', 'year'",
        ),
        expired: bool = Query(
            default=False,
            description="If true, return only expired opportunities. By default only live (non-expired) opportunities are returned.",
        ),
        type: str | None = Query(
            default=None,
            description="Filter by opportunity category: 'bounties' (freelance), 'projects' (job, internship, fellowship), 'grants' (grant, scholarship), or 'events' (events)",
        ),
        authenticated_user_id: str = Depends(get_current_user_id),
        db: AsyncSession = Depends(get_db)
    ):
        """
        Get personalized opportunities for the authenticated user based on precomputed rankings.
        
        This endpoint NEVER blocks on ranking computation. It serves precomputed rankings
        or intelligent fallbacks. If no ranking exists, triggers background recompute.
        
        Requires authentication. Users can only get personalized opportunities for themselves.
        Rewards are automatically converted to the user's preferred currency from their profile.
        """
        # Defensive: Don't cache deep pages to prevent Redis bloat
        if pageable.page and pageable.page > 3:
            request.state.skip_cache = True

        logger.info(
            f"Fetching personalized opportunities for authenticated user: {authenticated_user_id}, "
            f"deadline filter: {deadline}, expired: {expired}, type: {type}"
        )
        logger.debug(f"Pagination - page: {pageable.page}, size: {pageable.size}")
        
        try:
            # Get personalized opportunities
            data = await self.personalized_service.get_for_user(
                user_id=authenticated_user_id,
                pageable=pageable,
                background_tasks=background_tasks,
                deadline=deadline,
                expired=expired,
                type_category=type,
                session=db
            )
            if data.total_count == 0:
                return BackendAPIResponse(
                    success=True,
                    message="Ranking computation in progress, please try again shortly",
                    data=data
                )
            
            if config.METRICS_ENABLED:
                has_filters = bool(deadline or expired or type)
                track_opportunities_fetched("/opportunities/for-you", has_filters)

            data_schema: list[PublicOpportunityResponse] = []
            for opp in data.data:
                # Calculate the custom view link
                view_link = get_custom_opportunity_link(
                    opportunity_id=cast(int, opp.id),
                    title=cast(str, opp.title),
                    slug=cast(str, opp.slug) or ""
                )
                
                # Create a dictionary with all fields and add view_link
                opp_data = opp.model_dump()
                opp_data["view_link"] = view_link
                
                # Now validate the complete dictionary
                data_schema.append(PublicOpportunityResponse.model_validate(opp_data))
            
            return BackendAPIResponse[PageResponseSchema[PublicOpportunityResponse]](
                success=True,
                message="Personalized opportunities fetched successfully",
                data=PageResponseSchema[PublicOpportunityResponse](
                    data=data_schema,
                    total_count=data.total_count,
                    page_size=data.page_size,
                    total_pages=data.total_pages
                )
            )
        
        
        except Exception as e:
            raise HTTPException(
                status_code=500,
                detail=f"Error fetching personalized opportunities: {e}"
            )

    @opportunity_router.get("/search", response_model=BackendAPIResponse[PageResponseSchema[PublicOpportunityResponse]])
    @public_rate_limit(requests=50, period=60)
    @cached(ttl=60*5, key_prefix="opportunities:search", skip_if_empty=True) # 5 minutes
    async def search_opportunities(
        self,
        request: Request,
        response: Response,
        pageable: PageRequestSchema = Depends(PageRequestSchema),
        q: str | None = Query(default=None, description="Search query"),
        type: str | None = Query(default=None, description="Category filter"),
        location: str | None = Query(default=None, description="Location filter"),
        remote: bool = Query(default=False, description="Remote only"),
        min_reward: float | None = Query(default=None, description="Minimum reward amount"),
        max_reward: float | None = Query(default=None, description="Maximum reward amount"),
        skills: List[str] = Query(default=[], description="Skills required"),
        deadline: Literal['day', 'week', 'month', 'year'] | None = Query(default=None, description="Deadline window"),
        expired: bool = Query(default=False, description="Include expired"),
        sort_by: Literal['relevance', 'trending', 'newest', 'deadline'] = Query(default="relevance", description="Sort criteria"),
        currency: str | None = Query(default=None, description="Target currency"),
        authenticated_user_id: str | None = Depends(get_optional_user_id),
        db: AsyncSession = Depends(get_db)
    ):
        """
        Public search endpoint for opportunities.
        Supports advanced filtering and ranking.

        Caching Strategy:
        - TTL: 5 minutes (300s) to keep it fresh and prevent cache bloat.
        - Skip deep pages (>3) to prevent scraper pollution.
        """
        # Defensive: Don't cache deep pages to prevent Redis bloat
        if pageable.page and pageable.page > 3:
            request.state.skip_cache = True
        
        try:
            data = await self.opportunity_service.search_opportunities(
                pageable=pageable,
                query=q,
                location=location,
                remote_only=remote,
                min_reward=min_reward,
                max_reward=max_reward,
                skills=skills,
                type_category=type,
                deadline=deadline,
                expired=expired,
                sort_by=sort_by,
                preferred_currency=currency,
                user_id=authenticated_user_id,
                session=db
            )

            if config.METRICS_ENABLED:
                track_opportunities_fetched("/opportunities/search", bool(q or type or location or skills))

            data_schema: list[PublicOpportunityResponse] = []
            for opp in data.data:
                view_link = get_custom_opportunity_link(
                    opportunity_id=cast(int, opp.id),
                    title=cast(str, opp.title),
                    slug=cast(str, opp.slug) or ""
                )
                opp_data = opp.model_dump()
                opp_data["view_link"] = view_link
                data_schema.append(PublicOpportunityResponse.model_validate(opp_data))

            return BackendAPIResponse(
                success=True,
                message="Search results fetched successfully",
                data=PageResponseSchema[PublicOpportunityResponse](
                    data=data_schema,
                    total_count=data.total_count,
                    page_size=data.page_size,
                    total_pages=data.total_pages
                )
            )
        except Exception as e:
            logger.error(f"Error in search_opportunities: {e}", exc_info=True)
            raise HTTPException(status_code=500, detail="Internal server error")

    @opportunity_router.get("/bookmarked", response_model=BackendAPIResponse[PageResponseSchema[PublicOpportunityResponse]])
    @authenticated_rate_limit(requests=60, period=60)
    async def get_bookmarked_opportunities(
        self,
        request: Request,
        response: Response,
        pageable: PageRequestSchema = Depends(PageRequestSchema),
        expired: bool | None = Query(
            default=None,
            description="If true, return only expired opportunities. If false, return only live. If None, return all.",
        ),
        authenticated_user_id: str = Depends(get_current_user_id),
        db: AsyncSession = Depends(get_db)
    ):
        """
        Get all opportunities bookmarked by the authenticated user.
        """
        try:
            data = await self.opportunity_service.get_bookmarked_opportunities(
                user_id=authenticated_user_id,
                pageable=pageable,
                expired=expired,
                session=db
            )
            
            data_schema: list[PublicOpportunityResponse] = []
            for opp in data.data:
                # Calculate the custom view link
                view_link = get_custom_opportunity_link(
                    opportunity_id=cast(int, opp.id),
                    title=cast(str, opp.title),
                    slug=cast(str, opp.slug) or ""
                )
                
                # Create a dictionary with all fields and add view_link
                opp_data = opp.model_dump()
                opp_data["view_link"] = view_link
                
                # Now validate the complete dictionary
                data_schema.append(PublicOpportunityResponse.model_validate(opp_data))
            
            return BackendAPIResponse(
                success=True,
                message="Bookmarked opportunities fetched successfully",
                data=PageResponseSchema[PublicOpportunityResponse](
                    data=data_schema,
                    total_count=data.total_count,
                    page_size=data.page_size,
                    total_pages=data.total_pages
                )
            )
        except Exception as e:
            logger.error(f"Error in /bookmarked endpoint for user {authenticated_user_id}: {e}", exc_info=True)
            raise HTTPException(status_code=500, detail="Internal server error")

    @opportunity_router.post("/{opportunity_id}/like", response_model=BackendAPIResponse, status_code=201)
    @authenticated_rate_limit(requests=100, period=60)  # Likes can happen frequently
    async def like_opportunity(
        self,
        background_tasks: BackgroundTasks,
        request: Request,
        response: Response,
        opportunity_id: str,
        authenticated_user_id: str = Depends(get_current_user_id),
        db: AsyncSession = Depends(get_db)
    ):
        """
        Like an opportunity (or toggle if already liked).
        
        Stores the like preference and triggers background recompute of personalized opportunities.
        Returns the updated interaction state.
        """
        logger.info(f"User {authenticated_user_id} liked opportunity {opportunity_id}")
        
        try:
            # Use service layer for domain logic
            new_interaction = await self.interaction_service.like_opportunity(
                user_id=authenticated_user_id,
                opportunity_id=opportunity_id,
                background_tasks=background_tasks,
                session=db
            )
            
            # Send Discord notification for Like
            try:
                user_profile = await self.users_profile_service.get_user_profile(authenticated_user_id, session=db)
                opportunity = await self.opportunity_service.get(opportunity_id, session=db)
                if opportunity:
                    background_tasks.add_task(
                        APIMonitor.notify_feedback,
                        email=user_profile.email,
                        title=opportunity.title,
                        action="like"
                    )
            except Exception as e:
                logger.warning(f"Failed to send Discord notification for like: {e}")
            
            # Track metrics
            if config.METRICS_ENABLED:
                track_opportunity_interaction(opportunity_id, authenticated_user_id, "like")
            
            # Invalidate cache for this user
            background_tasks.add_task(invalidate_cache, f"opportunities*:{authenticated_user_id}:*")
            background_tasks.add_task(invalidate_cache, f"opportunity:detail:{authenticated_user_id}:*")
            
            return BackendAPIResponse(
                success=True,
                message="Like toggle successful",
                data={"interaction": new_interaction}
            )

        except Exception as e:
            logger.error(f"Error liking opportunity {opportunity_id} for user {authenticated_user_id}: {e}", exc_info=True)
            raise HTTPException(
                status_code=500,
                detail=f"Error liking opportunity: {e}"
            )
    
    @opportunity_router.post("/{opportunity_id}/bookmark", response_model=BackendAPIResponse, status_code=201)
    @authenticated_rate_limit(requests=100, period=60)
    async def bookmark_opportunity(
        self,
        background_tasks: BackgroundTasks,
        request: Request,
        response: Response,
        opportunity_id: str,
        authenticated_user_id: str = Depends(get_current_user_id),
        db: AsyncSession = Depends(get_db)
    ):
        """
        Bookmark an opportunity (or toggle if already bookmarked).
        
        Stores the bookmark preference and triggers background recompute of personalized opportunities.
        Returns the updated interaction state.
        """
        logger.info(f"User {authenticated_user_id} bookmarked opportunity {opportunity_id}")
        
        try:
            # Use service layer for domain logic
            new_interaction = await self.interaction_service.bookmark_opportunity(
                user_id=authenticated_user_id,
                opportunity_id=opportunity_id,
                session=db
            )
            
            # Send Discord notification for Bookmark
            try:
                user_profile = await self.users_profile_service.get_user_profile(authenticated_user_id, session=db)
                opportunity = await self.opportunity_service.get(opportunity_id, session=db)
                if opportunity:
                    background_tasks.add_task(
                        APIMonitor.notify_feedback,
                        email=user_profile.email,
                        title=opportunity.title,
                        action="bookmark"
                    )
            except Exception as e:
                logger.warning(f"Failed to send Discord notification for bookmark: {e}")
            
            # Track metrics
            if config.METRICS_ENABLED:
                track_opportunity_interaction(opportunity_id, authenticated_user_id, "bookmark")
            
            # Invalidate cache for this user
            background_tasks.add_task(invalidate_cache, f"opportunities*:{authenticated_user_id}:*")
            background_tasks.add_task(invalidate_cache, f"opportunity:detail:{authenticated_user_id}:*")
            
            return BackendAPIResponse(
                success=True,
                message="Bookmark toggle successful",
                data={"interaction": new_interaction}
            )

        except Exception as e:
            logger.error(f"Error bookmarking opportunity {opportunity_id} for user {authenticated_user_id}: {e}", exc_info=True)
            raise HTTPException(
                status_code=500,
                detail=f"Error bookmarking opportunity: {e}"
            )

    @opportunity_router.post("/{opportunity_id}/dislike", response_model=BackendAPIResponse, status_code=201)
    @authenticated_rate_limit(requests=80, period=60)  # Dislikes less frequent than likes
    async def dislike_opportunity(
        self,
        background_tasks: BackgroundTasks,
        opportunity_id: str,
        request: Request,
        response: Response,
        dislike_request: DislikeRequestSchema,
        authenticated_user_id: str = Depends(get_current_user_id),
        db: AsyncSession = Depends(get_db)
    ):
        """
        Dislike an opportunity (or toggle if already disliked).
        
        Stores the dislike preference with optional reason and feedback text,
        and triggers background recompute of personalized opportunities.
        Returns the updated interaction state.
        """
        logger.info(f"User {authenticated_user_id} disliked opportunity {opportunity_id} with reason: {dislike_request.dislike_reason}")
        
        try:
            # Optimized: Atomic toggle using shared session and single DB round-trip
            new_interaction = await self.interaction_service.dislike_opportunity(
                user_id=authenticated_user_id,
                opportunity_id=opportunity_id,
                dislike_data=dislike_request,
                background_tasks=background_tasks,
                session=db
            )
            
            # Send Discord notification for Dislike
            try:
                user_profile = await self.users_profile_service.get_user_profile(authenticated_user_id, session=db)
                opportunity = await self.opportunity_service.get(opportunity_id, session=db)
                if opportunity:
                    background_tasks.add_task(
                        APIMonitor.notify_feedback,
                        email=user_profile.email,
                        title=opportunity.title,
                        action=f"dislike (Reason: {dislike_request.dislike_reason})"
                    )
            except Exception as e:
                logger.warning(f"Failed to send Discord notification for dislike: {e}")
            
            # Track metrics
            if config.METRICS_ENABLED:
                track_opportunity_interaction(opportunity_id, authenticated_user_id, "dislike")
                
            # Invalidate cache for this user
            background_tasks.add_task(invalidate_cache, f"opportunities*:{authenticated_user_id}:*")
            background_tasks.add_task(invalidate_cache, f"opportunity:detail:{authenticated_user_id}:*")
                
            return BackendAPIResponse(
                success=True,
                message="Dislike toggle successful",
                data={"interaction": new_interaction}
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
    
    @opportunity_router.post("/{opportunity_id}/feedback", response_model=BackendAPIResponse, status_code=201)
    @public_rate_limit(requests=50, period=60)
    async def submit_feedback(
        self,
        background_tasks: BackgroundTasks,
        opportunity_id: str,
        request: Request,
        response: Response,
        rating: int = Query(..., ge=1, le=5, description="Rating 1-5 stars"),
        reason: str = Query(..., description="Feedback reason: helpful, not_relevant, saved"),
        telegram_username: str = Query(..., description="Telegram username (for bot calls)"),
        db: AsyncSession = Depends(get_db)
    ):
        """
        Submit feedback for an opportunity.
        
        This endpoint is called by the Telegram bot when users click feedback buttons.
        Requires HMAC signature verification for bot calls.
        """
        # Verify bot signature for telegram_username calls
        # Check if bot signature header exists
        bot_signature = request.headers.get("X-Bot-Signature")
        if not bot_signature:
            raise HTTPException(status_code=401, detail="Bot signature required for telegram_username calls")
        
        # Get user_id from telegram username
        user_profile = await self.users_profile_service.get_user_profile_by_telegram_username(telegram_username, session=db)
        if not user_profile:
            raise HTTPException(status_code=404, detail="User not found with this Telegram username")
        user_id = user_profile.user_id
        
        logger.info(f"User {user_id} submitted feedback for opportunity {opportunity_id}: rating={rating}, reason={reason}")
        
        try:
            # Validate reason if provided
            if reason and reason not in ["helpful", "not_relevant", "saved"]:
                raise HTTPException(
                    status_code=400,
                    detail="Invalid reason. Must be one of: helpful, not_relevant, saved"
                )
            
            # Save feedback using shared session
            interaction_type = await self.interaction_service.save_feedback(
                user_id=user_id,
                opportunity_id=opportunity_id,
                rating=rating,
                reason=reason,
                background_tasks=background_tasks,
                session=db
            )
            
            # Send Discord notification for Feedback
            try:
                opportunity = await self.opportunity_service.get(opportunity_id, session=db)
                if opportunity:
                    background_tasks.add_task(
                        APIMonitor.notify_feedback,
                        email=user_profile.email,
                        title=opportunity.title,
                        action=f"feedback (Rating: {rating}, Reason: {reason})"
                    )
            except Exception as e:
                logger.warning(f"Failed to send Discord notification for feedback: {e}")
            
            # Track metrics
            if config.METRICS_ENABLED:
                track_opportunity_interaction(opportunity_id, user_id, "feedback")
            
            # Invalidate cache for this user
            background_tasks.add_task(invalidate_cache, f"opportunities*:{user_id}:*")
            background_tasks.add_task(invalidate_cache, f"opportunity:detail:{user_id}:*")

            return BackendAPIResponse(
                success=True,
                message="Feedback submitted successfully",
                data={
                    "rating": rating,
                    "reason": reason,
                    "interaction_type": interaction_type
                }
            )
        except HTTPException:
            raise
        except Exception as e:
            logger.error(f"Error submitting feedback for opportunity {opportunity_id}: {e}", exc_info=True)
            raise HTTPException(
                status_code=500,
                detail=f"Error submitting feedback: {e}"
            )
    
    @opportunity_router.get("/{slug_or_id}", response_model=BackendAPIResponse[SingleOpportunityResponse], status_code=200)
    @public_rate_limit(requests=30, period=60)
    @cached(key_prefix="opportunity:detail")
    async def get_opportunity(
        self,
        slug_or_id: str,
        request: Request,
        response: Response,
        authenticated_user_id: str | None = Depends(get_optional_user_id),
        db: AsyncSession = Depends(get_db)
    ):
        """
        Get opportunity details by slug (or ID for backward compatibility).
        
        Public endpoint - returns opportunity data for SEO and display.
        Source URL (know_more_link) is not exposed - use /click endpoint for redirects.
        
        Supports /opportunities/{slug} URLs. Falls back to ID lookup if slug not found.
        """
        try:
            # Get opportunity by slug or ID
            opportunity = await self.opportunity_service.get(
                slug_or_id, 
                user_id=authenticated_user_id, 
                session=db
            )

            if not opportunity:
                logger.warning(f"Opportunity not found for slug_or_id: {slug_or_id}")
                raise HTTPException(status_code=404, detail="Opportunity not found")

            view_link = get_custom_opportunity_link(
                opportunity_id=cast(int, opportunity.id),
                title=cast(str, opportunity.title),
                slug=cast(str, opportunity.slug) or ""
            )
            opp_data = opportunity.model_dump(exclude={"know_more_link"})
            opp_data["view_link"] = view_link
            opportunity_schema = SingleOpportunityResponse.model_validate(opp_data)
            
            return BackendAPIResponse(
                success=True,
                message="Opportunity fetched successfully",
                data=opportunity_schema
            )
        except HTTPException:
            raise
        except Exception as e:
            logger.error(f"Error fetching opportunity {slug_or_id}: {e}", exc_info=True)
            raise HTTPException(
                status_code=500,
                detail=f"Error fetching opportunity: {e}"
            )

    @opportunity_router.get("/{slug_or_id}/click", response_model=BackendAPIResponse, status_code=200)
    @dynamic_rate_limit(anon_requests=5, anon_period="day", auth_requests=10, auth_period="minute")
    @cached(ttl=60*60*24, key_prefix="opportunity:click") # 1 day
    async def track_opportunity_click(
        self,
        background_tasks: BackgroundTasks,
        slug_or_id: str,
        request: Request,
        response: Response,
        authenticated_user_id: str | None = Depends(get_optional_user_id),
        db: AsyncSession = Depends(get_db)
    ):
        """
        Track opportunity link click and return JSON response.
        """
        try:
            opportunity = await self.opportunity_service.get(slug_or_id, session=db)
            if not opportunity:
                logger.warning(f"Opportunity not found for click tracking, slug_or_id: {slug_or_id}")
                raise HTTPException(status_code=404, detail="Opportunity not found")

            # Track click in database for ranking boost using background tasks
            if authenticated_user_id:
                try:
                    await self.interaction_service.track_opportunity_click(
                        user_id=authenticated_user_id,
                        opportunity_id=str(opportunity.id),
                        background_tasks=background_tasks,
                        session=db
                    )
                except Exception as e:
                    logger.warning(f"Error tracking click in database: {e}, continuing")

            know_more = (getattr(opportunity, "know_more_link", None) or "").strip()
            if know_more.lower().startswith(("http://", "https://")):
                redirect_url = know_more
            else:
                redirect_url = get_custom_opportunity_link(
                    opportunity_id=cast(int, opportunity.id),
                    title=cast(str, opportunity.title),
                    slug=cast(str, opportunity.slug) or "",
                )

            return BackendAPIResponse(
                success=True,
                data={"redirect_url": redirect_url},
                message="Redirect URL retrieved successfully"
            )
        except HTTPException:
            raise
        except Exception as e:
            logger.error(f"Error tracking opportunity click: {e}", exc_info=True)
            return BackendAPIResponse(
                success=False,
                message="Internal server error",
                data={"redirect_url": f"{config.FRONTEND_URL}/auth" if not authenticated_user_id else None}
            )
    
    @opportunity_router.post("/{slug_or_id}/view", response_model=BackendAPIResponse, status_code=200)
    @dynamic_rate_limit(anon_requests=100, anon_period=60, auth_requests=100, auth_period=60)
    async def track_opportunity_view(
        self,
        background_tasks: BackgroundTasks,
        request: Request,
        response: Response,
        slug_or_id: str,
        authenticated_user_id: str | None = Depends(get_optional_user_id),
        db: AsyncSession = Depends(get_db)
    ):
        """
        Track that a user viewed an opportunity (for ranking boost).

        This endpoint works for both authenticated and anonymous users:
        - Authenticated users: Records user interaction AND increments opportunity view count
        - Anonymous users: Only increments opportunity view count
        
        The view count is always incremented to track overall popularity.
        """
        user_label = authenticated_user_id or "anonymous"
        logger.info(f"User {user_label} viewed opportunity {slug_or_id}")
        
        # Set user_id in request state for rate limiting consistency
        if authenticated_user_id:
            request.state.user_id = authenticated_user_id
        
        try:
            # Resolve slug_or_id to opportunity ID
            opportunity = await self.opportunity_service.get(slug_or_id, session=db)
            if not opportunity:
                logger.warning(f"Opportunity not found for view tracking, slug_or_id: {slug_or_id}")
                raise HTTPException(status_code=404, detail="Opportunity not found")
            
            opportunity_id = str(opportunity.id)
            
            # For authenticated users: record interaction AND increment view count (via background task)
            if authenticated_user_id:
                # Use service layer for domain logic - this handles both interaction recording
                # and view count increment via background tasks
                new_interaction = await self.interaction_service.track_opportunity_view(
                    user_id=authenticated_user_id,
                    opportunity_id=opportunity_id,
                    background_tasks=background_tasks,
                    session=db
                )
                
                # Track metrics
                if config.METRICS_ENABLED:
                    track_opportunity_interaction(opportunity_id, authenticated_user_id, "view")
                
                return BackendAPIResponse(
                    success=True,
                    message="View tracked successfully",
                    data={"interaction": new_interaction}
                )
            else:
                # For anonymous users: only increment view count directly
                await self.opportunity_service.opportunity_repository.increment_interaction_counts(
                    opportunity_id=int(opportunity_id),
                    field="view_count",
                    amount=1,
                    session=db
                )
                
                return BackendAPIResponse(
                    success=True,
                    message="View tracked successfully",
                    data={"interaction": None}
                )

        except HTTPException:
            raise
        except ValueError as e:
            logger.warning(f"Invalid view request for opportunity {slug_or_id}: {e}")
            raise HTTPException(
                status_code=404,
                detail="Opportunity not found"
            )
        except Exception as e:
            logger.error(f"Error tracking view for opportunity {slug_or_id} for user {user_label}: {e}", exc_info=True)
            raise HTTPException(
                status_code=500,
                detail=f"Error tracking view: {e}"
            )
    
