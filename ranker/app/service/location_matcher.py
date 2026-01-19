"""
Location matching for ranker with distance checking for events/bounties.
"""

from typing import Tuple, Optional
import json
import math
import httpx
import asyncio

from shared.constants import COUNTRY_CODE_MAP, CITY_ABBREVIATIONS
from ranker.app.core.logging import logger
from infra.config import config
from infra.redis_client.client import get_redis_client


class RankerLocationMatcher:
    """
    Location matcher for ranker with distance checking for events/bounties.
    """
    
    # Distance thresholds for same-country opportunities
    MAX_DISTANCE_EVENTS_KM = 30.0  # Events/bounties within nearby cities only
    
    @staticmethod
    async def is_location_match(
        user_city: str,
        user_country: str, 
        opp_location: str,
        opp_type: str,
        is_big: bool = False
    ) -> bool:
        """
        Check if opportunity location matches user based on travel patterns.
        """
        # Remote opportunities always match
        if not opp_location or opp_location.lower().strip() == "remote":
            return True
        
        # No user location - only remote matches
        if not user_city:
            return False
        
        # Parse locations
        user_city_norm, user_country_norm = RankerLocationMatcher._normalize_user_location(
            user_city, user_country
        )
        opp_city_norm, opp_country_norm = RankerLocationMatcher._parse_location(opp_location)
        
        # Same city - always match
        if RankerLocationMatcher._is_same_city(user_city_norm, opp_city_norm):
            return True
        
        # Apply travel pattern logic with distance checking
        return await RankerLocationMatcher._check_travel_pattern_with_distance(
            user_country_norm, opp_country_norm, user_city, user_country, 
            opp_location, opp_type, is_big
        )
    
    @staticmethod
    async def _check_travel_pattern_with_distance(
        user_country: str, 
        opp_country: str, 
        user_city: str,
        user_country_full: str,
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
        same_country = RankerLocationMatcher._is_same_country(user_country, opp_country)
        
        # Travel patterns by opportunity type
        if opp_type in ["events", "freelance", "contest"]:
            # People travel within country for events/bounties/contests - check distance
            if same_country:
                return await RankerLocationMatcher._check_distance(
                    user_city, user_country_full, opp_location, RankerLocationMatcher.MAX_DISTANCE_EVENTS_KM
                )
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
    
    @staticmethod
    async def _check_distance(
        user_city: str, 
        user_country: str, 
        opp_location: str, 
        max_distance_km: float
    ) -> bool:
        """Check if opportunity is within distance threshold."""
        api_key = config.GEOAPIFY_API_KEY
        if not api_key:
            # Fallback: if no geocoding, allow same-country opportunities
            return True
        
        # Build user location string
        user_location = f"{user_city}, {user_country}" if user_country else user_city
        
        # Geocode both locations
        user_coords = await RankerLocationMatcher._geocode(user_location, api_key)
        opp_coords = await RankerLocationMatcher._geocode(opp_location, api_key)
        
        if not user_coords or not opp_coords:
            # Fallback: if geocoding fails, allow it
            return True
        
        # Calculate distance
        distance_km = RankerLocationMatcher._calculate_distance(user_coords, opp_coords)
        is_reachable = distance_km <= max_distance_km
        
        logger.debug(f"Ranker distance check: {distance_km:.1f}km <= {max_distance_km}km = {is_reachable}")
        return is_reachable
    
    @staticmethod
    async def _geocode(location: str, api_key: str) -> Optional[Tuple[float, float]]:
        """Geocode location using Geoapify API with caching."""
        if not location:
            return None
        
        # Check cache first
        cache_key = f"geocode:{location.lower().strip()}"
        cached = await RankerLocationMatcher._get_from_cache(cache_key)
        if cached:
            return cached
        
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                params = {
                    "apiKey": api_key,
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
                        await RankerLocationMatcher._set_cache(cache_key, coords)
                        return coords
                
                return None
                
        except Exception as e:
            logger.warning(f"Ranker geocoding failed for {location}: {e}")
            return None
    
    @staticmethod
    def _calculate_distance(coord1: Tuple[float, float], coord2: Tuple[float, float]) -> float:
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
    
    @staticmethod
    async def _get_from_cache(key: str) -> Optional[Tuple[float, float]]:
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
    
    @staticmethod
    async def _set_cache(key: str, coords: Tuple[float, float]) -> None:
        """Set Redis cache."""
        try:
            redis = await get_redis_client()
            if not redis:
                return
            
            cache_ttl = config.LOCATION_GEOCODE_CACHE_TTL
            data = json.dumps({"lat": coords[0], "lon": coords[1]})
            await redis.setex(key, cache_ttl, data)
        except Exception:
            pass
    
    @staticmethod
    def _normalize_user_location(city: str, country: str) -> Tuple[str, str]:
        """Normalize user city and country."""
        city_norm = RankerLocationMatcher._expand_city_abbreviation(city.strip()) if city else ""
        country_norm = RankerLocationMatcher._normalize_country(country.strip()) if country else ""
        return city_norm.lower(), country_norm.lower()
    
    @staticmethod
    def _parse_location(location: str) -> Tuple[str, str]:
        """Parse opportunity location into city and country."""
        if not location:
            return "", ""
        
        location = RankerLocationMatcher._normalize_location_string(location.strip())
        parts = [part.strip() for part in location.split(",")]
        
        city = RankerLocationMatcher._expand_city_abbreviation(parts[0]) if parts else ""
        country = parts[-1] if len(parts) > 1 else ""
        
        return city.lower(), country.lower()
    
    @staticmethod
    def _is_same_city(city1: str, city2: str) -> bool:
        """Check if two cities are the same (with fuzzy matching)."""
        if not city1 or not city2:
            return False
        
        if city1 == city2:
            return True
        
        if len(city1) >= 3 and len(city2) >= 3:
            return city1 in city2 or city2 in city1
        
        return False
    
    @staticmethod
    def _is_same_country(country1: str, country2: str) -> bool:
        """Check if two countries are the same."""
        if not country1 or not country2:
            return False
        
        country1_norm = RankerLocationMatcher._normalize_country(country1)
        country2_norm = RankerLocationMatcher._normalize_country(country2)
        
        return country1_norm == country2_norm
    
    @staticmethod
    def _normalize_country(country: str) -> str:
        """Normalize country name."""
        if not country:
            return ""
        
        country_upper = country.upper().strip()
        if country_upper in COUNTRY_CODE_MAP:
            return COUNTRY_CODE_MAP[country_upper].lower()
        
        return country.lower().strip()
    
    @staticmethod
    def _normalize_location_string(location: str) -> str:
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
    
    @staticmethod
    def _expand_city_abbreviation(city: str) -> str:
        """Expand city abbreviation."""
        if not city:
            return city
        return CITY_ABBREVIATIONS.get(city.upper(), city)
