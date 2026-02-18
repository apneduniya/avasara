"""
User profile repository for the scraper.
"""

import logging
from typing import Set, Tuple, Optional

from sqlalchemy import select

from shared.models.users_profile import UserProfileOrm
from infra.postgres import get_db_session, get_sync_db_session

logger = logging.getLogger(__name__)


class UserProfileRepository:
    """Repository for user profile database operations."""

    async def get_unique_locations(self) -> Set[Tuple[float, float]]:
        """Get unique user locations (latitude, longitude).
        
        Returns:
            Set of unique (latitude, longitude) tuples.
            Filters out None or invalid coordinates.
        """
        async with get_db_session() as session:
            # We prioritize current_latitude/longitude, fallback to base latitude/longitude could be added if needed,
            # but user request specifically said "current lat and long".
            stmt = select(UserProfileOrm.current_latitude, UserProfileOrm.current_longitude).where(
                UserProfileOrm.current_latitude.isnot(None),
                UserProfileOrm.current_longitude.isnot(None)
            )
            result = await session.execute(stmt)
            rows = result.all()
            
            return self._parse_locations(rows)

    def get_unique_locations_sync(self) -> Set[Tuple[float, float]]:
        """Synchronous version of get_unique_locations."""
        with get_sync_db_session() as session:
            stmt = select(UserProfileOrm.current_latitude, UserProfileOrm.current_longitude).where(
                UserProfileOrm.current_latitude.isnot(None),
                UserProfileOrm.current_longitude.isnot(None)
            )
            result = session.execute(stmt)
            rows = result.all()
            
            return self._parse_locations(rows)

    def _parse_locations(self, rows) -> Set[Tuple[float, float]]:
        """Helper to parse raw rows into location tuples."""
        locations = set()
        for lat_str, lng_str in rows:
            try:
                if lat_str and lng_str:
                    lat = float(lat_str)
                    lng = float(lng_str)
                    locations.add((lat, lng))
            except (ValueError, TypeError):
                continue
        return locations
