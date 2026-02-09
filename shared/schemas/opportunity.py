import typing as t
from typing import cast, Any
from uuid import uuid4

from shared.models.core.base import BaseSchema
from shared.models.opportunity import OpportunityOrm
from shared.constants.timestamp import UTCDateTime


class OpportunitySchema(BaseSchema):
    __orm__ = OpportunityOrm
    
    title: str
    description: str # short description
    platform_name: str
    company_name: t.Optional[str] = None
    company_logo: t.Optional[str] = None
    deadline: UTCDateTime
    key_skills: t.List[str]
    technical_skills: t.List[str] = []
    opportunity_type: t.Literal["job", "internship", "freelance", "hackathon", "scholarship", "fellowship", "grant", "events", "other"]
    location: t.Optional[str] = "remote"
    reward_amount: t.Optional[float] = None
    currency: t.Optional[str] = "USD"
    formatted_reward_amount: t.Optional[str] = None
    know_more_link: str
    platform_id: t.Optional[str] = None
    slug: t.Optional[str] = None  # SEO-friendly slug
    exclusive: t.Optional[bool] = False
    active: t.Optional[bool] = True
    is_verified: t.Optional[bool] = False
    is_featured: t.Optional[bool] = False
    is_big: t.Optional[bool] = False  # For major events/opportunities that attract international participants
    is_archived: t.Optional[bool] = False
    duplicate_of_id: t.Optional[int] = None
    duplicate_score: t.Optional[float] = None
    user_interaction: t.Optional[t.Literal["like", "dislike", None]] = None 
    is_bookmarked: t.Optional[bool] = False
    user_dislike_reason: t.Optional[str] = None
    
    # Trending and interaction tracking
    trending_score: t.Optional[float] = 0.0
    trending_updated_at: t.Optional[UTCDateTime] = None
    interaction_count: t.Optional[int] = 0
    like_count: t.Optional[int] = 0
    bookmark_count: t.Optional[int] = 0
    view_count: t.Optional[int] = 0
    dislike_count: t.Optional[int] = 0
    click_count: t.Optional[int] = 0

    def to_orm(self) -> OpportunityOrm:
        """Convert schema to ORM model."""
        orm = OpportunityOrm()

        setattr(orm, 'title', self.title)
        setattr(orm, 'description', self.description)
        setattr(orm, 'platform_name', self.platform_name)
        setattr(orm, 'company_name', self.company_name)
        setattr(orm, 'company_logo', self.company_logo)
        setattr(orm, 'deadline', self.deadline)
        setattr(orm, 'key_skills', ", ".join(self.key_skills))
        setattr(orm, 'technical_skills', ", ".join(self.technical_skills or []))
        setattr(orm, 'opportunity_type', self.opportunity_type)
        setattr(orm, 'location', self.location or "remote")
        setattr(orm, 'reward_amount', self.reward_amount)
        setattr(orm, 'currency', self.currency or "USD")
        setattr(orm, 'know_more_link', self.know_more_link)
        setattr(orm, 'platform_id', self.platform_id)
        setattr(orm, 'slug', self.slug)
        setattr(orm, 'exclusive', self.exclusive or False)
        setattr(orm, 'active', self.active if self.active is not None else True)
        setattr(orm, 'is_verified', self.is_verified or False)
        setattr(orm, 'is_featured', self.is_featured or False)
        setattr(orm, 'is_big', self.is_big or False)
        setattr(orm, 'is_archived', self.is_archived or False)
        setattr(orm, 'duplicate_of_id', self.duplicate_of_id)
        setattr(orm, 'duplicate_score', self.duplicate_score)
        setattr(orm, 'click_count', self.click_count or 0)
        
        # Remove formatted reward amount from the schema
        self.formatted_reward_amount = None
        
        return orm

    @classmethod
    def from_orm_entity(cls, orm: OpportunityOrm) -> "OpportunitySchema":
        """Create schema from ORM entity."""
        # Parse comma-separated string -> list
        skills_str = cast(str | None, orm.key_skills)
        skills = [s.strip() for s in (skills_str or "").split(",") if s.strip()] if skills_str else []

        tech_skills_str = cast(str | None, orm.technical_skills)
        tech_skills = [s.strip() for s in (tech_skills_str or "").split(",") if s.strip()] if tech_skills_str else []

        return cls(
            id=cast(int | None, orm.id),
            created_at=cast(UTCDateTime, orm.created_at),
            updated_at=cast(UTCDateTime, orm.updated_at),
            title=cast(str, orm.title),
            description=cast(str, orm.description),
            platform_name=cast(str, orm.platform_name),
            company_name=cast(str | None, orm.company_name),
            company_logo=cast(str | None, orm.company_logo),
            deadline=cast(UTCDateTime, orm.deadline),
            key_skills=skills,
            technical_skills=tech_skills,
            opportunity_type=cast(Any, orm.opportunity_type),  # pyright: ignore[reportArgumentType]
            location=cast(str | None, orm.location) or "remote",
            reward_amount=cast(float | None, orm.reward_amount),
            currency=cast(str | None, orm.currency) or "USD",
            know_more_link=cast(str, orm.know_more_link),
            platform_id=cast(str | None, orm.platform_id),
            slug=cast(str | None, orm.slug),
            exclusive=cast(bool | None, orm.exclusive) or False,
            active=cast(bool | None, orm.active) if orm.active is not None else True,
            is_verified=cast(bool | None, orm.is_verified) or False,
            is_featured=cast(bool | None, orm.is_featured) or False,
            is_big=cast(bool | None, orm.is_big) or False,
            is_archived=cast(bool | None, orm.is_archived) or False,
            duplicate_of_id=cast(int | None, orm.duplicate_of_id),
            duplicate_score=cast(float | None, orm.duplicate_score),
            user_interaction=None,
            is_bookmarked=False,
            user_dislike_reason=None,
            trending_score=cast(float | None, orm.trending_score) or 0.0,
            trending_updated_at=cast(UTCDateTime | None, orm.trending_updated_at),
            interaction_count=cast(int | None, orm.interaction_count) or 0,
            like_count=cast(int | None, orm.like_count) or 0,
            bookmark_count=cast(int | None, orm.bookmark_count) or 0,
            view_count=cast(int | None, orm.view_count) or 0,
            dislike_count=cast(int | None, orm.dislike_count) or 0,
            click_count=cast(int | None, orm.click_count) or 0,
        )

