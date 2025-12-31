from typing import List, Literal, Optional, Mapping, Any
import datetime
from pydantic import BaseModel
from app.models.core.base import BaseSchema

from app.models.repository.users_profile import UserProfileOrm
from app.static import key_skills


class OpportunityDeliveryChannel(BaseModel):
    """
    Opportunity delivery channel. This is the channel through which the user will receive notifications about opportunities.
    """
    is_telegram: Optional[bool] = False
    is_mail: Optional[bool] = False
    telegram_username: Optional[str] = None
    telegram_chat_id: Optional[int] = None  # Store chat_id for sending messages

# Additional informations for specific users
class DevelopersProfile(BaseModel):
    """
    Developer profile data
    """
    # Links
    github_url: Optional[str] = None

class DesignersProfile(BaseModel):
    """
    Designer profile data
    """
    # Links
    dribbble_url: Optional[str] = None
    behance_url: Optional[str] = None


class VideoEditorsProfile(BaseModel):
    """
    Video editor profile data
    """
    # Links
    youtube_url: Optional[str] = None

class UserProfileSchema(BaseSchema):
    """
    Complete user profile data
    """
    __orm__ = UserProfileOrm
    
    # Link to Better Auth user
    user_id: str

    # Basic identity
    full_name: str
    email: str

    # Professional summary
    city: Optional[str] = None
    country: Optional[str] = None
    professional_status: Literal["student", "employed", "freelancer", "intern", "indie hacker", "other"]
    years_of_experience: Optional[int] = None

    # Skills
    key_skills: List[str]
    language: Optional[str] = None  # main working language

    # Optional links for verification/context
    linkedin_url: Optional[str] = None
    twitter_url: Optional[str] = None
    portfolio_link: Optional[str] = None

    # Additional informations for specific users
    additional_information: Optional[DevelopersProfile | DesignersProfile | VideoEditorsProfile] = None

    # Opportunity delivery channel
    opportunity_delivery_channel: Optional[OpportunityDeliveryChannel] = None

    # Invitation tracking: if user was invited by someone, store the inviter's user_id
    # If null/empty, user came on their own (not invited)
    invited_by_user_id: Optional[str] = None

    # Currency preference for opportunity rewards
    preferred_currency: Optional[str] = "USD"

    # Activity status
    status: Optional[Literal["active", "inactive"]] = "active"
    
    # Onboarding status
    onboarding_completed: Optional[bool] = False
    onboarding_completed_at: Optional[datetime.datetime] = None
    
    # Notification preferences
    notifications_paused: Optional[bool] = False
    notification_frequency: Optional[Literal["realtime", "daily", "weekly"]] = "realtime"

    # Other custom fields which gets added in run time and not in the database
    onboarding_status: Optional[bool] = False

    def to_orm(self):
        orm = self.__orm__()

        # one-to-one foreign key
        orm.user_id = self.user_id

        # identity
        orm.full_name = self.full_name
        orm.email = self.email

        # professional
        orm.city = self.city
        orm.country = self.country
        orm.professional_status = self.professional_status
        orm.years_of_experience = self.years_of_experience

        # skills (store as CSV in DB)
        orm.key_skills = ",".join(self.key_skills or [])
        orm.language = self.language

        # links
        orm.linkedin_url = self.linkedin_url
        orm.twitter_url = self.twitter_url
        orm.portfolio_link = self.portfolio_link

        # JSON blobs
        def to_dict(value: Any) -> Optional[dict]:
            if value is None:
                return None
            if isinstance(value, BaseModel):
                return value.model_dump()
            if isinstance(value, Mapping):
                return dict(value)
            return None

        orm.additional_information = to_dict(self.additional_information)
        orm.opportunity_delivery_channel = to_dict(self.opportunity_delivery_channel)

        orm.invited_by_user_id = self.invited_by_user_id
        orm.preferred_currency = self.preferred_currency or "USD"

        orm.status = self.status or "inactive"
        
        # Onboarding and notification preferences
        orm.onboarding_completed = self.onboarding_completed or False
        orm.onboarding_completed_at = self.onboarding_completed_at
        orm.notifications_paused = self.notifications_paused or False
        orm.notification_frequency = self.notification_frequency or "realtime"

        return orm

    @classmethod
    def from_orm_entity(cls, orm: UserProfileOrm) -> "UserProfileSchema":
        # Parse CSV -> list
        skills = (orm.key_skills or "").split(",") if orm.key_skills else []

        return cls(
            id=orm.id,
            created_at=orm.created_at,
            updated_at=orm.updated_at,
            user_id=orm.user_id,
            full_name=orm.full_name,
            email=orm.email,
            city=orm.city,
            country=orm.country,
            professional_status=orm.professional_status,
            years_of_experience=orm.years_of_experience,
            key_skills=[s for s in (skill.strip() for skill in skills) if s],
            language=orm.language,
            linkedin_url=orm.linkedin_url,
            twitter_url=orm.twitter_url,
            portfolio_link=orm.portfolio_link,
            additional_information=orm.additional_information,
            opportunity_delivery_channel=orm.opportunity_delivery_channel,
            invited_by_user_id=orm.invited_by_user_id,
            preferred_currency=orm.preferred_currency or "USD",
            status=orm.status or "inactive",
            onboarding_completed=orm.onboarding_completed or False,
            onboarding_completed_at=orm.onboarding_completed_at,
            notifications_paused=orm.notifications_paused or False,
            notification_frequency=orm.notification_frequency or "realtime",
        )


class RequestUserOnboarding(BaseModel):
    """
    Request user onboarding
    """
    user_id: Optional[str] = None 
    full_name: str
    email: str
    professional_status: Literal["student", "employed", "freelancer", "intern", "indie hacker", "other"]
    key_skills: List[str]
    delivery_channel: OpportunityDeliveryChannel
    invited_by_user_id: Optional[str] = None  # If user was invited, store the inviter's user_id
    city: Optional[str] = None
    country: Optional[str] = None


class PartialUserProfileUpdate(BaseModel):
    """
    Partial user profile update schema - all fields are optional for partial updates
    """
    # Basic identity
    full_name: Optional[str] = None
    email: Optional[str] = None
    
    # Professional summary
    city: Optional[str] = None
    country: Optional[str] = None
    professional_status: Optional[Literal["student", "employed", "freelancer", "intern", "indie hacker", "other"]] = None
    years_of_experience: Optional[int] = None
    
    # Skills
    key_skills: Optional[List[str]] = None
    language: Optional[str] = None
    
    # Optional links
    linkedin_url: Optional[str] = None
    twitter_url: Optional[str] = None
    portfolio_link: Optional[str] = None
    
    # Additional information
    additional_information: Optional[DevelopersProfile | DesignersProfile | VideoEditorsProfile] = None
    
    # Opportunity delivery channel
    opportunity_delivery_channel: Optional[OpportunityDeliveryChannel] = None
    
    # Invitation tracking
    invited_by_user_id: Optional[str] = None
    
    # Currency preference
    preferred_currency: Optional[str] = None
    
    # Activity status
    status: Optional[Literal["active", "inactive"]] = None
    
    # Onboarding and notification preferences
    onboarding_completed: Optional[bool] = None
    onboarding_completed_at: Optional[datetime.datetime] = None
    notifications_paused: Optional[bool] = None
    notification_frequency: Optional[Literal["realtime", "daily", "weekly"]] = None


class UpdateTelegramChatIdRequest(BaseModel):
    """
    Request schema for updating Telegram chat_id by username.
    Used by Telegram bot when a user starts the bot.
    """
    telegram_username: str
    chat_id: int


