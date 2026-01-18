"""
Constants for opportunity types and display mappings.
"""

# Opportunity type normalization mapping
OPPORTUNITY_TYPES = {
    "project": "job",
    "bounty": "freelance",
    "hackathon": "hackathon",
    "scholarship": "scholarship",
    "fellowship": "fellowship",
    "grant": "grant",
    "contest": "freelance",
    "challenge": "freelance",
    "task": "freelance",
    "work": "job",
    "position": "job",
    "role": "job",
    "assignment": "freelance"
}

# Mapping of opportunity types to user-friendly category names
OPPORTUNITY_TYPE_LABELS = {
    "grant": "Grant",
    "scholarship": "Scholarship",
    "freelance": "Bounty",
    "job": "Job",
    "internship": "Internship",
    "fellowship": "Fellowship",
    "hackathon": "Hackathon",
    "events": "Event",
    "other": "Opportunity"
}

# Mapping of skills to user-friendly tags
SKILL_TAGS = {
    "artificial_intelligence": "AI",
    "blockchain": "Web3",
    "ui_ux_design": "Design",
    "full_stack_development": "Full Stack",
    "data_science": "Data Science",
    "cybersecurity": "Security",
    "game_development": "Gaming",
    "technical_writing": "Writing",
    "content_creation": "Content",
    "digital_marketing": "Marketing",
    "graphic_design": "Design",
    "social_media_management": "Social Media",
    "video_editing": "Video",
    "community_manager": "Community"
}