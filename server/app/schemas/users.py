from typing import Optional, List, Literal
from pydantic import BaseModel


class OpportunityDeliveryChannel(BaseModel):
    """
    Opportunity delivery channel. This is the channel through which the user will receive notifications about opportunities.
    """
    telegram_username: Optional[str] = None
    is_mail: Optional[bool] = False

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


class UserProfile(BaseModel):
    """
    Complete user profile data
    """
    # Basic identity
    full_name: str
    email: str

    # Professional summary
    location: str
    professional_status: Literal["student", "employed", "freelancer", "intern", "indie hacker", "other"]
    years_of_experience: int

    # Skills
    primary_skill: str
    secondary_skills: Optional[List[str]] = None
    language: str  # main working language

    # Optional links for verification/context
    linkedin_url: Optional[str] = None
    twitter_url: Optional[str] = None
    portfolio_link: Optional[str] = None

    # Additional informations for specific users
    additional_information: Optional[DevelopersProfile | DesignersProfile | VideoEditorsProfile] = None

    # Opportunity delivery channel
    opportunity_delivery_channel: Optional[OpportunityDeliveryChannel] = None

    # Activity status
    status: Optional[Literal["active", "inactive"]] = "inactive"

