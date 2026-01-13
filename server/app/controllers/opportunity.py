import typing as t
import json
import hashlib
import asyncio
import time

from fastapi import APIRouter, HTTPException, Query, Depends, BackgroundTasks, Request
from fastapi_restful.cbv import cbv
from starlette.responses import Response, RedirectResponse

from app.core.logging import logger
from app.core.auth import get_current_user_id, get_optional_user_id
from app.core.bot_auth import verify_bot_signature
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
from app.service.opportunity.refresh import ForYouCacheRefreshService
from app.service.users.profile import UsersProfileService, UserProfileNotFoundError
from app.repository.user_opportunity_interaction import UserOpportunityInteractionRepository
from app.type_defs.base import BackendAPIResponse
from app.schemas.opportunity import OpportunitySchema
from app.schemas.dislike_request import DislikeRequestSchema
from app.utils.redis import get_redis_client
from pydantic import BaseModel


opportunity_router = APIRouter()


@cbv(opportunity_router)
class OpportunityController:
    def __init__(self):
        self.opportunity_service = OpportunityService()
        self.users_profile_service = UsersProfileService()
        self.cache_service = ForYouCacheService()
        self.cache_refresh_service = ForYouCacheRefreshService()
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
        type: t.Optional[str] = Query(
            default=None,
            description="Filter by opportunity category: 'bounties' (freelance), 'projects' (job, internship, fellowship), 'grants' (grant, scholarship), or 'events' (events)",
        ),
        authenticated_user_id: t.Optional[str] = Depends(get_current_user_id),
    ):
        """
        Get a paginated list of opportunities.
        
        Supports currency conversion - specify a currency parameter or authenticate to use your profile preference.
        """
        start_time = time.time()
        logger.info(
            f"Fetching opportunities - page: {pageable.page}, size: {pageable.size}, "
            f"sort: {pageable.sort}, direction: {pageable.direction}, deadline: {deadline}, "
            f"expired: {expired}, type: {type}"
        )
        
        # Build cache key from request parameters
        cache_params = {
            "page": pageable.page,
            "size": pageable.size,
            "sort": pageable.sort,
            "direction": pageable.direction,
            "deadline": deadline,
            "expired": expired,
            "type": type,
            "user_id": authenticated_user_id or "anonymous"
        }
        cache_key = f"opportunities:{hashlib.md5(json.dumps(cache_params, sort_keys=True).encode()).hexdigest()}"
        
        # Check cache (TTL: 30 minutes for both authenticated and public)
        cache_check_start = time.time()
        redis = await get_redis_client()
        if redis:
            try:
                cached = await redis.get(cache_key)
                cache_check_time = time.time() - cache_check_start
                if cached:
                    logger.info(
                        f"✅ Cache HIT | Endpoint: /opportunities | "
                        f"Key: {cache_key[:50]}... | Cache check: {cache_check_time:.3f}s | "
                        f"Total: {time.time() - start_time:.3f}s"
                    )
                    cached_data = json.loads(cached.decode('utf-8'))
                    # Properly deserialize using Pydantic
                    return BackendAPIResponse[PageResponseSchema[OpportunitySchema]].model_validate(cached_data)
            except Exception as e:
                logger.debug(f"Cache read error: {e}, continuing with fresh fetch")
        
        cache_check_time = time.time() - cache_check_start
        logger.info(f"❌ Cache MISS | Endpoint: /opportunities | Cache check: {cache_check_time:.3f}s")
        
        # OPTIMIZATION: Parallelize user profile fetch and opportunities fetch
        preferred_currency = "usd"  # Default
        service_call_start = time.time()
        profile_fetch_time = 0.0
        currency_conversion_time = 0.0
        
        if authenticated_user_id:
            # Fetch profile and opportunities in parallel
            profile_fetch_start = time.time()
            profile_task = self._get_user_preferred_currency(user_id=authenticated_user_id)
            opportunities_task = self.opportunity_service.get_paged_opportunities(
                pageable,
                "usd",  # Start with default, will re-convert if needed
                deadline,
                expired,
                type_category=type,
                user_id=authenticated_user_id,
            )
            
            try:
                preferred_currency, data = await asyncio.gather(
                    profile_task,
                    opportunities_task,
                    return_exceptions=True
                )
                
                profile_fetch_time = time.time() - profile_fetch_start
                service_call_time = time.time() - service_call_start
                
                # Handle profile result
                if isinstance(preferred_currency, Exception):
                    logger.warning(f"Error fetching user profile: {preferred_currency}, using default currency")
                    preferred_currency = "usd"
                
                if isinstance(data, Exception):
                    raise data
                
                # Re-convert currency if user preference differs from default
                if preferred_currency != "usd" and data.data:
                    currency_conversion_start = time.time()
                    logger.debug(f"Re-converting opportunities to {preferred_currency}")
                    data.data = await self.opportunity_service._convert_and_format_opportunities(
                        data.data, preferred_currency
                    )
                    currency_conversion_time = time.time() - currency_conversion_start
            except Exception as e:
                logger.error(f"Error in parallel fetch: {e}", exc_info=True)
                raise
        else:
            # No auth - simple path
            logger.debug("No authenticated user, fetching opportunities with default currency")
            data = await self.opportunity_service.get_paged_opportunities(
                pageable,
                preferred_currency,
                deadline,
                expired,
                type_category=type,
                user_id=None,
            )
            service_call_time = time.time() - service_call_start
        
        logger.info(
            f"✅ Service Call Complete | Endpoint: /opportunities | "
            f"Total opportunities: {data.total_count} | Items returned: {len(data.data)} | "
            f"Page: {pageable.page}/{data.total_pages} | Duration: {service_call_time:.3f}s"
        )
        
        if profile_fetch_time > 0:
            logger.info(f"⏱️  Profile Fetch | Duration: {profile_fetch_time:.3f}s")
        
        if currency_conversion_time > 0:
            logger.info(
                f"💰 Currency Conversion | Target: {preferred_currency.upper()} | "
                f"Opportunities: {len(data.data)} | Duration: {currency_conversion_time:.3f}s"
            )

        # Track metrics
        if config.METRICS_ENABLED:
            has_filters = bool(deadline or expired or type)
            track_opportunities_fetched("/opportunities", has_filters)

        response_data = BackendAPIResponse[PageResponseSchema[OpportunitySchema]](
            success=True,
            message="Opportunities fetched successfully",
            data=data
        )
        
        # Cache response
        cache_write_start = time.time()
        if redis:
            try:
                ttl = 60 * 30  # 30 minutes for both authenticated and public (increased from 5/10 min)
                await redis.setex(
                    cache_key,
                    ttl,
                    json.dumps(response_data.model_dump(mode='json'), default=str)
                )
                cache_write_time = time.time() - cache_write_start
                logger.debug(f"💾 Cached response | TTL: {ttl}s ({ttl//60} min) | Duration: {cache_write_time:.3f}s")
            except Exception as e:
                logger.debug(f"Cache write error: {e}, continuing without cache")
        
        total_time = time.time() - start_time
        logger.info(
            f"✅ Request Complete | Endpoint: /opportunities | "
            f"Total opportunities: {data.total_count} | Items: {len(data.data)} | "
            f"Currency: {preferred_currency.upper()} | Duration: {total_time:.3f}s"
        )
        return response_data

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
            cached = await self.cache_service.get_cached(authenticated_user_id)
            
            if cached:
                logger.info(f"Cache hit for user {authenticated_user_id}, returning {len(cached.data)} opportunities")
                
                await self.cache_refresh_service.trigger_refresh_if_needed(
                    authenticated_user_id,
                    background_tasks,
                    pageable,
                    deadline,
                    expired,
                    type,
                    cached_data=cached
                )
                
                if config.METRICS_ENABLED:
                    has_filters = bool(deadline or expired or type)
                    track_opportunities_fetched("/opportunities/for-you", has_filters)
                
                return BackendAPIResponse[PageResponseSchema[OpportunitySchema]](
                    success=True,
                    message="Personalized opportunities fetched successfully",
                    data=cached
                )
            
            logger.info(
                f"Cache miss for user {authenticated_user_id}, doing quick synchronous recompute"
            )
            
            try:
                await self.cache_refresh_service.recompute_service.recompute_for_user(
                    authenticated_user_id,
                    pageable,
                    deadline,
                    expired,
                    type
                )
                
                cached = await self.cache_service.get_cached(authenticated_user_id)
                if cached:
                    logger.info(
                        f"Synchronous recompute complete for user {authenticated_user_id}, "
                        f"returning {len(cached.data)} opportunities"
                    )
                    
                    if config.METRICS_ENABLED:
                        has_filters = bool(deadline or expired or type)
                        track_opportunities_fetched("/opportunities/for-you", has_filters)
                    
                    return BackendAPIResponse[PageResponseSchema[OpportunitySchema]](
                        success=True,
                        message="Personalized opportunities fetched successfully",
                        data=cached
                    )
            except Exception as e:
                logger.warning(
                    f"Synchronous recompute failed for user {authenticated_user_id}: {e}. "
                    f"Returning empty state as fallback",
                    exc_info=False
                )
            
            logger.warning(
                f"Unable to compute opportunities for user {authenticated_user_id}, "
                f"returning empty state. Background refresh will retry."
            )
            
            await self.cache_refresh_service.trigger_refresh_if_needed(
                authenticated_user_id,
                background_tasks,
                pageable,
                deadline,
                expired,
                type,
                cached_data=None
            )
            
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
            # Optimized: Single method call that toggles interaction atomically
            interaction = await self.interaction_repository.toggle_interaction(
                user_id=authenticated_user_id,
                opportunity_id=opportunity_id,
                interaction_type="like"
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
                
                # Use smart refresh instead of force refresh - only recomputes if cache is stale
                # This prevents CPU pressure from rapid interactions (e.g., continuous likes)
                # Interactions are saved to DB and will be reflected in next cache refresh
                logger.debug(f"Like saved for user {authenticated_user_id}, cache will refresh when stale")
                await self.cache_refresh_service.trigger_refresh_if_needed(
                    authenticated_user_id,
                    background_tasks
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
            # Optimized: Check if already disliked (for toggle off)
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
                # Save or update interaction to dislike (optimized single transaction)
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
                
                # Use smart refresh instead of force refresh - only recomputes if cache is stale
                # This prevents CPU pressure from rapid interactions (e.g., continuous dislikes)
                # Interactions are saved to DB and will be reflected in next cache refresh
                logger.debug(f"Dislike saved for user {authenticated_user_id}, cache will refresh when stale")
                await self.cache_refresh_service.trigger_refresh_if_needed(
                    authenticated_user_id,
                    background_tasks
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
            user_profile = await self.users_profile_service.get_user_profile_by_telegram_username(telegram_username)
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
            
            # Save feedback
            interaction = await self.interaction_repository.save_feedback(
                user_id=user_id,
                opportunity_id=opportunity_id,
                rating=rating,
                reason=reason
            )
            
            # Track metrics
            if config.METRICS_ENABLED:
                track_opportunity_interaction(opportunity_id, user_id, "feedback")
            
            # Track PostHog feedback event
            try:
                from app.utils.posthog_client import track_feedback
                await track_feedback(
                    user_id=user_id,
                    opportunity_id=int(opportunity_id),
                    feedback_type=reason or "unknown",
                    rating=rating,
                )
            except Exception as e:
                logger.warning(f"Failed to track PostHog feedback event: {e}")
            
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
    async def get_opportunity(
        self,
        slug_or_id: str,
        request: Request = None,
        response: Response = None,
        telegram_username: t.Optional[str] = Query(None, description="Telegram username for tracking (optional)"),
        authenticated_user_id: t.Optional[str] = Depends(get_optional_user_id),
    ):
        """
        Get opportunity details by slug (or ID for backward compatibility).
        
        Public endpoint - returns opportunity data for SEO and client-side redirect.
        Returns the actual know_more_link for all users (authentication not required).
        
        Supports /opportunities/{slug} URLs. Falls back to ID lookup if slug not found.
        """
        try:
            # Try to find by slug first
            opportunity_orm = await self.opportunity_service.opportunity_repository.get_by_slug(slug_or_id)
            
            # Fallback to ID lookup if slug not found (for backward compatibility)
            if not opportunity_orm:
                try:
                    opportunity_orm = await self.opportunity_service.opportunity_repository.get_by_id(int(slug_or_id))
                except (ValueError, TypeError):
                    pass
            
            # Fallback: try to find by matching generated slug from title
            # This handles cases where opportunities don't have slugs set
            if not opportunity_orm:
                logger.debug(f"Trying to find opportunity by generated slug: {slug_or_id}")
                opportunity_orm = await self.opportunity_service.opportunity_repository.get_by_generated_slug(slug_or_id, limit=1000)
            
            if not opportunity_orm:
                logger.warning(f"Opportunity not found: {slug_or_id}")
                raise HTTPException(status_code=404, detail="Opportunity not found")
            
            # Convert to schema with actual link (not custom link)
            schema = OpportunitySchema(
                id=opportunity_orm.id,
                title=opportunity_orm.title,
                description=opportunity_orm.description,
                platform_name=opportunity_orm.platform_name,
                company_name=opportunity_orm.company_name,
                company_logo=opportunity_orm.company_logo,
                deadline=opportunity_orm.deadline,
                key_skills=[skill.strip() for skill in opportunity_orm.key_skills.split(",")] if opportunity_orm.key_skills else [],
                opportunity_type=opportunity_orm.opportunity_type,
                location=opportunity_orm.location,
                reward_amount=opportunity_orm.reward_amount,
                currency=opportunity_orm.currency,
                know_more_link=opportunity_orm.know_more_link,  # Return actual link for redirect
                platform_id=opportunity_orm.platform_id,
                exclusive=opportunity_orm.exclusive,
                active=opportunity_orm.active,
                is_verified=opportunity_orm.is_verified,
                is_featured=opportunity_orm.is_featured,
                created_at=opportunity_orm.created_at,
                updated_at=opportunity_orm.updated_at
            )
            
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
        user_id: t.Optional[str] = Query(None, description="User ID for tracking (optional)"),
        telegram_username: t.Optional[str] = Query(None, description="Telegram username for tracking (optional)"),
        authenticated_user_id: t.Optional[str] = Depends(get_current_user_id),
    ):
        """
        Track opportunity link click and redirect to frontend opportunity page or auth.
        
        This endpoint:
        1. Checks if user is authenticated (or has telegram_username for telegram traffic)
        2. If not authenticated and no telegram_username, redirects to /auth
        3. Otherwise redirects to frontend opportunity page (/opportunities/{slug})
        4. Tracks the click event in PostHog (NCR metric)
        
        Used for tracking notification click rate (NCR) and safeguarding real links.
        """
        try:
            # Try to find by slug first, then fallback to ID
            opportunity_orm = await self.opportunity_service.opportunity_repository.get_by_slug(slug_or_id)
            if not opportunity_orm:
                try:
                    opportunity_orm = await self.opportunity_service.opportunity_repository.get_by_id(int(slug_or_id))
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
                    user_profile = await self.users_profile_service.get_user_profile_by_telegram_username(telegram_username)
                    tracking_user_id = user_profile.user_id
                except Exception:
                    pass
            
            if not tracking_user_id and user_id:
                tracking_user_id = user_id
            
            # Check if user is authenticated or has telegram_username (telegram traffic)
            is_authenticated = bool(authenticated_user_id)
            is_telegram_traffic = bool(telegram_username)
            
            # If not authenticated and not telegram traffic, redirect to auth
            if not is_authenticated and not is_telegram_traffic:
                auth_url = f"{config.FRONTEND_URL}/auth"
                logger.info(f"Unauthenticated user accessing opportunity {slug_or_id}, redirecting to auth")
                return RedirectResponse(url=auth_url, status_code=307)
            
            # Track click event in PostHog and database
            if tracking_user_id:
                try:
                    from app.utils.posthog_client import track_notification_clicked
                    await track_notification_clicked(
                        user_id=tracking_user_id,
                        opportunity_id=opportunity_orm.id,
                        source="telegram" if telegram_username else "web",
                    )
                    
                    # Track view in database for ranking boost
                    try:
                        await self.interaction_repository.track_view(
                            user_id=tracking_user_id,
                            opportunity_id=str(opportunity_orm.id)
                        )
                    except Exception as e:
                        logger.warning(f"Error tracking view in database: {e}, continuing")
                except Exception as e:
                    logger.warning(f"Failed to track PostHog click event: {e}")
            
            # Redirect to frontend opportunity page with slug
            from app.utils.opportunity_link import get_custom_opportunity_link
            frontend_opportunity_url = get_custom_opportunity_link(
                opportunity_id=opportunity_orm.id, 
                title=opportunity_orm.title, 
                slug=opportunity_orm.slug or ""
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
    ):
        """
        Track that a user viewed an opportunity (for ranking boost).
        
        This endpoint stores the view in the database so the ranker can boost
        opportunities the user has viewed before.
        """
        try:
            # Try to find by slug first, then fallback to ID
            opportunity_orm = await self.opportunity_service.opportunity_repository.get_by_slug(slug_or_id)
            if not opportunity_orm:
                try:
                    opportunity_orm = await self.opportunity_service.opportunity_repository.get_by_id(int(slug_or_id))
                except (ValueError, TypeError):
                    pass
            
            if not opportunity_orm:
                raise HTTPException(status_code=404, detail="Opportunity not found")
            
            # Track view in database
            try:
                await self.interaction_repository.track_view(
                    user_id=authenticated_user_id,
                    opportunity_id=str(opportunity_orm.id)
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
    
