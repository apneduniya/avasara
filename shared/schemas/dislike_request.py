import typing as t
from pydantic import BaseModel, field_validator


class DislikeRequestSchema(BaseModel):
    """Request schema for disliking an opportunity."""
    
    dislike_reason: t.Optional[str] = None
    dislike_feedback_text: t.Optional[str] = None
    
    @field_validator('dislike_reason')
    @classmethod
    def validate_dislike_reason(cls, v: t.Optional[str]) -> t.Optional[str]:
        """Validate that dislike_reason is one of the predefined values."""
        if v is None:
            return v
        
        valid_reasons = {
            'not_my_skillset',
            'wrong_location',
            'spam',
            'irrelevant',
            'already_knew_this',
            'other'
        }
        
        if v not in valid_reasons:
            raise ValueError(f"dislike_reason must be one of: {', '.join(valid_reasons)}")
        
        return v

