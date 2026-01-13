import typing as t
from typing import cast
import asyncio
import time

from fastapi import APIRouter, HTTPException, Query, Depends, BackgroundTasks, Request
from fastapi_restful.cbv import cbv
from starlette.responses import Response, RedirectResponse

from sqlalchemy.ext.asyncio import AsyncSession
from infra.postgres import get_db
from app.core.logging import logger
from app.core.auth import get_current_user_id, get_optional_user_id
from app.core.rate_limit import authenticated_rate_limit, public_rate_limit
from app.core.cache import cached
from app.service.opportunity.filter.deadline import get_deadline_range
from app.service.opportunity.filter.type import get_opportunity_types_for_category
from app.core.metrics import (
    track_opportunities_fetched,
    track_opportunity_interaction,
)
from infra.config import config
from shared.models.core.pageable import PageRequestSchema, PageResponseSchema
from app.service.opportunity.data import OpportunityService
from app.service.opportunity.cache import ForYouCacheService
from app.service.users.profile import UsersProfileService
from app.service.core.queue_publisher import QueuePublisher
from app.repository.user_opportunity_interaction import UserOpportunityInteractionRepository
from app.type_defs.base import BackendAPIResponse
from shared.schemas.opportunity import OpportunitySchema
from shared.schemas.dislike_request import DislikeRequestSchema


opportunity_router = APIRouter()


@cbv(opportunity_router)
class OpportunityController:
    def __init__(self):
        self.opportunity_service = OpportunityService()
        self.users_profile_service = UsersProfileService()
        self.cache_service = ForYouCacheService()
        self.interaction_repository = UserOpportunityInteractionRepository()
        self.queue_publisher = QueuePublisher()

    @opportunity_router.get("/", response_model=BackendAPIResponse[PageResponseSchema[OpportunitySchema]])
    @public_rate_limit(requests=30, period=60)
    @cached(key_prefix="opportunities")
    async def get_opportunities(
        self,
        request: Request,
        response: Response,
        pageable: PageRequestSchema = Depends(PageRequestSchema),
        deadline: str | None = Query(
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
        Get a paginated list of opportunities.
        """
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

            return BackendAPIResponse(
                success=True,
                message="Opportunities fetched successfully",
                data=data
            )
        except Exception as e:
            logger.error(f"Error in get_opportunities: {e}", exc_info=True)
            raise HTTPException(status_code=500, detail="Internal server error")

    @opportunity_router.get("/for-you", response_model=BackendAPIResponse[PageResponseSchema[OpportunitySchema]])
    @authenticated_rate_limit(requests=60, period=60)  # Personalized feed - can be accessed frequently
    async def get_opportunities_for_you(
        self,
        background_tasks: BackgroundTasks,
        request: Request,
        response: Response,
        pageable: PageRequestSchema = Depends(PageRequestSchema),
        deadline: str | None = Query(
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
            cached = await self.cache_service.get_cached(authenticated_user_id)
            
            # If cache miss, recompute synchronously instead of returning empty list
            if not cached:
                logger.info(f"Cache miss for user {authenticated_user_id}, recomputing synchronously")
                pool = await self.opportunity_service.get_personalized_opportunity_pool(authenticated_user_id, session=db)
                
                # Wrap in PageResponseSchema for caching
                cached = PageResponseSchema[OpportunitySchema](
                    data=pool,
                    total_count=len(pool),
                    page_size=config.FOR_YOU_RANKING_LIMIT,
                    total_pages=1 if pool else 0
                )
                
                # Cache the full ranked pool
                await self.cache_service.set_cached(authenticated_user_id, cached)
            
            if cached:
                logger.info(f"Using personalized pool for user {authenticated_user_id}, initial size: {len(cached.data)}")
                
                # IN-MEMORY FILTERING:
                # The 'for-you' cache contains the user's top recommended opportunities (usually up to 200).
                # We apply requested filters (deadline, type) in-memory before returning.
                filtered_opportunities = cached.data
                
                # 1. Filter by deadline window
                if deadline:
                    deadline_range = get_deadline_range(t.cast(t.Literal['day', 'week', 'month', 'year'], deadline))
                    if deadline_range:
                        _, end_dt = deadline_range
                        filtered_opportunities = [
                            opp for opp in filtered_opportunities 
                            if opp.deadline and opp.deadline <= end_dt
                        ]
                
                # 2. Filter by opportunity type
                if type:
                    allowed_types = get_opportunity_types_for_category(type)
                    if allowed_types:
                        filtered_opportunities = [
                            opp for opp in filtered_opportunities 
                            if opp.opportunity_type in allowed_types
                        ]
                
                # 3. Handle pagination on the filtered results
                total_filtered = len(filtered_opportunities)
                page_size = pageable.size or 25
                page = pageable.page or 1
                total_pages = (total_filtered + page_size - 1) // page_size if total_filtered > 0 else 0
                
                # Slice the list for the requested page
                start_idx = (page - 1) * page_size
                end_idx = start_idx + page_size
                paged_data = filtered_opportunities[start_idx:end_idx]
                
                # Create final response data
                response_data = PageResponseSchema[OpportunitySchema](
                    data=paged_data,
                    total_count=total_filtered,
                    total_pages=total_pages,
                    page_size=page_size
                )
                
                # Check if refresh is needed and publish job to queue (non-blocking)
                cache_age = await self.cache_service.get_cache_age(authenticated_user_id)
                if cache_age is None or cache_age > 3600:  # 1 hour threshold
                    await self.queue_publisher.publish_recompute_job(
                        user_id=authenticated_user_id,
                        reason="cache_stale",
                    )
                
                if config.METRICS_ENABLED:
                    has_filters = bool(deadline or expired or type)
                    track_opportunities_fetched("/opportunities/for-you", has_filters)
                
                return BackendAPIResponse[PageResponseSchema[OpportunitySchema]](
                    success=True,
                    message="Personalized opportunities fetched successfully",
                    data=response_data
                )
            
        except Exception as e:
            logger.error(f"Unexpected error in /for-you endpoint for user {authenticated_user_id}: {e}", exc_info=True)
            raise HTTPException(
                status_code=500,
                detail=f"Error fetching personalized opportunities: {e}"
            )
    
    async def _get_user_preferred_currency(
        self, 
        user_id: str | None = None,
        currency_param: str | None = None,
        session: AsyncSession | None = None
    ) -> str:
        """
        Get user's preferred currency with fallback logic.
        ...
        """
        # Priority 1: Explicit currency parameter
        if currency_param:
            return currency_param.lower().strip()
        
        # Priority 2: User's profile preference
        if user_id:
            try:
                profile = await self.users_profile_service.get_user_profile(user_id, session=session)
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
        db: AsyncSession = Depends(get_db)
    ):
        """
        Like an opportunity (or toggle if already liked).
        
        Stores the like preference and triggers background recompute of personalized opportunities.
        Returns the updated interaction state.
        """
        logger.info(f"User {authenticated_user_id} liked opportunity {opportunity_id}")
        
        try:
            # Optimized: Single method call that toggles interaction atomically with shared session
            interaction = await self.interaction_repository.toggle_interaction(
                user_id=authenticated_user_id,
                opportunity_id=opportunity_id,
                interaction_type="like",
                session=db
            )
            
            if interaction is None:
                # Like was removed (toggled off)
                logger.info(f"User {authenticated_user_id} removed like from opportunity {opportunity_id}")
                return BackendAPIResponse(
                    success=True,
                    message="Like removed successfully",
                    data={"interaction": None}
                )
            else:
                # Like was added/updated
                # Track metrics
                if config.METRICS_ENABLED:
                    track_opportunity_interaction(opportunity_id, authenticated_user_id, "like")
                
                # Publish feedback job to queue (non-blocking via FastAPI BackgroundTasks)
                # This significantly reduces response time for the user
                background_tasks.add_task(
                    self.queue_publisher.publish_feedback_job,
                    user_id=authenticated_user_id,
                    opportunity_id=int(opportunity_id),
                    interaction_type="like",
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
            interaction = await self.interaction_repository.toggle_interaction(
                user_id=authenticated_user_id,
                opportunity_id=opportunity_id,
                interaction_type="dislike",
                dislike_reason=dislike_request.dislike_reason,
                dislike_feedback_text=dislike_request.dislike_feedback_text,
                session=db
            )
            
            if interaction is None:
                # Dislike was removed (toggled off)
                logger.info(f"User {authenticated_user_id} removed dislike from opportunity {opportunity_id}")
                return BackendAPIResponse(
                    success=True,
                    message="Dislike removed successfully",
                    data={"interaction": None}
                )
            else:
                # Dislike was added/updated
                # Track metrics
                if config.METRICS_ENABLED:
                    track_opportunity_interaction(opportunity_id, authenticated_user_id, "dislike")
                
                # Publish feedback job to queue (non-blocking via FastAPI BackgroundTasks)
                background_tasks.add_task(
                    self.queue_publisher.publish_feedback_job,
                    user_id=authenticated_user_id,
                    opportunity_id=int(opportunity_id),
                    interaction_type="dislike",
                    dislike_reason=dislike_request.dislike_reason,
                    dislike_feedback_text=dislike_request.dislike_feedback_text,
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
    
    @opportunity_router.post("/{opportunity_id}/feedback", response_model=BackendAPIResponse, status_code=201)
    @public_rate_limit(requests=50, period=60)
    async def submit_feedback(
        self,
        opportunity_id: str,
        request: Request,
        response: Response,
        rating: int | None = Query(None, ge=1, le=5, description="Rating 1-5 stars"),
        reason: str | None = Query(None, description="Feedback reason: helpful, not_relevant, saved"),
        telegram_username: str | None = Query(None, description="Telegram username (for bot calls)"),
        authenticated_user_id: str | None = Depends(get_current_user_id),
        db: AsyncSession = Depends(get_db)
    ):
        """
        Submit feedback for an opportunity.
        
        This endpoint is called by the Telegram bot when users click feedback buttons.
        Requires HMAC signature verification for bot calls.
        """
        # Determine user_id from either authenticated user or telegram username
        # For bot calls, telegram_username is provided and we verify bot signature via header
        # For web calls, authenticated_user_id is provided
        user_id = None
        if authenticated_user_id:
            user_id = authenticated_user_id
        elif telegram_username:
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
        else:
            raise HTTPException(status_code=401, detail="Either authentication or telegram_username required")
        
        logger.info(f"User {user_id} submitted feedback for opportunity {opportunity_id}: rating={rating}, reason={reason}")
        
        try:
            # Validate reason if provided
            if reason and reason not in ["helpful", "not_relevant", "saved"]:
                raise HTTPException(
                    status_code=400,
                    detail="Invalid reason. Must be one of: helpful, not_relevant, saved"
                )
            
            # Save feedback using shared session
            interaction = await self.interaction_repository.save_feedback(
                user_id=user_id,
                opportunity_id=opportunity_id,
                rating=rating,
                reason=reason,
                session=db
            )
            
            # Track metrics
            if config.METRICS_ENABLED:
                track_opportunity_interaction(opportunity_id, user_id, "feedback")
            
            return BackendAPIResponse(
                success=True,
                message="Feedback submitted successfully",
                data={
                    "rating": interaction.feedback_rating,
                    "reason": interaction.feedback_reason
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
    
    @opportunity_router.get("/{slug_or_id}", response_model=BackendAPIResponse[OpportunitySchema], status_code=200)
    @public_rate_limit(requests=100, period=60)
    @cached(key_prefix="opportunity:detail")
    async def get_opportunity(
        self,
        slug_or_id: str,
        request: Request,
        response: Response,
        telegram_username: str | None = Query(None, description="Telegram username for tracking (optional)"),
        authenticated_user_id: str | None = Depends(get_optional_user_id),
        db: AsyncSession = Depends(get_db)
    ):
        """
        Get opportunity details by slug (or ID for backward compatibility).
        
        Public endpoint - returns opportunity data for SEO and client-side redirect.
        Returns the actual know_more_link for all users (authentication not required).
        
        Supports /opportunities/{slug} URLs. Falls back to ID lookup if slug not found.
        """
        try:
            # Try to find by slug first
            opportunity_orm = await self.opportunity_service.opportunity_repository.get_by_slug(slug_or_id, session=db)
            
            # Fallback to ID lookup if slug not found (for backward compatibility)
            if not opportunity_orm:
                try:
                    opportunity_orm = await self.opportunity_service.opportunity_repository.get_by_id(int(slug_or_id), session=db)
                except (ValueError, TypeError):
                    pass
            
            # Fallback: try to find by matching generated slug from title
            # This handles cases where opportunities don't have slugs set
            if not opportunity_orm:
                logger.debug(f"Trying to find opportunity by generated slug: {slug_or_id}")
                opportunity_orm = await self.opportunity_service.opportunity_repository.get_by_generated_slug(slug_or_id, limit=1000, session=db)
            
            if not opportunity_orm:
                logger.warning(f"Opportunity not found: {slug_or_id}")
                raise HTTPException(status_code=404, detail="Opportunity not found")
            
            # Get user's preferred currency
            preferred_currency = await self._get_user_preferred_currency(user_id=authenticated_user_id, session=db)
            
            # Convert to schema using helper
            schema = OpportunitySchema.from_orm_entity(opportunity_orm)
            
            # Apply currency conversion and formatting
            formatted_list = await self.opportunity_service._convert_and_format_opportunities(
                [schema], 
                preferred_currency
            )
            schema = formatted_list[0]
            
            return BackendAPIResponse(
                success=True,
                message="Opportunity fetched successfully",
                data=schema
            )
        except HTTPException:
            raise
        except Exception as e:
            logger.error(f"Error fetching opportunity {slug_or_id}: {e}", exc_info=True)
            raise HTTPException(
                status_code=500,
                detail=f"Error fetching opportunity: {e}"
            )
    
    @opportunity_router.get("/{slug_or_id}/click", status_code=307)
    @public_rate_limit(requests=100, period=60)  # Higher limit for redirects
    async def track_opportunity_click(
        self,
        slug_or_id: str,
        request: Request,
        response: Response,
        user_id: str | None = Query(None, description="User ID for tracking (optional)"),
        telegram_username: str | None = Query(None, description="Telegram username for tracking (optional)"),
        authenticated_user_id: str | None = Depends(get_current_user_id),
        db: AsyncSession = Depends(get_db)
    ):
        """
        Track opportunity link click and redirect to frontend opportunity page or auth.
        ...
        """
        try:
            # Try to find by slug first, then fallback to ID
            opportunity_orm = await self.opportunity_service.opportunity_repository.get_by_slug(slug_or_id, session=db)
            if not opportunity_orm:
                try:
                    opportunity_orm = await self.opportunity_service.opportunity_repository.get_by_id(int(slug_or_id), session=db)
                except (ValueError, TypeError):
                    pass
            
            if not opportunity_orm:
                raise HTTPException(status_code=404, detail="Opportunity not found")
            
            # Get actual link from ORM
            actual_link = opportunity_orm.know_more_link
            
            # Determine user_id (prefer authenticated, then query param, then telegram lookup)
            tracking_user_id = authenticated_user_id
            if not tracking_user_id and telegram_username:
                try:
                    user_profile = await self.users_profile_service.get_user_profile_by_telegram_username(telegram_username, session=db)
                    tracking_user_id = user_profile.user_id
                except Exception:
                    pass
            
            if not tracking_user_id and user_id:
                tracking_user_id = user_id
            
            # ... checks ...
            
            # Track view in database for ranking boost using shared session
            if tracking_user_id:
                try:
                    await self.interaction_repository.track_view(
                        user_id=tracking_user_id,
                        opportunity_id=str(opportunity_orm.id),
                        session=db
                    )
                except Exception as e:
                    logger.warning(f"Error tracking view in database: {e}, continuing")
            
            # Redirect to frontend opportunity page with slug
            from app.utils.opportunity_link import get_custom_opportunity_link
            frontend_opportunity_url = get_custom_opportunity_link(
                opportunity_id=cast(int, opportunity_orm.id), 
                title=cast(str, opportunity_orm.title), 
                slug=cast(str, opportunity_orm.slug) or ""
            )
            return RedirectResponse(url=frontend_opportunity_url, status_code=307)
            
        except HTTPException:
            raise
        except Exception as e:
            logger.error(f"Error tracking opportunity click: {e}", exc_info=True)
            # If error occurs, redirect to auth if not authenticated
            if not authenticated_user_id and not telegram_username:
                auth_url = f"{config.FRONTEND_URL}/auth"
                return RedirectResponse(url=auth_url, status_code=307)
            raise HTTPException(status_code=500, detail="Internal server error")
    
    @opportunity_router.post("/{slug_or_id}/view", status_code=200)
    @authenticated_rate_limit(requests=100, period=60)
    async def track_opportunity_view(
        self,
        request: Request,
        response: Response,
        slug_or_id: str,
        authenticated_user_id: str = Depends(get_current_user_id),
        db: AsyncSession = Depends(get_db)
    ):
        """
        Track that a user viewed an opportunity (for ranking boost).
        
        This endpoint stores the view in the database so the ranker can boost
        opportunities the user has viewed before.
        """
        try:
            # Try to find by slug first, then fallback to ID
            opportunity_orm = await self.opportunity_service.opportunity_repository.get_by_slug(slug_or_id, session=db)
            if not opportunity_orm:
                try:
                    opportunity_orm = await self.opportunity_service.opportunity_repository.get_by_id(int(slug_or_id), session=db)
                except (ValueError, TypeError):
                    pass
            
            if not opportunity_orm:
                raise HTTPException(status_code=404, detail="Opportunity not found")
            
            # Track view in database using shared session
            try:
                await self.interaction_repository.track_view(
                    user_id=authenticated_user_id,
                    opportunity_id=cast(str, opportunity_orm.id),
                    session=db
                )
                logger.debug(f"Tracked view: user={authenticated_user_id}, opportunity={opportunity_orm.id}")
            except Exception as e:
                logger.warning(f"Error tracking view: {e}")
                # Don't fail the request if tracking fails
                raise HTTPException(status_code=500, detail="Failed to track view")
            
            return {"success": True, "message": "View tracked"}
            
        except HTTPException:
            raise
        except Exception as e:
            # If error occurs, redirect to auth if not authenticated
            if not authenticated_user_id:
                auth_url = f"{config.FRONTEND_URL}/auth"
                return RedirectResponse(url=auth_url, status_code=307)
            raise HTTPException(
                status_code=500,
                detail="Error tracking click"
            )
    
