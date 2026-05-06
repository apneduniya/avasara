from typing import List, Literal, Optional, Mapping, Any, cast
from pydantic import BaseModel
from shared.models.core.base import BaseSchema
from shared.models.users_profile import UserProfileOrm
from shared.constants.timestamp import UTCDateTime


class OpportunityDeliveryChannel(BaseModel):
    """
    Opportunity delivery channel. This is the channel through which the user will receive notifications about opportunities.
    """
    # Channel selection (single choice)
    preferred_channel: Literal["telegram", "whatsapp", "poke"] | None = None  # active notification channel

    # Telegram configuration
    is_telegram: Optional[bool] = False
    telegram_username: Optional[str] = None
    telegram_chat_id: Optional[int] = None  # Store chat_id for sending messages

    # WhatsApp configuration
    is_whatsapp: Optional[bool] = False
    whatsapp_phone_number: Optional[str] = None
    whatsapp_verified: Optional[bool] = False

    # Poke configuration. Secrets are stored in user_poke_credentials, never here.
    is_poke: Optional[bool] = False
    poke_key_hint: Optional[str] = None

    # Email configuration
    is_email: Optional[bool] = True

    # Migration/Tracking flags
    has_delivery_channel_connected_before: Optional[bool] = False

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
    city: Optional[str] = None  # Base city
    country: Optional[str] = None  # Base country
    latitude: Optional[str] = None  # Base latitude
    longitude: Optional[str] = None  # Base longitude
    current_city: Optional[str] = None
    current_country: Optional[str] = None
    current_latitude: Optional[str] = None
    current_longitude: Optional[str] = None
    last_location_update_at: Optional[UTCDateTime] = None
    professional_status: Literal["student", "employed", "freelancer", "intern", "indie hacker", "other"]
    years_of_experience: Optional[int] = None

    # Skills
    key_skills: List[str]
    technical_skills: List[str] = []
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
    onboarding_completed_at: Optional[UTCDateTime] = None
    
    # Notification preferences
    notifications_paused: Optional[bool] = False
    notification_frequency: Optional[Literal["realtime", "daily", "weekly"]] = "realtime"

    # Other custom fields which gets added in run time and not in the database
    onboarding_status: Optional[bool] = False

    def to_orm(self) -> UserProfileOrm:
        """Convert schema to ORM model."""
        orm = UserProfileOrm()

        # one-to-one foreign key
        setattr(orm, 'user_id', self.user_id)

        # identity
        setattr(orm, 'full_name', self.full_name)
        setattr(orm, 'email', self.email)

        # professional
        setattr(orm, 'city', self.city)
        setattr(orm, 'country', self.country)
        setattr(orm, 'latitude', self.latitude)
        setattr(orm, 'longitude', self.longitude)
        setattr(orm, 'current_city', self.current_city)
        setattr(orm, 'current_country', self.current_country)
        setattr(orm, 'current_latitude', self.current_latitude)
        setattr(orm, 'current_longitude', self.current_longitude)
        setattr(orm, 'last_location_update_at', self.last_location_update_at)
        setattr(orm, 'professional_status', self.professional_status)
        setattr(orm, 'years_of_experience', self.years_of_experience)

        # skills (store as CSV in DB)
        setattr(orm, 'key_skills', ",".join(self.key_skills or []))
        setattr(orm, 'technical_skills', ",".join(self.technical_skills or []))
        setattr(orm, 'language', self.language)

        # links
        setattr(orm, 'linkedin_url', self.linkedin_url)
        setattr(orm, 'twitter_url', self.twitter_url)
        setattr(orm, 'portfolio_link', self.portfolio_link)

        # JSON blobs
        def to_dict(value: Any) -> Optional[dict]:
            if value is None:
                return None
            if isinstance(value, BaseModel):
                return value.model_dump()
            if isinstance(value, Mapping):
                return dict(value)
            return None

        setattr(orm, 'additional_information', to_dict(self.additional_information))
        setattr(orm, 'opportunity_delivery_channel', to_dict(self.opportunity_delivery_channel))

        setattr(orm, 'invited_by_user_id', self.invited_by_user_id)
        setattr(orm, 'preferred_currency', self.preferred_currency or "USD")

        setattr(orm, 'status', self.status or "inactive")
        
        # Onboarding and notification preferences
        setattr(orm, 'onboarding_completed', self.onboarding_completed or False)
        setattr(orm, 'onboarding_completed_at', self.onboarding_completed_at)
        setattr(orm, 'notifications_paused', self.notifications_paused or False)
        setattr(orm, 'notification_frequency', self.notification_frequency or "realtime")

        return orm

    @classmethod
    def from_orm_entity(cls, orm: UserProfileOrm) -> "UserProfileSchema":
        """Create schema from ORM entity."""
        # Parse CSV -> list
        skills_str = cast(str | None, orm.key_skills)
        skills = (skills_str or "").split(",") if skills_str else []

        tech_skills_str = cast(str | None, orm.technical_skills)
        tech_skills = (tech_skills_str or "").split(",") if tech_skills_str else []

        return cls(
            id=cast(int | None, orm.id),
            created_at=cast(UTCDateTime, orm.created_at),
            updated_at=cast(UTCDateTime, orm.updated_at),
            user_id=cast(str, orm.user_id),
            full_name=cast(str, orm.full_name),
            email=cast(str, orm.email),
            city=cast(str | None, orm.city),  # Base city
            country=cast(str | None, orm.country),  # Base country
            latitude=cast(str | None, orm.latitude),  # Base latitude
            longitude=cast(str | None, orm.longitude),  # Base longitude
            current_city=cast(str | None, orm.current_city),
            current_country=cast(str | None, orm.current_country),
            current_latitude=cast(str | None, orm.current_latitude),
            current_longitude=cast(str | None, orm.current_longitude),
            last_location_update_at=cast(UTCDateTime | None, orm.last_location_update_at),
            professional_status=cast(Any, orm.professional_status),  # pyright: ignore[reportArgumentType]
            years_of_experience=cast(int | None, orm.years_of_experience),
            key_skills=[s for s in (skill.strip() for skill in skills) if s],
            technical_skills=[s for s in (skill.strip() for skill in tech_skills) if s],
            language=cast(str | None, orm.language),
            linkedin_url=cast(str | None, orm.linkedin_url),
            twitter_url=cast(str | None, orm.twitter_url),
            portfolio_link=cast(str | None, orm.portfolio_link),
            additional_information=cast(Any, orm.additional_information),  # pyright: ignore[reportArgumentType]
            opportunity_delivery_channel=cast(Any, orm.opportunity_delivery_channel),  # pyright: ignore[reportArgumentType]
            invited_by_user_id=cast(str | None, orm.invited_by_user_id),
            preferred_currency=cast(str, orm.preferred_currency) or "USD",
            status=cast(Any, orm.status) or "inactive",  # pyright: ignore[reportArgumentType]
            onboarding_completed=cast(bool, orm.onboarding_completed) or False,
            onboarding_completed_at=cast(UTCDateTime | None, orm.onboarding_completed_at),
            notifications_paused=cast(bool, orm.notifications_paused) or False,
            notification_frequency=cast(Any, orm.notification_frequency) or "realtime",  # pyright: ignore[reportArgumentType]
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
    latitude: Optional[str] = None
    longitude: Optional[str] = None


class PartialUserProfileUpdate(BaseModel):
    """
    Partial user profile update schema - all fields are optional for partial updates
    """
    # Basic identity
    full_name: Optional[str] = None
    email: Optional[str] = None
    
    # Professional summary
    city: Optional[str] = None  # Base city
    country: Optional[str] = None  # Base country
    latitude: Optional[str] = None  # Base latitude
    longitude: Optional[str] = None  # Base longitude
    current_city: Optional[str] = None
    current_country: Optional[str] = None
    current_latitude: Optional[str] = None
    current_longitude: Optional[str] = None
    professional_status: Optional[Literal["student", "employed", "freelancer", "intern", "indie hacker", "other"]] = None
    years_of_experience: Optional[int] = None
    
    # Skills
    key_skills: Optional[List[str]] = None
    technical_skills: Optional[List[str]] = None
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
    onboarding_completed_at: Optional[UTCDateTime] = None
    notifications_paused: Optional[bool] = None
    notification_frequency: Optional[Literal["realtime", "daily", "weekly"]] = None


class UpdateTelegramChatIdRequest(BaseModel):
    """
    Request schema for updating Telegram chat_id by username.
    Used by Telegram bot when a user starts the bot.
    """
    telegram_username: str
    chat_id: int


class UpdateUserLocationRequest(BaseModel):
    """
    Request schema for updating user's current location.
    """
    city: str
    country: str
    latitude: Optional[str] = None
    longitude: Optional[str] = None

