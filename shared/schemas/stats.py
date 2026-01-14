from pydantic import BaseModel


class OpportunityValueSchema(BaseModel):
    """Schema for opportunity value with currency symbol and amount."""
    symbol: str
    amount: int


class PublicOpportunitiesStatsSchema(BaseModel):
    """Schema for public opportunities statistics."""
    total_opportunity_value: OpportunityValueSchema
    opportunity_listed: int
