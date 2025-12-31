"""
Cache refresh service for /for-you endpoint.

Handles intelligent cache refresh decisions based on cache age.
Separates cache refresh logic from controllers for better separation of concerns.
"""

from typing import Optional
from fastapi import BackgroundTasks

from app.service.opportunity.cache import ForYouCacheService
from app.service.opportunity.recompute import RecomputeForYouService
from app.models.core.pageable import PageRequestSchema
from app.core.logging import logger
from app.config.settings import config


class ForYouCacheRefreshService:
    """
    Service for managing cache refresh decisions and triggering background refreshes.
    
    Implements smart refresh logic:
    - Only refreshes if cache is older than refresh threshold (default: 1 hour)
    - Prevents excessive recomputes while keeping cache reasonably fresh
    - Handles cache miss scenarios
    """
    
    REFRESH_THRESHOLD_SECONDS: int = 60 * 60
    
    def __init__(self):
        self.cache_service = ForYouCacheService()
        self.recompute_service = RecomputeForYouService()
    
    async def should_refresh_cache(
        self,
        user_id: str,
        cached_data: Optional[any] = None  # type: ignore
    ) -> bool:
        """
        Determine if cache should be refreshed based on age.
        
        Args:
            user_id: User ID to check cache for
            cached_data: Optional cached data (if already fetched, avoids extra cache lookup)
            
        Returns:
            True if cache should be refreshed, False otherwise
        """
        if cached_data is None:
            logger.debug(f"Cache miss for user {user_id}, refresh needed")
            return True
        
        cache_age = await self.cache_service.get_cache_age(user_id)
        
        if cache_age is None:
            logger.debug(f"Cache age unknown for user {user_id}, refreshing to be safe")
            return True
        
        should_refresh = cache_age > self.REFRESH_THRESHOLD_SECONDS
        
        if should_refresh:
            logger.debug(
                f"Cache is {cache_age}s old (> {self.REFRESH_THRESHOLD_SECONDS}s) for user {user_id}, "
                f"refresh needed"
            )
        else:
            logger.debug(
                f"Cache is fresh ({cache_age}s remaining) for user {user_id}, "
                f"skipping refresh"
            )
        
        return should_refresh
    
    async def trigger_refresh_if_needed(
        self,
        user_id: str,
        background_tasks: BackgroundTasks,
        pageable: Optional[PageRequestSchema] = None,
        deadline: Optional[str] = None,
        expired: bool = False,
        type_category: Optional[str] = None,
        cached_data: Optional[any] = None  # type: ignore
    ) -> bool:
        """
        Check if cache refresh is needed and trigger background refresh if so.
        
        This is the main method to use - it handles the entire refresh decision
        and triggering logic.
        
        Args:
            user_id: User ID
            background_tasks: FastAPI BackgroundTasks instance
            pageable: Optional pagination parameters
            deadline: Optional deadline filter
            expired: Whether to include expired opportunities
            type_category: Optional category filter
            cached_data: Optional cached data (if already fetched)
            
        Returns:
            True if refresh was triggered, False otherwise
        """
        should_refresh = await self.should_refresh_cache(user_id, cached_data)
        
        if should_refresh:
            logger.info(
                f"Triggering background cache refresh for user {user_id} "
                f"(deadline: {deadline}, expired: {expired}, type: {type_category})"
            )
            
            background_tasks.add_task(
                self.recompute_service.recompute_for_user,
                user_id,
                pageable,
                deadline,
                expired,
                type_category
            )
            
            if config.METRICS_ENABLED:
                from app.core.metrics import track_background_task
                track_background_task("recompute", "started")
            
            return True
        
        return False
    
    async def get_cache_age_seconds(self, user_id: str) -> Optional[int]:
        """
        Get cache age in seconds for a user.
        
        Args:
            user_id: User ID
            
        Returns:
            Remaining TTL in seconds, None if cache doesn't exist
        """
        return await self.cache_service.get_cache_age(user_id)
    
    def is_cache_stale(self, cache_age_seconds: Optional[int]) -> bool:
        """
        Check if cache is stale based on age.
        
        Args:
            cache_age_seconds: Cache age in seconds (None if cache doesn't exist)
            
        Returns:
            True if cache is stale or doesn't exist, False otherwise
        """
        if cache_age_seconds is None:
            return True
        
        return cache_age_seconds > self.REFRESH_THRESHOLD_SECONDS
    
    def trigger_force_refresh(
        self,
        user_id: str,
        background_tasks: BackgroundTasks,
        pageable: Optional[PageRequestSchema] = None,
        deadline: Optional[str] = None,
        expired: bool = False,
        type_category: Optional[str] = None
    ) -> None:
        """
        Force a cache refresh regardless of cache age.
        
        Use this when cache needs to be invalidated due to user actions
        (e.g., like/dislike) or other events that require immediate refresh.
        
        Args:
            user_id: User ID
            background_tasks: FastAPI BackgroundTasks instance
            pageable: Optional pagination parameters
            deadline: Optional deadline filter
            expired: Whether to include expired opportunities
            type_category: Optional category filter
        """
        logger.info(
            f"Force refreshing cache for user {user_id} "
            f"(deadline: {deadline}, expired: {expired}, type: {type_category})"
        )
        
        background_tasks.add_task(
            self.recompute_service.recompute_for_user,
            user_id,
            pageable,
            deadline,
            expired,
            type_category
        )
        
        if config.METRICS_ENABLED:
            from app.core.metrics import track_background_task
            track_background_task("recompute", "started")

