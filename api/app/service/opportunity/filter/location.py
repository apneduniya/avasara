"""
Location-based opportunity filter.

Determines if users can reasonably reach opportunity locations by:
- Geocoding locations using Geoapify API (3k requests/day, 5 req/s)
- Calculating distances using Haversine formula
- Applying context-aware distance thresholds
- Caching geocoding results in Redis
"""

import json
import math
from typing import Optional, Tuple
import httpx

from app.core.logging import logger
from infra.config import config
from infra.redis_client.client import get_redis_client
from app.helpers.constants import COUNTRY_CODE_MAP, CITY_ABBREVIATIONS


class LocationFilter:
    """
    Filter opportunities based on user location reachability.
    
    Uses geocoding to calculate distances and applies intelligent thresholds
    based on opportunity type and location context.
    """
    
    # Distance thresholds in kilometers
    MAX_DISTANCE_SAME_CITY = 0  # Same city/metro area
    MAX_DISTANCE_NEARBY = 50.0  # Nearby cities (default)
    MAX_DISTANCE_REGIONAL = 100.0  # Regional travel for high-value opportunities
    
    # Opportunity types that might be worth traveling further for
    HIGH_VALUE_TYPES = {"events", "hackathon", "fellowship", "grant"}
    
    # Geoapify API endpoint
    GEOCODE_API_URL = "https://api.geoapify.com/v1/geocode/search"
    
    def __init__(self, api_key: Optional[str] = None, max_distance_km: Optional[float] = None):
        """
        Initialize location filter.
        
        Args:
            api_key: Geoapify API key (defaults to config value)
            max_distance_km: Default maximum distance threshold in kilometers (defaults to config value)
        """
        self.api_key = api_key or config.GEOAPIFY_API_KEY
        self.max_distance_km = max_distance_km if max_distance_km is not None else config.LOCATION_FILTER_MAX_DISTANCE_KM
        self.cache_ttl = config.LOCATION_GEOCODE_CACHE_TTL
        
        if not self.api_key:
            logger.warning(
                "LocationFilter initialized without Geoapify API key. "
                "Geocoding will be disabled - only string matching will be used."
            )
        else:
            logger.debug(
                f"Initialized LocationFilter with max_distance={self.max_distance_km}km, "
                f"cache_ttl={self.cache_ttl}s, API key configured"
            )
    
    async def is_reachable(
        self,
        user_location: Optional[str],
        opp_location: Optional[str],
        opp_type: Optional[str] = None,
        user_coords: Optional[Tuple[float, float]] = None
    ) -> bool:
        """
        Determine if an opportunity location is reachable from user location.
        
        Compares at city level - same city always allowed, different cities checked by distance.
        
        Args:
            user_location: User's location string (e.g., "Kolkata, India" or "Howrah, IN")
            opp_location: Opportunity location string (e.g., "Mumbai, India" or "remote")
            opp_type: Opportunity type (used for context-aware thresholds)
            user_coords: Pre-geocoded user coordinates (lat, lon) to avoid redundant geocoding
            
        Returns:
            True if location is reachable, False otherwise.
            Returns True if location data is missing (fail-open approach).
        """
        # Remote opportunities always pass
        if not opp_location or opp_location.lower().strip() == "remote":
            return True
        
        # If user location is missing, include opportunity (don't filter)
        if not user_location or not user_location.strip():
            logger.debug("User location missing, including opportunity")
            return True
        
        # Normalize locations
        user_location_normalized = self._normalize_location(user_location.strip())
        opp_location_normalized = self._normalize_location(opp_location.strip())
        
        # Expand abbreviations in location strings for geocoding
        user_location_expanded = self._expand_location_abbreviations(user_location_normalized)
        opp_location_expanded = self._expand_location_abbreviations(opp_location_normalized)
        
        # Extract city names for comparison (abbreviations will be expanded)
        user_city = self._extract_city(user_location_expanded)
        opp_city = self._extract_city(opp_location_expanded)
        
        # Same city check (primary filter - no geocoding needed)
        if self._is_same_city_name(user_city, opp_city):
            logger.debug(f"Same city match: {user_city} == {opp_city}")
            return True
        
        # Different cities - check distance using geocoding
        # Use expanded locations (with full city names instead of abbreviations)
        try:
            # Only geocode user location if not provided (optimization: geocode once, reuse for all opportunities)
            if user_coords is None:
                user_coords = await self._geocode(user_location_expanded)
            opp_coords = await self._geocode(opp_location_expanded)
            
            if not user_coords or not opp_coords:
                # Fallback: if geocoding fails, be conservative and allow it
                logger.warning(
                    f"Geocoding failed for user={user_location_expanded} or opp={opp_location_expanded}, "
                    f"allowing opportunity (fail-open)"
                )
                return True
            
            # Calculate distance
            distance_km = self._calculate_distance(user_coords, opp_coords)
            
            # Get threshold based on opportunity type
            max_distance = self._get_max_distance_for_type(opp_type)
            
            is_reachable = distance_km <= max_distance
            
            logger.debug(
                f"City-level check: user_city={user_city}, opp_city={opp_city}, "
                f"distance={distance_km:.2f}km, threshold={max_distance}km, "
                f"reachable={is_reachable} (user_loc={user_location_expanded}, opp_loc={opp_location_expanded})"
            )
            
            return is_reachable
            
        except Exception as e:
            logger.warning(
                f"Error checking location reachability: {e}, including opportunity (fail-open)"
            )
            # Fail open: include opportunity if filtering fails
            return True
    
    def _expand_location_abbreviations(self, location: str) -> str:
        """
        Expand city abbreviations in a full location string.
        
        Args:
            location: Location string (e.g., "SF, US" or "Bengaluru, India")
            
        Returns:
            Location string with abbreviations expanded (e.g., "San Francisco, US")
        """
        if not location:
            return location
        
        parts = [part.strip() for part in location.split(",")]
        if not parts:
            return location
        
        # Expand city abbreviation (first part)
        city = parts[0]
        expanded_city = self._expand_city_abbreviation(city)
        
        # Reconstruct location string
        if len(parts) > 1:
            return f"{expanded_city}, {', '.join(parts[1:])}"
        return expanded_city
    
    def _normalize_location(self, location: str) -> str:
        """
        Normalize location string by expanding country codes and improving format.
        
        Args:
            location: Location string to normalize
            
        Returns:
            Normalized location string
        """
        if not location:
            return location
        
        # Split by comma to handle "City, Country" format
        parts = [part.strip() for part in location.split(",")]
        
        if len(parts) >= 2:
            city = parts[0]
            country = parts[-1].upper()  # Last part is usually country
            
            # Expand country code to full name if it's a known code
            if country in COUNTRY_CODE_MAP:
                country = COUNTRY_CODE_MAP[country]
                return f"{city}, {country}"
        
        return location
    
    def _expand_city_abbreviation(self, city: str) -> str:
        """
        Expand city abbreviation to full name if known.
        
        Args:
            city: City name or abbreviation (e.g., "SF" or "sf")
            
        Returns:
            Full city name if abbreviation found, otherwise original city name
        """
        if not city:
            return city
        
        city_upper = city.upper()
        return CITY_ABBREVIATIONS.get(city_upper, city)
    
    def _extract_city(self, location: str) -> str:
        """
        Extract city name from location string and expand abbreviations.
        
        Args:
            location: Location string (e.g., "Kolkata, India" or "SF, US" or "Howrah, IN")
            
        Returns:
            City name (normalized to lowercase, abbreviations expanded)
        """
        if not location:
            return ""
        
        # Extract city (first part before comma)
        city = location.split(",")[0].strip()
        
        # Expand abbreviation if it's a known one
        city = self._expand_city_abbreviation(city)
        
        return city.lower()
    
    def _is_same_city_name(self, city1: str, city2: str) -> bool:
        """
        Check if two city names refer to the same city.
        
        Args:
            city1: First city name (normalized)
            city2: Second city name (normalized)
            
        Returns:
            True if cities are the same
        """
        if not city1 or not city2:
            return False
        
        # Exact match
        if city1 == city2:
            return True
        
        # Check if one contains the other (handles variations like "New York" vs "New York City")
        if city1 in city2 or city2 in city1:
            # Only match if the shorter name is at least 3 characters (avoid false matches)
            shorter = min(len(city1), len(city2))
            if shorter >= 3:
                return True
        
        return False
    
    async def _geocode(self, location: str) -> Optional[Tuple[float, float]]:
        """
        Geocode a location string to coordinates (lat, lon) using Geoapify API.
        
        Uses Redis cache to minimize API calls.
        Optimized for city-level geocoding per Geoapify docs:
        https://apidocs.geoapify.com/docs/geocoding/forward-geocoding/
        
        Args:
            location: Location string to geocode (e.g., "Kolkata, India")
            
        Returns:
            Tuple of (latitude, longitude) or None if geocoding fails
        """
        if not self.api_key:
            logger.warning(
                "Geoapify API key not configured (GEOAPIFY_API_KEY env var missing), "
                "skipping geocoding. Location filtering will use string matching only."
            )
            return None
        
        # Skip geocoding for very short/ambiguous locations (likely to fail)
        location_clean = location.strip()
        if len(location_clean) <= 2:
            logger.debug(f"Skipping geocoding for very short location: {location_clean}")
            return None
        
        # Check cache first
        cache_key = f"geocode:{location_clean.lower()}"
        cached = await self._get_from_cache(cache_key)
        if cached:
            logger.debug(f"Cache hit for geocoding: {location_clean}")
            return cached
        
        # Extract city and country for structured geocoding
        city, country, country_code = self._parse_location(location_clean)
        
        # Geocode via API - try multiple strategies
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                # Strategy 1: Try structured parameters (city + country) - more accurate
                if city and country:
                    params = {
                        "apiKey": self.api_key,
                        "city": city,
                        "country": country,
                        "limit": 1,
                        "type": "city",
                    }
                    response = await client.get(self.GEOCODE_API_URL, params=params)
                    response.raise_for_status()
                    data = response.json()
                    features = data.get("features", [])
                    
                    if features:
                        logger.debug(f"Geocoded {location_clean} using structured params (city+country)")
                        return await self._extract_coords_from_features(features, location_clean, cache_key)
                
                # Strategy 2: Try free-form text with country filter
                params = {
                    "apiKey": self.api_key,
                    "text": location_clean,
                    "limit": 1,
                    "type": "city",
                }
                
                if country_code:
                    params["filter"] = f"countrycode:{country_code.lower()}"
                
                response = await client.get(self.GEOCODE_API_URL, params=params)
                response.raise_for_status()
                data = response.json()
                features = data.get("features", [])
                
                if features:
                    logger.debug(f"Geocoded {location_clean} using free-form text with country filter")
                    return await self._extract_coords_from_features(features, location_clean, cache_key)
                
                # Strategy 3: Try without type restriction
                logger.debug(f"Retrying geocoding for {location_clean} without type=city filter")
                params.pop("type", None)
                response = await client.get(self.GEOCODE_API_URL, params=params)
                response.raise_for_status()
                data = response.json()
                features = data.get("features", [])
                
                if features:
                    logger.debug(f"Geocoded {location_clean} without type filter")
                    return await self._extract_coords_from_features(features, location_clean, cache_key)
                
                # Strategy 4: Try city name only (without country)
                if city and city != location_clean:
                    logger.debug(f"Retrying geocoding for {location_clean} using city name only: {city}")
                    params_city_only = {
                        "apiKey": self.api_key,
                        "text": city,
                        "limit": 1,
                    }
                    if country_code:
                        params_city_only["filter"] = f"countrycode:{country_code.lower()}"
                    
                    response = await client.get(self.GEOCODE_API_URL, params=params_city_only)
                    response.raise_for_status()
                    data = response.json()
                    features = data.get("features", [])
                    
                    if features:
                        logger.debug(f"Geocoded {location_clean} using city name only")
                        return await self._extract_coords_from_features(features, location_clean, cache_key)
                
                # All strategies failed
                if self.api_key:
                    logger.warning(
                        f"No geocoding results for location: {location_clean} "
                        f"(tried structured params, free-form text, city-only, with/without type filter)"
                    )
                else:
                    logger.warning(f"No geocoding results for location: {location_clean} (API key not configured)")
                return None
                
        except httpx.HTTPStatusError as e:
            error_detail = ""
            if e.response.status_code == 401:
                error_detail = " - Invalid API key"
            elif e.response.status_code == 429:
                error_detail = " - Rate limit exceeded (5 req/s), consider increasing cache TTL"
            elif e.response.status_code == 400:
                try:
                    error_body = e.response.json()
                    error_detail = f" - {error_body.get('message', 'Bad request')}"
                except:
                    error_detail = " - Bad request"
            
            logger.error(
                f"HTTP error geocoding {location_clean}: {e.response.status_code}{error_detail}"
            )
            return None
        except httpx.RequestError as e:
            logger.error(f"Request error geocoding {location_clean}: {e}")
            return None
        except Exception as e:
            logger.error(f"Unexpected error geocoding {location_clean}: {e}", exc_info=True)
            return None
    
    def _parse_location(self, location: str) -> tuple[Optional[str], Optional[str], Optional[str]]:
        """
        Parse location string into city, country name, and country code.
        
        Args:
            location: Location string (e.g., "Howrah, India" or "Kolkata, IN")
            
        Returns:
            Tuple of (city, country_name, country_code)
        """
        if not location:
            return None, None, None
        
        parts = [part.strip() for part in location.split(",")]
        city = parts[0] if parts else None
        
        if len(parts) < 2:
            return city, None, None
        
        country_part = parts[-1].strip()
        country_code = None
        country_name = None
        
        # Check if it's a country code
        if len(country_part) == 2:
            country_code = country_part.upper()
            country_name = COUNTRY_CODE_MAP.get(country_code)
        else:
            # It's a country name - find the code
            country_name = country_part
            for code, name in COUNTRY_CODE_MAP.items():
                if name.lower() == country_part.lower():
                    country_code = code
                    break
        
        return city, country_name, country_code
    
    async def _extract_coords_from_features(
        self,
        features: list,
        location: str,
        cache_key: str
    ) -> Optional[Tuple[float, float]]:
        """
        Extract coordinates from Geoapify features array and cache result.
        
        Args:
            features: Features array from Geoapify API response
            location: Original location string (for logging)
            cache_key: Cache key for storing result
            
        Returns:
            Tuple of (latitude, longitude) or None if invalid
        """
        if not features:
            return None
        
        feature = features[0]
        geometry = feature.get("geometry", {})
        coordinates = geometry.get("coordinates")
        
        if not coordinates or len(coordinates) < 2:
            logger.warning(f"Invalid geocoding result for location: {location}")
            return None
        
        # Geoapify GeoJSON format returns coordinates in [lon, lat] format
        lon, lat = coordinates[0], coordinates[1]
        
        # Validate coordinates are reasonable
        if not (-180 <= lon <= 180) or not (-90 <= lat <= 90):
            logger.warning(f"Invalid coordinate values for location: {location}")
            return None
        
        coords = (float(lat), float(lon))
        
        # Optional: Check confidence level (per Geoapify docs)
        properties = feature.get("properties", {})
        rank = properties.get("rank", {})
        confidence = rank.get("confidence", 0)
        
        if confidence < 0.2:  # Very low confidence
            logger.debug(f"Low confidence ({confidence:.2f}) for location: {location}, but using result")
        
        # Cache the result
        await self._set_cache(cache_key, coords)
        
        logger.debug(f"Geocoded {location} to {coords} (confidence: {confidence:.2f})")
        return coords
    
    def _extract_country_code(self, location: str) -> Optional[str]:
        """
        Extract ISO country code from location string.
        
        Args:
            location: Location string (e.g., "Kolkata, India" or "Mumbai, IN")
            
        Returns:
            ISO country code (2-letter) or None if not found
        """
        if not location:
            return None
        
        # Split by comma and check last part
        parts = [part.strip() for part in location.split(",")]
        if len(parts) < 2:
            return None
        
        country_part = parts[-1].upper()
        
        # Check if it's a 2-letter ISO code
        if len(country_part) == 2 and country_part in COUNTRY_CODE_MAP:
            return country_part
        
        # Check if it's a country name that maps to a code
        country_lower = country_part.lower()
        for code, name in COUNTRY_CODE_MAP.items():
            if name.lower() == country_lower:
                return code
        
        return None
    
    def _calculate_distance(
        self,
        coord1: Tuple[float, float],
        coord2: Tuple[float, float]
    ) -> float:
        """
        Calculate distance between two coordinates using Haversine formula.
        
        Args:
            coord1: Tuple of (latitude, longitude) for first location
            coord2: Tuple of (latitude, longitude) for second location
            
        Returns:
            Distance in kilometers
        """
        lat1, lon1 = coord1
        lat2, lon2 = coord2
        
        # Earth radius in kilometers
        R = 6371.0
        
        # Convert to radians
        lat1_rad = math.radians(lat1)
        lat2_rad = math.radians(lat2)
        delta_lat = math.radians(lat2 - lat1)
        delta_lon = math.radians(lon2 - lon1)
        
        # Haversine formula
        a = (
            math.sin(delta_lat / 2) ** 2 +
            math.cos(lat1_rad) * math.cos(lat2_rad) * math.sin(delta_lon / 2) ** 2
        )
        c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
        distance = R * c
        
        return distance
    
    def _get_max_distance_for_type(self, opp_type: Optional[str]) -> float:
        """
        Get maximum distance threshold based on opportunity type.
        
        Args:
            opp_type: Opportunity type string
            
        Returns:
            Maximum distance in kilometers
        """
        if not opp_type:
            return self.max_distance_km
        
        opp_type_lower = opp_type.lower()
        
        # High-value opportunities might be worth traveling further
        if opp_type_lower in self.HIGH_VALUE_TYPES:
            return max(self.max_distance_km, self.MAX_DISTANCE_REGIONAL)
        
        return self.max_distance_km
    
    async def _get_from_cache(self, key: str) -> Optional[Tuple[float, float]]:
        """Get geocoding result from Redis cache."""
        try:
            redis = await get_redis_client()
            if not redis:
                return None
            
            cached = await redis.get(key)
            if cached:
                data = json.loads(cached)
                return (data["lat"], data["lon"])
        except Exception as e:
            logger.debug(f"Cache read error for {key}: {e}")
        return None
    
    async def _set_cache(self, key: str, coords: Tuple[float, float]) -> None:
        """Store geocoding result in Redis cache."""
        try:
            redis = await get_redis_client()
            if not redis:
                return
            
            data = json.dumps({"lat": coords[0], "lon": coords[1]})
            await redis.setex(key, self.cache_ttl, data)
        except Exception as e:
            logger.debug(f"Cache write error for {key}: {e}")

