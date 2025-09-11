from typing import List

from app.schemas.users import UserProfile, DevelopersProfile, OpportunityDeliveryChannel


class UsersProfileService:
    """
    Service for managing users data.
    """
    
    def __init__(self):
        ...

    async def get_users_by_skill(self, skill: str) -> List[UserProfile]:
        """
        Get users by skill.
        """
        # TODO: Implement this using database
        return [
            UserProfile(
                full_name="Adarsh Gupta",
                email="thatsmeadarshgupta@gmail.com",
                location="India",
                professional_status="freelancer",
                years_of_experience=3,
                primary_skill=skill,
                secondary_skills=["artificial_intelligence", "blockchain", "ui_ux_design"],
                language="English",
                linkedin_url="https://linkedin.com/in/thatsmeadarsh",
                twitter_url="https://twitter.com/thatsmeadarshgupta",
                portfolio_link="https://alice.dev",
                additional_information=DevelopersProfile(
                    github_url="https://github.com/thatsmeadarsh"
                ),
                opportunity_delivery_channel=OpportunityDeliveryChannel(
                    telegram_username="thatsmeadarshgupta"
                ),
                status="active"
            )
        ]


