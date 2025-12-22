import typing as t

from fastapi import APIRouter, HTTPException, Query, Depends
from fastapi_restful.cbv import cbv

from app.core.logging import logger
from app.core.auth import get_current_user_id
from app.models.core.pageable import PageRequestSchema, PageResponseSchema
from app.service.opportunity.data import OpportunityService
from app.service.users.profile import UsersProfileService, UserProfileNotFoundError
from app.types.base import BackendAPIResponse
from app.schemas.opportunity import OpportunitySchema


opportunity_router = APIRouter()


@cbv(opportunity_router)
class OpportunityController:
    def __init__(self):
        self.opportunity_service = OpportunityService()
        self.users_profile_service = UsersProfileService()

    @opportunity_router.get("/", response_model=BackendAPIResponse[PageResponseSchema[OpportunitySchema]])
    async def get_opportunities(
        self, 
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
            )
            logger.info(f"Successfully fetched {data.total_count} total opportunities, returning {len(data.data)} items for page {pageable.page}")
            logger.debug(f"Total pages: {data.total_pages}, page size: {data.page_size}")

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
    async def get_opportunities_for_you(
        self,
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
        
        Requires authentication. Users can only get personalized opportunities for themselves.
        Rewards are automatically converted to the user's preferred currency from their profile.
        """
        logger.info(
            f"Fetching personalized opportunities for authenticated user: {authenticated_user_id}, "
            f"deadline filter: {deadline}, expired: {expired}, type: {type}"
        )
        logger.debug(f"Pagination - page: {pageable.page}, size: {pageable.size}")
        
        try:
            # Get user profile to extract skills and currency preference
            user_profile = await self.users_profile_service.get_user_profile(authenticated_user_id)
            user_skills = user_profile.key_skills
            preferred_currency = (user_profile.preferred_currency or "USD").lower()
            
            logger.debug(f"User preferred currency: {preferred_currency.upper()}")
            
            if not user_skills:
                logger.warning(f"No skills found for user: {authenticated_user_id}")
                return BackendAPIResponse[PageResponseSchema[OpportunitySchema]](
                    success=True,
                    message="No skills found for user",
                    data=PageResponseSchema[OpportunitySchema](
                        data=[],
                        total_count=0,
                        page_size=pageable.size,
                        total_pages=0
                    )
                )
            
            # Get opportunities matching user skills with currency conversion
            data = await self.opportunity_service.get_opportunities_for_user(
                user_skills,
                pageable,
                preferred_currency,
                deadline,
                expired,
                type,
            )
            logger.info(f"Successfully fetched {data.total_count} personalized opportunities for user {authenticated_user_id}, returning {len(data.data)} items for page {pageable.page}")

            return BackendAPIResponse[PageResponseSchema[OpportunitySchema]](
                success=True,
                message="Personalized opportunities fetched successfully",
                data=data
            )
        except UserProfileNotFoundError:
            logger.warning(f"User profile not found for user_id: {authenticated_user_id}")
            raise HTTPException(status_code=404, detail="User profile not found. Please complete onboarding first.")
        except Exception as e:
            logger.error(f"Unexpected error fetching personalized opportunities for user {authenticated_user_id}: {e}", exc_info=True)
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
    
