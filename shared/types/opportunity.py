import typing as t

OpportunityType = t.Literal[
    "job",
    "internship",
    "freelance",
    "hackathon",
    "scholarship",
    "fellowship",
    "grant",
    "events",
    "other",
]

RewardType = t.Literal[
    "salary",
    "stipend",
    "prize",
    "grant",
    "bounty",
    "other",
]

OPPORTUNITY_TYPES: t.List[OpportunityType] = [
    "job",
    "internship",
    "freelance",
    "hackathon",
    "scholarship",
    "fellowship",
    "grant",
    "events",
    "other",
]

REWARD_TYPES: t.List[RewardType] = [
    "salary",
    "stipend",
    "prize",
    "grant",
    "bounty",
    "other",
]
