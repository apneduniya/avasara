"""
Rate limiter policy for notifications.
"""

import logging
from datetime import datetime, timezone, timedelta
from typing import Dict

from infra.redis_client import get_redis_client

logger = logging.getLogger(__name__)


class RateLimiter:
    """Rate limiter for user notifications.
    
    Limits:
    - Max 5 notifications per hour per user
    - Max 20 notifications per day per user
    """
    
    MAX_PER_HOUR = 5
    MAX_PER_DAY = 20
    HOUR_TTL = 3600  # 1 hour
    DAY_TTL = 86400  # 24 hours
    
    def __init__(self):
        self._local_cache: Dict[str, list] = {}  # Fallback if Redis unavailable
    
    async def can_notify(self, user_id: str) -> bool:
        """Check if user can receive a notification.
        
        Args:
            user_id: The user ID
            
        Returns:
            True if notification allowed, False if rate limited
        """
        try:
            redis = await get_redis_client()
            if redis:
                return await self._check_redis(redis, user_id)
            else:
                return self._check_local(user_id)
        except Exception as e:
            logger.warning(f"Rate limiter error: {e}")
            return True  # Allow on error
    
    async def record_notification(self, user_id: str):
        """Record a notification sent to user.
        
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
            logger.warning(f"Failed to record notification: {e}")
    
    async def _check_redis(self, redis, user_id: str) -> bool:
        """Check rate limit using Redis."""
        hour_key = f"notify:hour:{user_id}"
        day_key = f"notify:day:{user_id}"
        
        hour_count = await redis.get(hour_key)
        day_count = await redis.get(day_key)
        
        hour_count = int(hour_count) if hour_count else 0
        day_count = int(day_count) if day_count else 0
        
        if hour_count >= self.MAX_PER_HOUR:
            logger.debug(f"User {user_id} hourly limit reached: {hour_count}")
            return False
        
        if day_count >= self.MAX_PER_DAY:
            logger.debug(f"User {user_id} daily limit reached: {day_count}")
            return False
        
        return True
    
    async def _record_redis(self, redis, user_id: str):
        """Record notification in Redis."""
        hour_key = f"notify:hour:{user_id}"
        day_key = f"notify:day:{user_id}"
        
        pipe = redis.pipeline()
        pipe.incr(hour_key)
        pipe.expire(hour_key, self.HOUR_TTL)
        pipe.incr(day_key)
        pipe.expire(day_key, self.DAY_TTL)
        await pipe.execute()
    
    def _check_local(self, user_id: str) -> bool:
        """Check rate limit using local cache (fallback)."""
        now = datetime.now(timezone.utc)
        hour_ago = now - timedelta(hours=1)
        day_ago = now - timedelta(days=1)
        
        if user_id not in self._local_cache:
            return True
        
        timestamps = self._local_cache[user_id]
        recent_hour = [t for t in timestamps if t > hour_ago]
        recent_day = [t for t in timestamps if t > day_ago]
        
        if len(recent_hour) >= self.MAX_PER_HOUR:
            return False
        if len(recent_day) >= self.MAX_PER_DAY:
            return False
        
        return True
    
    def _record_local(self, user_id: str):
        """Record notification in local cache (fallback)."""
        now = datetime.now(timezone.utc)
        
        if user_id not in self._local_cache:
            self._local_cache[user_id] = []
        
        self._local_cache[user_id].append(now)
        
        # Cleanup old entries
        day_ago = now - timedelta(days=1)
        self._local_cache[user_id] = [
            t for t in self._local_cache[user_id] if t > day_ago
        ]
