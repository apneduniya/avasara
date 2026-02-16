"""
Opportunity repository for the scraper.
"""

import logging
from typing import List, Optional

from sqlalchemy import select

from shared.models.opportunity import OpportunityOrm
from shared.schemas.opportunity import OpportunitySchema
from infra.postgres import get_db_session

logger = logging.getLogger(__name__)


class OpportunityRepository:
    """Repository for opportunity database operations."""
    
    async def create(self, opportunity: OpportunitySchema) -> OpportunitySchema:
        """Create a new opportunity in the database.
        
        Args:
            opportunity: Opportunity schema to create
            
        Returns:
            Created opportunity with ID
        """
        async with get_db_session() as session:
            # Convert key_skills and technical_skills lists to comma-separated strings for DB
            key_skills_str = ", ".join(opportunity.key_skills) if opportunity.key_skills else ""
            technical_skills_str = ", ".join(opportunity.technical_skills) if opportunity.technical_skills else ""
            
            orm_obj = OpportunityOrm(
                title=opportunity.title,
                description=opportunity.description,
                platform_name=opportunity.platform_name,
                company_name=opportunity.company_name,
                company_logo=opportunity.company_logo,
                deadline=opportunity.deadline,
                key_skills=key_skills_str,
                technical_skills=technical_skills_str,
                opportunity_type=opportunity.opportunity_type,
                location=opportunity.location,
                latitude=opportunity.latitude,
                longitude=opportunity.longitude,
                reward_amount=opportunity.reward_amount,
                reward_type=opportunity.reward_type,
                currency=opportunity.currency,
                time_commitment=opportunity.time_commitment,
                know_more_link=opportunity.know_more_link,
                platform_id=opportunity.platform_id,
                slug=opportunity.slug,
                exclusive=opportunity.exclusive,
                active=opportunity.active,
                is_verified=opportunity.is_verified,
                is_featured=opportunity.is_featured,
                is_archived=opportunity.is_archived,
                duplicate_of_id=opportunity.duplicate_of_id,
                duplicate_score=opportunity.duplicate_score,
                details=opportunity.details.model_dump(mode='json') if opportunity.details else None
            )
            session.add(orm_obj)
            await session.flush()
            
            # Return updated schema with ID
            result = OpportunitySchema.from_orm_entity(orm_obj)
            return result
    
    async def get_by_platform_name_and_multiple_platform_ids(
        self, 
        platform_name: str, 
        platform_ids: List[str]
    ) -> List[OpportunityOrm]:
        """Get opportunities by platform name and multiple platform IDs.
        
        Args:
            platform_name: Name of the platform
            platform_ids: List of platform-specific IDs
            
        Returns:
            List of matching opportunities
        """
        async with get_db_session() as session:
            stmt = select(OpportunityOrm).where(
                OpportunityOrm.platform_name == platform_name,
                OpportunityOrm.platform_id.in_(platform_ids)
            )
            result = await session.execute(stmt)
            return list(result.scalars().all())
    
    async def get_by_id(self, opportunity_id: int) -> Optional[OpportunityOrm]:
        """Get an opportunity by ID.
        
        Args:
            opportunity_id: ID of the opportunity
            
        Returns:
            Opportunity if found, None otherwise
        """
        async with get_db_session() as session:
            stmt = select(OpportunityOrm).where(OpportunityOrm.id == opportunity_id)
            result = await session.execute(stmt)
            return result.scalar_one_or_none()

    async def is_slug_available(self, slug: str) -> bool:
        """Check if a slug is available.
        
        Args:
            slug: Slug to check
            
        Returns:
            True if slug is available, False otherwise
        """
        async with get_db_session() as session:
            stmt = select(OpportunityOrm).where(OpportunityOrm.slug == slug)
            result = await session.execute(stmt)
            return result.scalar_one_or_none() is None

    async def get_active_by_company(self, company_name: str) -> List[OpportunityOrm]:
        """Get active opportunities for a specific company.
        
        Args:
            company_name: Name of the company to search for
            
        Returns:
            List of matching active opportunities
        """
        if not company_name:
            return []
            
        async with get_db_session() as session:
            # Search for similar company names to catch variations
            # We'll fetch active ones that are not already archived
            stmt = select(OpportunityOrm).where(
                OpportunityOrm.company_name.ilike(f"%{company_name[:5]}%"),
                OpportunityOrm.active == True,
                OpportunityOrm.is_archived == False
            )
            result = await session.execute(stmt)
            return list(result.scalars().all())