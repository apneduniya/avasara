"""
Skill synonyms and hierarchy mapping for improved matching.

This module provides mappings for:
- Skill synonyms (e.g., "Python" matches "Python3", "py")
- Skill hierarchy (parent-child relationships)
- Skill weights (for relevance scoring)
"""

# Mapping of canonical skill names to their synonyms
SKILL_SYNONYMS = {
    "full_stack_development": ["full stack", "fullstack", "full-stack", "fullstack development", "full stack dev"],
    "blockchain": ["web3", "crypto", "smart contracts", "ethereum", "solidity", "blockchain development"],
    "ui_ux_design": ["ui/ux", "ux", "ui design", "user experience", "user interface", "ux design", "ui design"],
    "data_science": ["data analysis", "data analytics", "machine learning", "ml", "data scientist"],
    "cybersecurity": ["security", "cyber security", "infosec", "information security", "penetration testing"],
    "game_development": ["gamedev", "game dev", "game programming", "unity", "unreal engine"],
    "artificial_intelligence": ["ai", "machine learning", "ml", "deep learning", "neural networks", "nlp"],
    "technical_writing": ["tech writing", "documentation", "technical documentation", "technical content"],
    "content_creation": ["content writing", "content marketing", "blogging", "copywriting"],
    "digital_marketing": ["marketing", "digital marketing", "social media marketing", "seo", "sem"],
    "graphic_design": ["graphics", "visual design", "branding", "logo design", "illustration"],
    "social_media_management": ["social media", "smm", "community management", "social media marketing"],
    "video_editing": ["video production", "video editing", "video post-production", "premiere", "final cut"],
    "community_manager": ["community management", "community building", "moderator", "discord moderator"],
}

# Skill hierarchy: parent skills and their children
SKILL_HIERARCHY = {
    "blockchain": {
        "children": ["solidity", "ethereum", "smart_contracts", "web3", "defi"],
        "weight": 1.0,
    },
    "full_stack_development": {
        "children": ["frontend", "backend", "react", "node", "python", "javascript"],
        "weight": 1.0,
    },
    "artificial_intelligence": {
        "children": ["machine learning", "deep learning", "nlp", "computer vision"],
        "weight": 1.0,
    },
    "data_science": {
        "children": ["data analysis", "machine learning", "statistics", "python", "r"],
        "weight": 1.0,
    },
    "ui_ux_design": {
        "children": ["ui design", "ux design", "figma", "sketch", "prototyping"],
        "weight": 1.0,
    },
}

# Reverse mapping: synonym -> canonical skill name
SYNONYM_TO_CANONICAL = {}
for canonical, synonyms in SKILL_SYNONYMS.items():
    SYNONYM_TO_CANONICAL[canonical.lower()] = canonical
    for synonym in synonyms:
        SYNONYM_TO_CANONICAL[synonym.lower()] = canonical


def normalize_skill(skill: str) -> str:
    """
    Normalize a skill name to its canonical form.
    
    Args:
        skill: The skill name to normalize
        
    Returns:
        Canonical skill name if found, otherwise returns normalized input
    """
    if not skill:
        return ""
    
    normalized = skill.strip().lower()
    
    # Check if it's already canonical
    if normalized in SKILL_SYNONYMS:
        return normalized
    
    # Check synonyms
    if normalized in SYNONYM_TO_CANONICAL:
        return SYNONYM_TO_CANONICAL[normalized]
    
    # Return normalized (snake_case conversion if needed)
    return normalized.replace(" ", "_").replace("-", "_")


def get_skill_synonyms(skill: str) -> list[str]:
    """
    Get all synonyms for a skill.
    
    Args:
        skill: The canonical skill name
        
    Returns:
        List of synonyms including the skill itself
    """
    normalized = normalize_skill(skill)
    synonyms = SKILL_SYNONYMS.get(normalized, [])
    return [normalized] + synonyms


def is_skill_match(skill1: str, skill2: str, threshold: float = 0.8) -> bool:
    """
    Check if two skills match (using fuzzy matching if needed).
    
    Args:
        skill1: First skill name
        skill2: Second skill name
        threshold: Similarity threshold (0.0 to 1.0)
        
    Returns:
        True if skills match, False otherwise
    """
    norm1 = normalize_skill(skill1)
    norm2 = normalize_skill(skill2)
    
    # Exact match after normalization
    if norm1 == norm2:
        return True
    
    # Check if one is synonym of the other
    if norm1 in SYNONYM_TO_CANONICAL and norm2 in SYNONYM_TO_CANONICAL:
        if SYNONYM_TO_CANONICAL[norm1] == SYNONYM_TO_CANONICAL[norm2]:
            return True
    
    # Check if one skill contains the other (simple substring match)
    if norm1 in norm2 or norm2 in norm1:
        return True
    
    # For more advanced fuzzy matching, we could use fuzzywuzzy here
    # For now, return False if no match found
    return False

