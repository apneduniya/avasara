import typing as t
from typing import cast

from shared.schemas.opportunity import (
    OpportunitySchema,
    JobDetails,
    InternshipDetails,
    FreelanceDetails,
    HackathonDetails,
    ScholarshipDetails,
    FellowshipDetails,
    GrantDetails,
    EventDetails,
    OtherDetails
)
from shared.constants import OPPORTUNITY_TYPES
from app.core.logging import logger
from shared.constants.timestamp import parse_iso, ensure_utc

from shared.types.opportunity import OpportunityType, RewardType, OPPORTUNITY_TYPES, REWARD_TYPES



class OpportunityVerifier:
    """
    Class to handle verification and formatting of opportunity data,
    including dynamic details based on opportunity type.
    """

    @staticmethod
    def verify_and_format(data: t.Dict) -> OpportunitySchema | None:
        """
        Verifies and formats the opportunity fields to match the required schema.
        """
        logger.debug(f"VerifyOpportunity: Verifying opportunity data for title: {data.get('title', 'Unknown')}")

        # Validate required fields
        required_fields = ['title', 'description', 'platform_name', 'opportunity_type', 'know_more_link']
        missing_fields = [field for field in required_fields if not data.get(field)]
        
        if missing_fields:
            logger.warning(f"VerifyOpportunity: Missing required fields: {missing_fields} for opportunity: {data.get('title', 'Unknown')}")
            return None

        try:
            # Validate and parse deadline
            deadline = None
            if data.get("deadline"):
                try:
                    deadline = parse_iso(data["deadline"])
                    if deadline.tzinfo is None:
                        deadline = ensure_utc(deadline)
                except (ValueError, TypeError) as e:
                    logger.warning(f"VerifyOpportunity: Invalid deadline format '{data['deadline']}' for opportunity: {data.get('title')}")

            # Validate key_skills is a list and clean them
            key_skills = data.get("key_skills", [])
            if not isinstance(key_skills, list):
                logger.warning(f"VerifyOpportunity: key_skills must be a list, got {type(key_skills)} for opportunity: {data.get('title')}")
                key_skills = []
            
            key_skills = [skill.strip() for skill in key_skills if skill.strip()]
            
            # Default skill if empty (to satisfy schema)
            if not key_skills:
                key_skills = ["other"]

            # Validate technical_skills if provided
            technical_skills = data.get("technical_skills", [])
            if not isinstance(technical_skills, list):
                technical_skills = []
            technical_skills = [skill.strip() for skill in technical_skills if skill.strip()]

            # Validate reward_amount and reward_type
            reward_amount = data.get("reward_amount")
            if reward_amount is not None:
                try:
                    reward_amount = float(reward_amount)
                except (ValueError, TypeError):
                    reward_amount = None

            reward_type = data.get("reward_type")
            if reward_type and reward_type not in REWARD_TYPES:
                logger.warning(f"VerifyOpportunity: Invalid reward_type '{reward_type}' for opportunity: {data.get('title')}. Setting to None.")
                reward_type = None

            # Map opportunity_type
            opportunity_type = data["opportunity_type"]
            
            if opportunity_type not in OPPORTUNITY_TYPES:
                logger.warning(f"VerifyOpportunity: Invalid opportunity_type '{opportunity_type}' for opportunity: {data.get('title')}. Using 'other' as fallback.")
                opportunity_type = "other"
            
            validated_type = cast(OpportunityType, opportunity_type)

            # Handle dynamic details
            details = None
            raw_details = data.get("details")
            if raw_details and isinstance(raw_details, dict):
                try:
                    if validated_type == "job":
                        details = JobDetails(**raw_details)
                    elif validated_type == "internship":
                        details = InternshipDetails(**raw_details)
                    elif validated_type == "freelance":
                        details = FreelanceDetails(**raw_details)
                    elif validated_type == "hackathon":
                        details = HackathonDetails(**raw_details)
                    elif validated_type == "scholarship":
                        details = ScholarshipDetails(**raw_details)
                    elif validated_type == "fellowship":
                        details = FellowshipDetails(**raw_details)
                    elif validated_type == "grant":
                        details = GrantDetails(**raw_details)
                    elif validated_type == "events":
                        details = EventDetails(**raw_details)
                    elif validated_type == "other":
                        details = OtherDetails(**raw_details)
                except Exception as e:
                    logger.warning(f"VerifyOpportunity: Failed to parse details for {validated_type}: {e}")

            schema = OpportunitySchema(
                title=data["title"],
                description=data["description"],
                platform_name=data["platform_name"],
                company_name=data.get("company_name"),
                company_logo=data.get("company_logo"),
                deadline=deadline,
                key_skills=key_skills,
                technical_skills=technical_skills,
                opportunity_type=validated_type,
                know_more_link=data["know_more_link"],
                location=data.get("location", "remote"),
                reward_amount=reward_amount,
                reward_type=cast(RewardType, reward_type),
                currency=data.get("currency", "USD"),
                time_commitment=data.get("time_commitment"),
                platform_id=data.get("platform_id"),
                exclusive=data.get("exclusive", False),
                active=data.get("active", True),
                is_verified=data.get("is_verified", False),
                is_featured=data.get("is_featured", False),
                details=details
            )

            logger.debug(f"VerifyOpportunity: Successfully created Opportunity instance for: {data['title']}")
            return schema
        except Exception as e:
            logger.error(f"VerifyOpportunity: Error creating Opportunity instance for {data.get('title', 'Unknown')}: {e}", exc_info=True)
            return None


def verify_and_format_opportunity_fields(data: t.Dict) -> OpportunitySchema | None:
    """Legacy wrapper for the new OpportunityVerifier class."""
    return OpportunityVerifier.verify_and_format(data)
