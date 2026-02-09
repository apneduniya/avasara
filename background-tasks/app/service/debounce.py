"""
Debouncing service for ranking recomputation triggers.
"""

import logging
from datetime import timedelta
from typing import Dict, Optional
from infra.redis_client.client import get_redis_client
from shared.constants.timestamp import utc_now, utc_timestamp, parse_timestamp

logger = logging.getLogger(__name__)


class RankingDebounceService:
    """Service for debouncing ranking recomputation triggers."""
    
    # Debounce intervals
    PROFILE_SKILLS_DEBOUNCE = 0  # Immediate for critical changes
    PROFILE_PREFERENCES_DEBOUNCE = 300  # 5 minutes for minor changes
    FEEDBACK_DEBOUNCE = 900  # 15 minutes for feedback accumulation
    NO_RANKED_OPPORTUNITIES_DEBOUNCE = 60 * 60 * 6  # 6 hours for no ranked opportunities
    
    async def _get_redis(self):
        """Get Redis client with error handling."""
        redis = await get_redis_client()
        if not redis:
            logger.warning("Redis not available")
        return redis
    
    async def should_trigger_recompute(
        self, 
        user_id: str, 
        trigger_type: str,
        change_type: Optional[str] = None
    ) -> bool:
        """
        Check if recompute should be triggered based on debouncing rules.
        
        Args:
            user_id: User ID
            trigger_type: Type of trigger ('profile_change', 'feedback', 'no_ranked_opportunities')
            change_type: For profile_change: 'skills' or 'preferences'
            
        Returns:
            True if recompute should be triggered, False if debounced
        """
        try:
            redis = await self._get_redis()
            if not redis:
                return True
            
            # Determine debounce interval
            if trigger_type == "profile_change":
                if change_type == "skills":
                    debounce_seconds = self.PROFILE_SKILLS_DEBOUNCE
                else:
                    debounce_seconds = self.PROFILE_PREFERENCES_DEBOUNCE
            elif trigger_type == "feedback":
                debounce_seconds = self.FEEDBACK_DEBOUNCE
            elif trigger_type == "no_ranked_opportunities":
                debounce_seconds = self.NO_RANKED_OPPORTUNITIES_DEBOUNCE
            else:
                # Unknown trigger type, allow immediately
                return True
            
            # No debouncing needed
            if debounce_seconds == 0:
                return True
            
            # Check last trigger time
            cache_key = f"ranking_debounce:{user_id}:{trigger_type}"
            last_trigger = await redis.get(cache_key)
            
            if last_trigger is None:
                # First trigger, allow and set debounce
                await redis.setex(cache_key, debounce_seconds, str(utc_timestamp()))
                return True
            
            # Check if debounce period has passed
            last_trigger_str = last_trigger.decode() if isinstance(last_trigger, bytes) else str(last_trigger)
            last_trigger_time = parse_timestamp(float(last_trigger_str))
            time_since_last = utc_now() - last_trigger_time
            
            if time_since_last.total_seconds() >= debounce_seconds:
                # Debounce period passed, allow and reset
                await redis.setex(cache_key, debounce_seconds, str(utc_timestamp()))
                return True
            else:
                # Still in debounce period, reject
                logger.debug(
                    f"Debouncing recompute for user {user_id}, "
                    f"trigger {trigger_type}, "
                    f"time_since_last: {time_since_last.total_seconds()}s"
                )
                return False
                
        except Exception as e:
            logger.error(f"Error checking debounce for user {user_id}: {e}")
            # On error, allow trigger to be safe
            return True
    
    async def clear_debounce(self, user_id: str, trigger_type: str) -> None:
        """Clear debounce for a user and trigger type."""
        try:
            redis = await self._get_redis()
            if not redis:
                return
                
            cache_key = f"ranking_debounce:{user_id}:{trigger_type}"
            await redis.delete(cache_key)
        except Exception as e:
            logger.error(f"Error clearing debounce for user {user_id}: {e}")
    
    async def get_pending_recomputes(self) -> Dict[str, list]:
        """Get all pending recompute requests (for monitoring)."""
        try:
            redis = await self._get_redis()
            if not redis:
                return {}
                
            keys = await redis.keys("ranking_debounce:*")
            pending = {}
            
            for key in keys:
                key_str = key.decode() if isinstance(key, bytes) else str(key)
                parts = key_str.split(":")
                if len(parts) >= 3:
                    user_id = parts[1]
                    trigger_type = parts[2]
                    
                    if trigger_type not in pending:
                        pending[trigger_type] = []
                    pending[trigger_type].append(user_id)
            
            return pending
        except Exception as e:
            logger.error(f"Error getting pending recomputes: {e}")
            return {}
