"""
Format resolver for selecting notification formatters based on platform and A/B testing.
"""

import logging
import os
from typing import Optional, List

from infra.config import config
from app.formatters.base import BaseOpportunityFormatter


logger = logging.getLogger(__name__)


class FormatResolver:
    """Resolves the appropriate formatter based on platform and A/B testing."""
    
    def __init__(self, formatters: Optional[List[BaseOpportunityFormatter]] = None):
        """
        Initialize the format resolver.
        
        Args:
            formatters: List of formatter instances to register. If None, will be set by caller.
        """
        self._formatters: List[BaseOpportunityFormatter] = formatters or []
    
    def register(self, formatter: BaseOpportunityFormatter) -> None:
        """Register a formatter instance."""
        self._formatters.append(formatter)
        logger.debug(f"Registered formatter: {formatter.format_id} for platforms: {formatter.supported_platforms}")
    
    def _resolve_variant(self, user_id: Optional[str] = None) -> str:
        """
        Resolve format variant for A/B testing.
        
        Priority:
        1. NOTIFICATION_FORMAT_OVERRIDE env var (for testing)
        2. NOTIFICATION_FORMAT_AB_ENABLED=true with user_id hash (50/50 split)
        3. NOTIFICATION_FORMAT_DEFAULT env var (default: "compact")
        
        Args:
            user_id: User ID for deterministic A/B assignment
        
        Returns:
            Format variant ID ("compact" or "rich")
        """
        # 1. Check override (for testing)
        override = config.NOTIFICATION_FORMAT_OVERRIDE
        if override:
            logger.debug(f"Using format override: {override}")
            return override
        
        # 2. Check A/B enabled
        ab_enabled = config.NOTIFICATION_FORMAT_AB_ENABLED
        if ab_enabled and user_id:
            # Deterministic 50/50 split based on user_id hash
            variant = "rich" if hash(user_id) % 2 == 1 else "compact"
            logger.debug(f"A/B enabled: user {user_id} assigned to {variant}")
            return variant
        
        # 3. Default
        default = config.NOTIFICATION_FORMAT_DEFAULT
        return default
    
    def get_formatter(
        self,
        platform: str,
        user_id: Optional[str] = None
    ) -> BaseOpportunityFormatter:
        """
        Get the appropriate formatter for the given platform.
        
        Args:
            platform: Platform name ("telegram", "whatsapp", etc.)
            user_id: Optional user ID for A/B testing
        
        Returns:
            BaseOpportunityFormatter instance
        
        Raises:
            ValueError: If no formatter found for the platform
        """
        if not self._formatters:
            raise ValueError("No formatters registered")
        
        # Resolve variant for A/B testing
        format_variant = self._resolve_variant(user_id)
        
        # Filter by platform support
        platform_formatters = [
            f for f in self._formatters
            if platform in f.supported_platforms
        ]
        
        if not platform_formatters:
            raise ValueError(f"No formatters found for platform: {platform}")
        
        # Try to find formatter matching the variant
        variant_formatter = next(
            (f for f in platform_formatters if f.format_id == format_variant),
            None
        )
        
        if variant_formatter:
            logger.debug(f"Selected formatter: {variant_formatter.format_id} for platform: {platform}")
            return variant_formatter
        
        # Fallback to first available formatter
        logger.debug(f"Variant {format_variant} not available, using first formatter: {platform_formatters[0].format_id}")
        return platform_formatters[0]
    
    def get_variant_info(self, user_id: Optional[str] = None) -> tuple[str, bool]:
        """
        Get format variant information for tracking.
        
        Args:
            user_id: Optional user ID for A/B testing
        
        Returns:
            tuple[str, bool]: (format_variant, is_ab_test)
                - format_variant: The variant ID ("compact", "rich", etc.)
                - is_ab_test: Whether this is part of an A/B test
        """
        override = config.NOTIFICATION_FORMAT_OVERRIDE
        ab_enabled = config.NOTIFICATION_FORMAT_AB_ENABLED
        
        if override:
            # Override is not an A/B test (it's manual testing)
            return override, False
        
        if ab_enabled and user_id:
            # A/B test is enabled and we have user_id
            variant = self._resolve_variant(user_id)
            return variant, True
        
        # Default - not an A/B test
        default = config.NOTIFICATION_FORMAT_DEFAULT
        return default, False
