

from app.schemas.opportunity import OpportunitySchema


def format_opportunity(opportunity: OpportunitySchema):
    """
    Format an opportunity into a Telegram message
    """
    title = opportunity.title
    description = opportunity.description
    opportunity_type = opportunity.opportunity_type.capitalize()
    location = opportunity.location
    deadline = opportunity.deadline
    link = opportunity.know_more_link
    company_name = opportunity.company_name
    company_logo = opportunity.company_logo

    message = (
        f"*{title}*\n"
        f"{description}\n\n"
        f"💼 Type: {opportunity_type}\n"
    )
    
    if company_name:
        message += f"🏢 Company: {company_name}\n"
    
    if company_logo:
        message += f"🖼️ [Logo]({company_logo})\n"
    
    message += (
        f"🌍 Location: {location}\n"
        f"⏳ Deadline: {deadline}\n"
        f"🔗 [Know More]({link})"
    )
    
    return message
