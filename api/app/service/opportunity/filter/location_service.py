"""
Location filter service with travel patterns and distance-based filtering.
"""

from typing import Optional, List, Tuple
import time
import json
import math
import httpx

from app.core.logging import logger
from infra.config import config
from infra.redis_client.client import get_redis_client
from shared.constants import COUNTRY_CODE_MAP, CITY_ABBREVIATIONS
from shared.schemas.opportunity import OpportunitySchema


class LocationFilterService:
    """
    Service that provides location filtering based on travel patterns and distance.
    """
    
    # Distance thresholds for same-country opportunities
    MAX_DISTANCE_EVENTS_KM = 30.0  # Events/bounties within nearby cities only
    
    def __init__(self):
        self.api_key = config.GEOAPIFY_API_KEY
        self.cache_ttl = config.LOCATION_GEOCODE_CACHE_TTL
        logger.debug("Initialized LocationFilterService with geocoding")
    
    async def filter_opportunities(
        self,
        opportunities: List[OpportunitySchema],
        user_location: str,
        user_id: Optional[str] = None
    ) -> List[OpportunitySchema]:
        """
        Filter opportunities based on user location and travel patterns.
        """
        if not opportunities:
            return opportunities
        
        original_count = len(opportunities)
        filter_start = time.time()
        
        # Parse user location once
        user_city, user_country = self._parse_location(user_location)
        
        # Geocode user location once for distance calculations
        user_coords = None
        if self.api_key and user_city:
            user_coords = await self._geocode(user_location)
        
        # Filter opportunities
        filtered_opportunities = []
        for opp in opportunities:
            if await self._is_reachable(user_city, user_country, user_coords, opp):
                filtered_opportunities.append(opp)
        
        filter_time = time.time() - filter_start
        logger.info(
            f"📍 Location Filter | "
            f"User location: {user_location} | "
            f"Filtered: {original_count} -> {len(filtered_opportunities)} | "
            f"Duration: {filter_time:.3f}s"
        )
        
        return filtered_opportunities
    
    async def _is_reachable(self, user_city: str, user_country: str, user_coords: Optional[Tuple[float, float]], opp: OpportunitySchema) -> bool:
        """Check if opportunity is reachable based on travel patterns."""
        opp_location = opp.location or ""
        
        # Remote opportunities always reachable
        if not opp_location or opp_location.lower().strip() == "remote":
            return True
        
        # No user location - only remote
        if not user_city:
            return False
        
        # Parse opportunity location
        opp_city, opp_country = self._parse_location(opp_location)
        
        # Same city - always reachable
        if self._is_same_city(user_city, opp_city):
            return True
        
        # Apply travel pattern logic with distance checking
        return await self._check_travel_pattern_with_distance(
            user_country, opp_country, user_coords, opp_location, 
            opp.opportunity_type or "", opp.is_big or False
        )
    
    async def _check_travel_pattern_with_distance(
        self, 
        user_country: str, 
        opp_country: str, 
        user_coords: Optional[Tuple[float, float]],
        opp_location: str,
        opp_type: str, 
        is_big: bool
    ) -> bool:
        """Apply travel pattern logic with distance checking for same-country opportunities."""
        opp_type = opp_type.lower()
        
        # Big opportunities - international travel
        if is_big:
            return True
        
        # Same country check
        same_country = self._is_same_country(user_country, opp_country)
        
        # Travel patterns by opportunity type
        if opp_type in ["events", "freelance", "contest"]:
            # People travel within country for events/bounties/contests - check distance
            if same_country:
                return await self._check_distance(user_coords, opp_location, self.MAX_DISTANCE_EVENTS_KM)
            else:
                return False
        
        elif opp_type in ["hackathon", "job", "internship"]:
            # People travel within country for hackathons/jobs/internships
            if same_country:
                return True  # No distance limit for jobs/hackathons in same country
            # Jobs can be international
            return opp_type == "job"
        
        elif opp_type in ["fellowship", "grant", "scholarship"]:
            # High-value opportunities - international travel common
            return True
        
        else:
            # Default: same country only
            return same_country
    
    async def _check_distance(
        self, 
        user_coords: Optional[Tuple[float, float]], 
        opp_location: str, 
        max_distance_km: float
    ) -> bool:
        """Check if opportunity is within distance threshold."""
        if not user_coords or not self.api_key:
            # Fallback: if no geocoding, allow same-country opportunities
            return True
        
        # Geocode opportunity location
        opp_coords = await self._geocode(opp_location)
        if not opp_coords:
            # Fallback: if geocoding fails, allow it
            return True
        
        # Calculate distance
        distance_km = self._calculate_distance(user_coords, opp_coords)
        is_reachable = distance_km <= max_distance_km
        
        logger.debug(f"Distance check: {distance_km:.1f}km <= {max_distance_km}km = {is_reachable}")
        return is_reachable
    
    async def _geocode(self, location: str) -> Optional[Tuple[float, float]]:
        """Geocode location using Geoapify API with caching."""
        if not self.api_key or not location:
            return None
        
        # Check cache first
        cache_key = f"geocode:{location.lower().strip()}"
        cached = await self._get_from_cache(cache_key)
        if cached:
            return cached
        
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                params = {
                    "apiKey": self.api_key,
                    "text": location,
                    "limit": 1,
                    "type": "city",
                }
                
                response = await client.get(
                    "https://api.geoapify.com/v1/geocode/search",
                    params=params
                )
                response.raise_for_status()
                data = response.json()
                
                features = data.get("features", [])
                if features:
                    feature = features[0]
                    coordinates = feature.get("geometry", {}).get("coordinates")
                    if coordinates and len(coordinates) >= 2:
                        coords = (float(coordinates[1]), float(coordinates[0]))  # lat, lon
                        await self._set_cache(cache_key, coords)
                        return coords
                
                return None
                
        except Exception as e:
            logger.warning(f"Geocoding failed for {location}: {e}")
            return None
    
    def _calculate_distance(self, coord1: Tuple[float, float], coord2: Tuple[float, float]) -> float:
        """Calculate distance using Haversine formula."""
        lat1, lon1 = coord1
        lat2, lon2 = coord2
        
        R = 6371.0  # Earth radius in km
        
        lat1_rad = math.radians(lat1)
        lat2_rad = math.radians(lat2)
        delta_lat = math.radians(lat2 - lat1)
        delta_lon = math.radians(lon2 - lon1)
        
        a = (
            math.sin(delta_lat / 2) ** 2 +
            math.cos(lat1_rad) * math.cos(lat2_rad) * math.sin(delta_lon / 2) ** 2
        )
        c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
        
        return R * c
    
    async def _get_from_cache(self, key: str) -> Optional[Tuple[float, float]]:
        """Get from Redis cache."""
        try:
            redis = await get_redis_client()
            if not redis:
                return None
            
            cached = await redis.get(key)
            if cached:
                data = json.loads(cached)
                return (data["lat"], data["lon"])
        except Exception:
            pass
        return None
    
    async def _set_cache(self, key: str, coords: Tuple[float, float]) -> None:
        """Set Redis cache."""
        try:
            redis = await get_redis_client()
            if not redis:
                return
            
            data = json.dumps({"lat": coords[0], "lon": coords[1]})
            await redis.setex(key, self.cache_ttl, data)
        except Exception:
            pass
    
    def _parse_location(self, location: str) -> Tuple[str, str]:
        """Parse location into city and country."""
        if not location:
            return "", ""
        
        location = self._normalize_location(location.strip())
        parts = [part.strip() for part in location.split(",")]
        
        city = self._expand_city_abbreviation(parts[0]) if parts else ""
        country = parts[-1] if len(parts) > 1 else ""
        
        return city.lower(), country.lower()
    
    def _is_same_city(self, city1: str, city2: str) -> bool:
        """Check if two cities are the same (with fuzzy matching)."""
        if not city1 or not city2:
            return False
        
        if city1 == city2:
            return True
        
        if len(city1) >= 3 and len(city2) >= 3:
            return city1 in city2 or city2 in city1
        
        return False
    
    def _is_same_country(self, country1: str, country2: str) -> bool:
        """Check if two countries are the same."""
        if not country1 or not country2:
            return False
        
        country1_norm = self._normalize_country(country1)
        country2_norm = self._normalize_country(country2)
        
        return country1_norm == country2_norm
    
    def _normalize_country(self, country: str) -> str:
        """Normalize country name."""
        if not country:
            return ""
        
        country_upper = country.upper().strip()
        if country_upper in COUNTRY_CODE_MAP:
            return COUNTRY_CODE_MAP[country_upper].lower()
        
        return country.lower().strip()
    
    def _normalize_location(self, location: str) -> str:
        """Normalize location string."""
        if not location:
            return location
        
        parts = [part.strip() for part in location.split(",")]
        if len(parts) >= 2:
            city = parts[0]
            country = parts[-1].upper()
            if country in COUNTRY_CODE_MAP:
                country = COUNTRY_CODE_MAP[country]
                return f"{city}, {country}"
        
        return location
    
    def _expand_city_abbreviation(self, city: str) -> str:
        """Expand city abbreviation."""
        if not city:
            return city
        return CITY_ABBREVIATIONS.get(city.upper(), city)
