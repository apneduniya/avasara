"""
Notification budget policy.
"""

import logging
from datetime import timedelta
from typing import Dict

from infra.redis_client import get_redis_client
from shared.constants.timestamp import utc_now, UTCDateTime

logger = logging.getLogger(__name__)


class NotificationBudget:
    """Daily notification budget per user.
    
    Ensures users don't get overwhelmed with notifications.
    """
    
    DAILY_BUDGET = 10  # Max notifications per day
    DAY_TTL = 86400  # 24 hours
    
    def __init__(self):
        self._local_cache: Dict[str, int] = {}
        self._cache_date: Dict[str, UTCDateTime] = {}
    
    async def can_notify(self, user_id: str) -> bool:
        """Check if user has remaining notification budget.
        
        Args:
            user_id: The user ID
            
        Returns:
            True if budget available, False if exceeded
        """
        try:
            redis = await get_redis_client()
            if redis:
                return await self._check_redis(redis, user_id)
            else:
                return self._check_local(user_id)
        except Exception as e:
            logger.warning(f"Budget check error: {e}")
            return True  # Allow on error
    
    async def record_notification(self, user_id: str):
        """Record a notification against user's budget.
        
        Args:
            user_id: The user ID
        """
        try:
            redis = await get_redis_client()
            if redis:
                await self._record_redis(redis, user_id)
            else:
                self._record_local(user_id)
        except Exception as e:
            logger.warning(f"Failed to record budget usage: {e}")
    
    async def get_remaining(self, user_id: str) -> int:
        """Get remaining notification budget for user.
        
        Args:
            user_id: The user ID
            
        Returns:
            Number of remaining notifications
        """
        try:
            redis = await get_redis_client()
            if redis:
                key = f"budget:day:{user_id}"
                used = await redis.get(key)
                used = int(used) if used else 0
                return max(0, self.DAILY_BUDGET - used)
            else:
                return self._get_local_remaining(user_id)
        except Exception as e:
            logger.warning(f"Failed to get remaining budget: {e}")
            return self.DAILY_BUDGET
    
    async def _check_redis(self, redis, user_id: str) -> bool:
        """Check budget using Redis."""
        key = f"budget:day:{user_id}"
        used = await redis.get(key)
        used = int(used) if used else 0
        
        if used >= self.DAILY_BUDGET:
            logger.debug(f"User {user_id} budget exhausted: {used}/{self.DAILY_BUDGET}")
            return False
        
        return True
    
    async def _record_redis(self, redis, user_id: str):
        """Record budget usage in Redis."""
        key = f"budget:day:{user_id}"
        await redis.incr(key)
        await redis.expire(key, self.DAY_TTL)
    
    def _check_local(self, user_id: str) -> bool:
        """Check budget using local cache (fallback)."""
        self._cleanup_local(user_id)
        used = self._local_cache.get(user_id, 0)
        return used < self.DAILY_BUDGET
    
    def _record_local(self, user_id: str):
        """Record budget usage in local cache (fallback)."""
        self._cleanup_local(user_id)
        self._local_cache[user_id] = self._local_cache.get(user_id, 0) + 1
        self._cache_date[user_id] = utc_now()
    
    def _get_local_remaining(self, user_id: str) -> int:
        """Get remaining budget from local cache."""
        self._cleanup_local(user_id)
        used = self._local_cache.get(user_id, 0)
        return max(0, self.DAILY_BUDGET - used)
    
    def _cleanup_local(self, user_id: str):
        """Clean up stale local cache entries."""
        if user_id in self._cache_date:
            cached_date = self._cache_date[user_id]
            if utc_now() - cached_date > timedelta(days=1):
                self._local_cache.pop(user_id, None)
                self._cache_date.pop(user_id, None)
