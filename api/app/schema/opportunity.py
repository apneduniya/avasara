from typing import Literal

from pydantic import BaseModel
from shared.constants.timestamp import UTCDateTime


class PublicOpportunityResponse(BaseModel):
    id: int
    title: str
    description: str
    company_name: str | None = None
    company_logo: str | None = None
    deadline: UTCDateTime
    key_skills: list[str]
    opportunity_type: Literal["job", "internship", "freelance", "hackathon", "scholarship", "fellowship", "grant", "events", "other"]
    location: str | None = "remote"
    reward_amount: float | None = None
    formatted_reward_amount: str | None = None
    view_link: str
    platform_name: str
    is_verified: bool | None = False
    is_featured: bool | None = False
    user_interaction: Literal["like", "dislike",  None] | None = None
    is_bookmarked: bool | None = None
    user_dislike_reason: str | None = None
    created_at: UTCDateTime | None = None
    updated_at: UTCDateTime | None = None
    slug: str | None = None

class ForYouOpportunityResponse(PublicOpportunityResponse):
    ...


class SingleOpportunityResponse(BaseModel):
    id: int
    title: str
    description: str
    company_name: str | None = None
    company_logo: str | None = None
    deadline: UTCDateTime
    key_skills: list[str]
    opportunity_type: Literal["job", "internship", "freelance", "hackathon", "scholarship", "fellowship", "grant", "events", "other"]
    location: str | None = "remote"
    formatted_reward_amount: str | None = None
    know_more_link: str
    platform_name: str
    is_verified: bool | None = False
    is_featured: bool | None = False
    currency: str | None
    reward_amount: float | None = None
    created_at: UTCDateTime | None = None
    updated_at: UTCDateTime | None = None