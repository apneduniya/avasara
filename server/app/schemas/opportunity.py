import datetime
import typing as t
from uuid import uuid4
from typing import cast, Any

from app.models.core.base import BaseSchema
from app.models.repository.opportunity import OpportunityOrm


class OpportunitySchema(BaseSchema):
    __orm__ = OpportunityOrm
    
    title: str
    description: str # short description
    platform_name: str
    company_name: t.Optional[str] = None
    company_logo: t.Optional[str] = None
    deadline: datetime.datetime
    key_skills: t.List[str]
    opportunity_type: t.Literal["job", "internship", "freelance", "hackathon", "scholarship", "fellowship", "grant", "events", "other"]
    location: t.Optional[str] = "remote"
    reward_amount: t.Optional[float] = None
    currency: t.Optional[str] = "USD"
    formatted_reward_amount: t.Optional[str] = None
    know_more_link: str
    platform_id: t.Optional[str] = None
    exclusive: t.Optional[bool] = False
    active: t.Optional[bool] = True
    is_verified: t.Optional[bool] = False
    is_featured: t.Optional[bool] = False
    user_interaction: t.Optional[t.Literal["like", "dislike", None]] = None 
    user_dislike_reason: t.Optional[str] = None

    def to_orm(self) -> OpportunityOrm:
        orm = super().to_orm()

        # Convert list to comma-separated string
        orm.key_skills = ", ".join(self.key_skills)

        # Remove formatted reward amount from the schema
        self.formatted_reward_amount = None
        
        return orm

