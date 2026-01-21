"""
Diversity filter for trending opportunities.
"""

import logging
from typing import List, Dict

from shared.schemas.opportunity import OpportunitySchema

logger = logging.getLogger(__name__)


class DiversityFilter:
    """Service for applying diversity constraints to trending results."""
    
    def apply_diversity_filter(
        self, 
        opportunities: List[OpportunitySchema], 
        limit: int
    ) -> List[OpportunitySchema]:
        """
        Apply diversity constraints to prevent over-representation.
        
        Args:
            opportunities: List of opportunities sorted by trending score
            limit: Maximum number of results to return
            
        Returns:
            Filtered list with diversity constraints applied
        """
        if len(opportunities) <= limit:
            return opportunities
        
        platform_counts: Dict[str, int] = {}
        company_counts: Dict[str, int] = {}
        diverse_results: List[OpportunitySchema] = []
        
        # Calculate diversity limits
        platform_limit = max(3, limit // 5)  # Max 20% from same platform
        company_limit = max(2, limit // 8)   # Max 12.5% from same company
        
        for opp in opportunities:
            platform = opp.platform_name
            company = opp.company_name or "Unknown"
            
            platform_count = platform_counts.get(platform, 0)
            company_count = company_counts.get(company, 0)
            
            # Check diversity constraints
            if platform_count < platform_limit and company_count < company_limit:
                diverse_results.append(opp)
                platform_counts[platform] = platform_count + 1
                company_counts[company] = company_count + 1
                
                if len(diverse_results) >= limit:
                    break
        
        logger.debug(f"Applied diversity filter: {len(opportunities)} -> {len(diverse_results)}")
        return diverse_results
    
    def get_diversity_stats(self, opportunities: List[OpportunitySchema]) -> Dict[str, Dict[str, int]]:
        """Get diversity statistics for monitoring."""
        platform_counts: Dict[str, int] = {}
        company_counts: Dict[str, int] = {}
        
        for opp in opportunities:
            platform = opp.platform_name
            company = opp.company_name or "Unknown"
            
            platform_counts[platform] = platform_counts.get(platform, 0) + 1
            company_counts[company] = company_counts.get(company, 0) + 1
        
        return {
            "platforms": platform_counts,
            "companies": company_counts
        }
