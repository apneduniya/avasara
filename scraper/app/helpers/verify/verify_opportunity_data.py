import typing as t
from typing import cast

from shared.schemas.opportunity import OpportunitySchema
from shared.constants import OPPORTUNITY_TYPES
from app.core.logging import logger
from shared.constants.timestamp import parse_iso, ensure_utc


OpportunityType = t.Literal['job', 'internship', 'freelance', 'hackathon', 'scholarship', 'fellowship', 'grant', 'events', 'other']


def verify_and_format_opportunity_fields(data: t.Dict) -> OpportunitySchema | None:
    """
    Verifies and formats the opportunity fields to match the required schema.

    Args:
        data (Dict): Raw opportunity dictionary

    Returns:
        OpportunitySchema: Formatted opportunity instance
    """
    logger.debug(f"VerifyOpportunity: Verifying opportunity data for title: {data.get('title', 'Unknown')}")

    # Validate required fields
    required_fields = ['title', 'description', 'platform_name', 'deadline', 'key_skills', 'opportunity_type', 'know_more_link']
    missing_fields = [field for field in required_fields if not data.get(field)]
    
    if missing_fields:
        logger.warning(f"VerifyOpportunity: Missing required fields: {missing_fields} for opportunity: {data.get('title', 'Unknown')}")
        return None

    try:
        # Validate and parse deadline
        try:
            deadline = parse_iso(data["deadline"])
            if deadline.tzinfo is None:
                deadline = ensure_utc(deadline)
        except (ValueError, TypeError) as e:
            logger.warning(f"VerifyOpportunity: Invalid deadline format '{data['deadline']}' for opportunity: {data.get('title')}")
            return None

        # Validate key_skills is a list and clean them
        key_skills = data["key_skills"]
        if not isinstance(key_skills, list):
            logger.warning(f"VerifyOpportunity: key_skills must be a list, got {type(key_skills)} for opportunity: {data.get('title')}")
            return None
        
        key_skills = [skill.strip() for skill in key_skills if skill.strip()]

        # Validate technical_skills if provided
        technical_skills = data.get("technical_skills", [])
        if not isinstance(technical_skills, list):
            logger.warning(f"VerifyOpportunity: technical_skills must be a list, got {type(technical_skills)} for opportunity: {data.get('title')}")
            technical_skills = []
        technical_skills = [skill.strip() for skill in technical_skills if skill.strip()]

        # Validate reward_amount if provided
        reward_amount = data.get("reward_amount")
        if reward_amount is not None:
            try:
                reward_amount = float(reward_amount)
            except (ValueError, TypeError):
                logger.warning(f"VerifyOpportunity: Invalid reward_amount '{data.get('reward_amount')}' for opportunity: {data.get('title')}")
                reward_amount = None

        # Map opportunity_type using constants if needed
        opportunity_type = data["opportunity_type"]
        if opportunity_type in OPPORTUNITY_TYPES:
            opportunity_type = OPPORTUNITY_TYPES[opportunity_type]
        
        # Validate opportunity_type is in allowed values
        allowed_types = ["job", "internship", "freelance", "hackathon", "scholarship", "fellowship", "grant", "events", "other"]
        if opportunity_type not in allowed_types:
            logger.warning(f"VerifyOpportunity: Invalid opportunity_type '{opportunity_type}' for opportunity: {data.get('title')}. Using 'other' as fallback.")
            opportunity_type = "other"
        
        validated_type = cast(OpportunityType, opportunity_type)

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
            currency=data.get("currency", "USD"),
            platform_id=data.get("platform_id"),
            exclusive=False,
            active=True,
            is_verified=False,
            is_featured=False
        )

        logger.debug(f"VerifyOpportunity: Successfully created Opportunity instance for: {data['title']}")
        return schema
    except KeyError as e:
        logger.error(f"VerifyOpportunity: Missing required field {e} for opportunity: {data.get('title', 'Unknown')}")
        return None
    except Exception as e:
        logger.error(f"VerifyOpportunity: Error creating Opportunity instance for {data.get('title', 'Unknown')}: {e}", exc_info=True)
        return None
