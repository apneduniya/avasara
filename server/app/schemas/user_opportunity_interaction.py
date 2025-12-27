import typing as t

from app.models.core.base import BaseSchema
from app.models.repository.user_opportunity_interaction import UserOpportunityInteractionOrm


class UserOpportunityInteractionSchema(BaseSchema):
    __orm__ = UserOpportunityInteractionOrm
    
    user_id: str
    opportunity_id: str
    interaction_type: str  # 'like' or 'dislike'
    dislike_reason: t.Optional[str] = None  # Predefined reason code: not_my_skillset, too_low_reward, wrong_location, spam_irrelevant, already_knew_this
    dislike_feedback_text: t.Optional[str] = None  # Optional user text feedback

