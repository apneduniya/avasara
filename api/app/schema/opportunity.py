from typing import Literal

from pydantic import BaseModel
from shared.constants.timestamp import UTCDateTime
from shared.schemas.opportunity import OpportunityDetails
from shared.types.opportunity import OpportunityType, RewardType


class PublicOpportunityResponse(BaseModel):
    id: int
    title: str
    description: str | None = None

    company_name: str | None = None
    company_logo: str | None = None

    deadline: UTCDateTime | None = None

    key_skills: list[str]
    technical_skills: list[str] = []

    opportunity_type: OpportunityType

    location: str | None = "remote"

    reward_amount: float | None = None
    reward_type: RewardType | None = None
    formatted_reward_amount: str | None = None
    currency: str = "USD"

    time_commitment: str | None = None

    platform_name: str
    view_link: str

    exclusive: bool = False
    is_verified: bool = False
    is_featured: bool = False
    active: bool = True

    details: OpportunityDetails | None = None
    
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

    deadline: UTCDateTime | None = None

    key_skills: list[str]
    technical_skills: list[str] = []

    opportunity_type: OpportunityType

    location: str | None = "remote"

    reward_amount: float | None = None
    reward_type: RewardType | None = None
    formatted_reward_amount: str | None = None
    currency: str = "USD"

    time_commitment: str | None = None

    platform_name: str
    know_more_link: str
    view_link: str | None = None

    exclusive: bool = False
    is_verified: bool = False
    is_featured: bool = False
    active: bool = True

    details: OpportunityDetails | None = None

    user_interaction: Literal["like", "dislike",  None] | None = None
    is_bookmarked: bool | None = None
    user_dislike_reason: str | None = None
    created_at: UTCDateTime | None = None
    updated_at: UTCDateTime | None = None
    slug: str | None = None
