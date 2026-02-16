import typing as t
from typing import cast, Any, Union, Literal
from uuid import uuid4

from pydantic import BaseModel, Field
from shared.models.core.base import BaseSchema
from shared.models.opportunity import OpportunityOrm
from shared.constants.timestamp import UTCDateTime
from shared.types.opportunity import OpportunityType, RewardType


class JobDetails(BaseModel):
    employment_type: Literal[
        "full-time",
        "part-time",
        "contract",
        "remote",
        "hybrid",
        "onsite",
    ] | None = None
    experience_level: str | None = None
    responsibilities: list[str] = []
    requirements: list[str] = []
    nice_to_have: list[str] = []


class InternshipDetails(BaseModel):
    duration: str | None = None
    academic_requirement: str | None = None
    responsibilities: list[str] = []
    requirements: list[str] = []


class FreelanceDetails(BaseModel):
    project_scope: list[str] = []
    deliverables: list[str] = []
    timeline: str | None = None
    payment_structure: str | None = None


class HackathonDetails(BaseModel):
    themes: list[str] = []
    team_size: str | None = None
    judging_criteria: list[str] = []


class ScholarshipDetails(BaseModel):
    academic_level: str | None = None
    eligibility_criteria: list[str] = []
    required_documents: list[str] = []
    duration_of_support: str | None = None


class FellowshipDetails(BaseModel):
    duration: str | None = None
    focus_area: str | None = None
    selection_process: list[str] = []
    eligibility_criteria: list[str] = []


class GrantDetails(BaseModel):
    funding_purpose: list[str] = []
    eligibility_criteria: list[str] = []
    required_milestones: list[str] = []
    reporting_requirements: list[str] = []


class EventDetails(BaseModel):
    event_format: Literal[
        "workshop",
        "conference",
        "webinar",
        "meetup",
        "bootcamp",
        "other",
    ] | None = None
    agenda_highlights: list[str] = []
    start_at: UTCDateTime | None = None
    end_at: UTCDateTime | None = None
    location_type: str | None = None


class OtherDetails(BaseModel):
    key_highlights: list[str] = []


OpportunityDetails = Union[
    JobDetails,
    InternshipDetails,
    FreelanceDetails,
    HackathonDetails,
    ScholarshipDetails,
    FellowshipDetails,
    GrantDetails,
    EventDetails,
    OtherDetails,
]


class OpportunitySchema(BaseSchema):
    __orm__ = OpportunityOrm
    
    title: str
    description: str # short description
    platform_name: str
    company_name: t.Optional[str] = None
    company_logo: t.Optional[str] = None
    deadline: t.Optional[UTCDateTime] = None
    key_skills: t.List[str]
    technical_skills: t.List[str] = []
    opportunity_type: OpportunityType
    location: t.Optional[str] = "remote"
    latitude: t.Optional[str] = None
    longitude: t.Optional[str] = None
    reward_amount: t.Optional[float] = None
    reward_type: t.Optional[RewardType] = None
    currency: t.Optional[str] = "USD"
    time_commitment: t.Optional[str] = None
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

    details: t.Optional[OpportunityDetails] = None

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
        setattr(orm, 'latitude', self.latitude)
        setattr(orm, 'longitude', self.longitude)
        setattr(orm, 'reward_amount', self.reward_amount)
        setattr(orm, 'reward_type', self.reward_type)
        setattr(orm, 'currency', self.currency or "USD")
        setattr(orm, 'time_commitment', self.time_commitment)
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
        
        if self.details:
            if isinstance(self.details, BaseModel):
                setattr(orm, 'details', self.details.model_dump(mode='json'))
            else:
                setattr(orm, 'details', self.details)
        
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

        details = None
        # Use `.is_()` instead of bare truthy check since orm.details may be a SQLAlchemy column
        if hasattr(orm, 'details') and getattr(orm, 'details', None) is not None:
            opp_type = cast(str, orm.opportunity_type)
            details_data = getattr(orm, 'details', None)
            if isinstance(details_data, dict) and opp_type == "job":
                details = JobDetails(**details_data)
            elif isinstance(details_data, dict) and opp_type == "internship":
                details = InternshipDetails(**details_data)
            elif isinstance(details_data, dict) and opp_type == "freelance":
                details = FreelanceDetails(**details_data)
            elif isinstance(details_data, dict) and opp_type == "hackathon":
                details = HackathonDetails(**details_data)
            elif isinstance(details_data, dict) and opp_type == "scholarship":
                details = ScholarshipDetails(**details_data)
            elif isinstance(details_data, dict) and opp_type == "fellowship":
                details = FellowshipDetails(**details_data)
            elif isinstance(details_data, dict) and opp_type == "grant":
                details = GrantDetails(**details_data)
            elif isinstance(details_data, dict) and opp_type == "events":
                details = EventDetails(**details_data)
            elif isinstance(details_data, dict) and opp_type == "other":
                details = OtherDetails(**details_data)

        return cls(
            id=cast(int | None, orm.id),
            created_at=cast(UTCDateTime, orm.created_at),
            updated_at=cast(UTCDateTime, orm.updated_at),
            title=cast(str, orm.title),
            description=cast(str, orm.description),
            platform_name=cast(str, orm.platform_name),
            company_name=cast(str | None, orm.company_name),
            company_logo=cast(str | None, orm.company_logo),
            deadline=cast(UTCDateTime | None, orm.deadline),
            key_skills=skills,
            technical_skills=tech_skills,
            opportunity_type=cast(Any, orm.opportunity_type),  # pyright: ignore[reportArgumentType]
            location=cast(str | None, orm.location) or "remote",
            latitude=cast(str | None, getattr(orm, 'latitude', None)),
            longitude=cast(str | None, getattr(orm, 'longitude', None)),
            reward_amount=cast(float | None, orm.reward_amount),
            reward_type=cast(Any, getattr(orm, 'reward_type', None)),
            currency=cast(str | None, orm.currency) or "USD",
            time_commitment=cast(str | None, getattr(orm, 'time_commitment', None)),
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
            details=details
        )

