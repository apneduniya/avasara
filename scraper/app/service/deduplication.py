import re
import logging
from typing import Optional, List, Tuple
from rapidfuzz import fuzz
from shared.schemas.opportunity import OpportunitySchema
from shared.models.opportunity import OpportunityOrm

logger = logging.getLogger(__name__)

class DeduplicationService:
    """Service for identifying duplicate opportunities across platforms."""

    @staticmethod
    def normalize_company_name(name: Optional[str]) -> str:
        """Normalize company name for better matching."""
        if not name:
            return ""
        name = name.lower().strip()
        # Remove common suffixes and punctuation
        suffixes = [
            r"\binc\b\.?", r"\bllc\b\.?", r"\bcorp\b\.?", r"\bcorporation\b", 
            r"\bltd\b\.?", r"\blimited\b", r"\bpvt\b\.?", r"\bprivate\b",
            r"\bs\.?a\.?p\.?v\.?t\b\.?", r"\bs\.?r\.?l\.?\b"
        ]
        for suffix in suffixes:
            name = re.sub(suffix, "", name)
        # Remove non-alphanumeric except spaces
        name = re.sub(r"[^\w\s]", "", name)
        # Remove extra spaces
        name = " ".join(name.split())
        return name

    @staticmethod
    def normalize_title(title: Optional[str]) -> str:
        """Normalize opportunity title for better matching."""
        if not title:
            return ""
        title = title.lower().strip()
        # Common abbreviations
        title = title.replace("sr.", "senior").replace("jr.", "junior")
        title = title.replace("swe", "software engineer")
        title = title.replace("eng", "engineer")
        # Remove noise words
        noise = [
            r"\bhiring\b", r"\bopen\b", r"\brole\b", r"\bposition\b", 
            r"\bopportunity\b", r"\bjob\b", r"\bnow\b"
        ]
        for word in noise:
            title = re.sub(word, "", title)
        # Remove non-alphanumeric except spaces
        title = re.sub(r"[^\w\s]", "", title)
        title = " ".join(title.split())
        return title

    def calculate_similarity(self, title1: str, title2: str) -> float:
        """Calculate fuzzy similarity score between two titles."""
        norm1 = self.normalize_title(title1)
        norm2 = self.normalize_title(title2)
        if not norm1 or not norm2:
            return 0.0
        # token_sort_ratio is robust to word order changes
        return float(fuzz.token_sort_ratio(norm1, norm2))

    async def find_duplicate(
        self, 
        new_opp: OpportunitySchema, 
        existing_opps: List[OpportunityOrm],
        threshold: float = 85.0
    ) -> Tuple[bool, Optional[int], Optional[float]]:
        """
        Check if a new opportunity is a duplicate of any existing ones.
        Returns (is_duplicate, original_id, score)
        """
        if not new_opp.company_name or not new_opp.title:
            return False, None, None

        new_norm_company = self.normalize_company_name(new_opp.company_name)
        if not new_norm_company:
            return False, None, None
        
        best_score = 0.0
        best_match_id = None

        for existing in existing_opps:
            # First check if companies match
            existing_norm_company = self.normalize_company_name(str(existing.company_name))
            if new_norm_company != existing_norm_company:
                continue

            score = self.calculate_similarity(new_opp.title, str(existing.title))
            if score > best_score:
                best_score = score
                best_match_id = existing.id

        if best_score >= threshold:
            logger.info(f"Duplicate found: '{new_opp.title}' matches '{best_match_id}' with score {best_score}")
            return True, best_match_id, best_score

        return False, None, None
