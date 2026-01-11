import typing as t
from typing import cast
from datetime import datetime

from shared.models.core.base import BaseSchema
from shared.models.user_opportunity_interaction import UserOpportunityInteractionOrm


class UserOpportunityInteractionSchema(BaseSchema):
    __orm__ = UserOpportunityInteractionOrm
    
    user_id: str
    opportunity_id: str
    interaction_type: str  # 'like' or 'dislike'
    dislike_reason: t.Optional[str] = None  # Predefined reason code: not_my_skillset, too_low_reward, wrong_location, spam_irrelevant, already_knew_this
    dislike_feedback_text: t.Optional[str] = None  # Optional user text feedback
    feedback_rating: t.Optional[int] = None  # 1-5 stars rating
    feedback_reason: t.Optional[str] = None  # Reason for feedback
    feedback_timestamp: t.Optional[datetime] = None  # When feedback was given

    def to_orm(self) -> UserOpportunityInteractionOrm:
        """Convert schema to ORM model."""
        orm = UserOpportunityInteractionOrm()

        setattr(orm, 'user_id', self.user_id)
        setattr(orm, 'opportunity_id', self.opportunity_id)
        setattr(orm, 'interaction_type', self.interaction_type)
        setattr(orm, 'dislike_reason', self.dislike_reason)
        setattr(orm, 'dislike_feedback_text', self.dislike_feedback_text)
        setattr(orm, 'feedback_rating', self.feedback_rating)
        setattr(orm, 'feedback_reason', self.feedback_reason)
        setattr(orm, 'feedback_timestamp', self.feedback_timestamp)

        return orm

    @classmethod
    def from_orm_entity(cls, orm: UserOpportunityInteractionOrm) -> "UserOpportunityInteractionSchema":
        """Create schema from ORM entity."""
        return cls(
            id=cast(int | None, orm.id),
            created_at=cast(datetime, orm.created_at),
            updated_at=cast(datetime, orm.updated_at),
            user_id=cast(str, orm.user_id),
            opportunity_id=cast(str, orm.opportunity_id),
            interaction_type=cast(str, orm.interaction_type),
            dislike_reason=cast(str | None, orm.dislike_reason),
            dislike_feedback_text=cast(str | None, orm.dislike_feedback_text),
            feedback_rating=cast(int | None, orm.feedback_rating),
            feedback_reason=cast(str | None, orm.feedback_reason),
            feedback_timestamp=cast(datetime | None, orm.feedback_timestamp),
        )

