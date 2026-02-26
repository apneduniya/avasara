"""
Geoapify API Client

Provides async geocoding capabilities using Geoapify API.
Features:
- Async API calls using httpx
- In-memory caching
"""

import time
import logging
from typing import Dict, Tuple, Optional
import httpx
import json

from infra.config import config

logger = logging.getLogger(__name__)

class GeoapifyClient:
    """
    Async Geoapify client with geocoding and caching support.
    """
    
    _cache: Dict[str, Dict] = {}
    cache_ttl: int = config.LOCATION_GEOCODE_CACHE_TTL
    
    def __init__(self):
        """Initialize the Geoapify client."""
        self.api_key = config.GEOAPIFY_API_KEY
        self.base_url = "https://api.geoapify.com/v1/geocode/search"
        self.timeout = 10.0

    async def geocode(self, location: str) -> Optional[Tuple[float, float]]:
        """
        Geocode a location string into coordinates.
        
        Args:
            location: The string location to geocode (e.g., 'San Francisco, CA')
            
        Returns:
            Tuple of (latitude, longitude) if successful, None otherwise
        """
        if not location or not self.api_key:
            return None
            
        normalized_location = location.lower().strip()
        
        # Check cache first
        if normalized_location in self._cache:
            cached_item = self._cache[normalized_location]
            age = time.time() - cached_item['timestamp']
            
            if age < self.cache_ttl:
                logger.debug(f"Geoapify cache HIT for '{location}'")
                return cached_item['coords']
        
        # Fetch from API
        try:
            logger.debug(f"Geoapify cache MISS for '{location}', fetching from API.")
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.get(
                    self.base_url,
                    params={
                        "apiKey": self.api_key,
                        "text": location,
                        "limit": 1,
                        "format": "json"
                    }
                )
                response.raise_for_status()
                data = response.json()
                results = data.get("results", [])
                
                if results:
                    result = results[0]
                    coords = (float(result.get("lat")), float(result.get("lon")))
                    
                    # Store in cache
                    self._cache[normalized_location] = {
                        'coords': coords,
                        'timestamp': time.time()
                    }
                    return coords
                    
        except Exception as e:
            logger.warning(f"Geoapify geocoding failed for '{location}': {e}")
            
        return None
    
    @classmethod
    def clear_cache(cls):
        """Clear the geocoding cache."""
        cls._cache.clear()
        logger.info("Geoapify client cache cleared")

geoapify_client = GeoapifyClient()
