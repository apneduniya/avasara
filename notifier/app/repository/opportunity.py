"""
Opportunity repository for the notifier.
"""

import logging
from typing import Optional

from sqlalchemy import select

from shared.models.opportunity import OpportunityOrm
from shared.schemas.opportunity import OpportunitySchema
from infra.postgres import get_db_session

logger = logging.getLogger(__name__)


class OpportunityRepository:
    """Repository for opportunity database operations."""
    
    async def get_by_id(self, opportunity_id: int) -> Optional[OpportunitySchema]:
        """Get an opportunity by ID.
        
        Args:
            opportunity_id: ID of the opportunity
            
        Returns:
            OpportunitySchema if found, None otherwise
        """
        async with get_db_session() as session:
            stmt = select(OpportunityOrm).where(OpportunityOrm.id == opportunity_id)
            result = await session.execute(stmt)
            orm_obj = result.scalar_one_or_none()
            
            if orm_obj:
                return OpportunitySchema.from_orm_entity(orm_obj)
            return None
