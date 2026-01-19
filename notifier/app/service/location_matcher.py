"""
Simple location matching for notifier.
"""

from typing import Tuple
from shared.constants import COUNTRY_CODE_MAP, CITY_ABBREVIATIONS


class NotifierLocationMatcher:
    """Simple location matcher for notifier using the same logic as API and ranker."""
    
    @staticmethod
    def check_location_match(
        user_city: str,
        user_country: str,
        opp_location: str,
        opp_type: str,
        is_big: bool = False
    ) -> bool:
        """Check if opportunity location matches user based on travel patterns."""
        # Remote opportunities always match
        if not opp_location or opp_location.lower().strip() == "remote":
            return True
        
        # No user location - only remote matches
        if not user_city:
            return False
        
        # Parse locations
        user_city_norm, user_country_norm = NotifierLocationMatcher._normalize_user_location(
            user_city, user_country
        )
        opp_city_norm, opp_country_norm = NotifierLocationMatcher._parse_location(opp_location)
        
        # Same city - always match
        if NotifierLocationMatcher._is_same_city(user_city_norm, opp_city_norm):
            return True
        
        # Apply travel pattern logic
        return NotifierLocationMatcher._check_travel_pattern(
            user_country_norm, opp_country_norm, opp_type, is_big
        )
    
    @staticmethod
    def _normalize_user_location(city: str, country: str) -> Tuple[str, str]:
        """Normalize user city and country."""
        city_norm = NotifierLocationMatcher._expand_city_abbreviation(city.strip()) if city else ""
        country_norm = NotifierLocationMatcher._normalize_country(country.strip()) if country else ""
        return city_norm.lower(), country_norm.lower()
    
    @staticmethod
    def _parse_location(location: str) -> Tuple[str, str]:
        """Parse opportunity location into city and country."""
        if not location:
            return "", ""
        
        location = NotifierLocationMatcher._normalize_location_string(location.strip())
        parts = [part.strip() for part in location.split(",")]
        
        city = NotifierLocationMatcher._expand_city_abbreviation(parts[0]) if parts else ""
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
    def _check_travel_pattern(user_country: str, opp_country: str, opp_type: str, is_big: bool) -> bool:
        """Apply travel pattern logic based on opportunity type."""
        if not opp_type:
            opp_type = "other"
        
        opp_type = opp_type.lower()
        
        if is_big:
            return True
        
        same_country = NotifierLocationMatcher._is_same_country(user_country, opp_country)
        
        if opp_type in ["events", "freelance", "contest"]:
            return same_country
        elif opp_type in ["hackathon", "job", "internship"]:
            if same_country:
                return True
            return opp_type == "job"
        elif opp_type in ["fellowship", "grant", "scholarship"]:
            return True
        else:
            return same_country
    
    @staticmethod
    def _is_same_country(country1: str, country2: str) -> bool:
        """Check if two countries are the same."""
        if not country1 or not country2:
            return False
        
        country1_norm = NotifierLocationMatcher._normalize_country(country1)
        country2_norm = NotifierLocationMatcher._normalize_country(country2)
        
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
