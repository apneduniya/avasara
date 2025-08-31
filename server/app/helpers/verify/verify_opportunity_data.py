import typing as t
import datetime

from app.schemas.opportunity import OpportunitySchema
from app.helpers.constants import OPPORTUNITY_TYPES
from app.core.logging import logger


def verify_and_format_opportunity_fields(data: t.Dict) -> OpportunitySchema | None:
    """
    It verifies and formats the opportunity fields to match the required schema.

    Args:
        data (Dict): Raw opportunity dictionary

    Returns:
        Opportunity: Formatted opportunity instance
    """
    logger.debug(f"VerifyOpportunity: Verifying opportunity data for title: {data.get('title', 'Unknown')}")

    # Validate required fields
    required_fields = ['title', 'description', 'platform_name', 'deadline', 'key_skills', 'opportunity_type', 'know_more_link']
    missing_fields = [field for field in required_fields if not data.get(field)]
    
    if missing_fields:
        logger.warning(f"VerifyOpportunity: Missing required fields: {missing_fields} for opportunity: {data.get('title', 'Unknown')}")
        return None

    # Create the formatted opportunity dictionary directly from input data
    try:
        # Validate and parse deadline
        try:
            deadline = datetime.datetime.fromisoformat(data["deadline"])
        except (ValueError, TypeError) as e:
            logger.warning(f"VerifyOpportunity: Invalid deadline format '{data['deadline']}' for opportunity: {data.get('title')}")
            return None

        # Validate key_skills is a list
        key_skills = data["key_skills"]
        if not isinstance(key_skills, list):
            logger.warning(f"VerifyOpportunity: key_skills must be a list, got {type(key_skills)} for opportunity: {data.get('title')}")
            return None

        schema = OpportunitySchema(
            title=data["title"],
            description=data["description"],
            platform_name=data["platform_name"],
            deadline=deadline,
            key_skills=key_skills,
            opportunity_type=data["opportunity_type"],
            know_more_link=data["know_more_link"],
            location=data.get("location", "remote"),
            compensation=data.get("compensation", "variable"),
            platform_id=data.get("platform_id")
        )

        logger.debug(f"VerifyOpportunity: Successfully created Opportunity instance for: {data['title']}")
        return schema
    except KeyError as e:
        logger.error(f"VerifyOpportunity: Missing required field {e} for opportunity: {data.get('title', 'Unknown')}")
        return None
    except Exception as e:
        logger.error(f"VerifyOpportunity: Error creating Opportunity instance for {data.get('title', 'Unknown')}: {e}", exc_info=True)
        return None
