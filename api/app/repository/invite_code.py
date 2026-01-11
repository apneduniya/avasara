from typing import Optional, List, cast
from datetime import datetime, timezone

from sqlalchemy import select, and_, or_

from shared.models.invite_code import InviteCodeOrm
from repository.base import GenericRepository
from infra.postgres.session import get_db_session
from core.logging import logger


class InviteCodeRepository(GenericRepository[InviteCodeOrm]):
    """
    Repository class for managing invite code-related database operations.
    
    This repository provides methods to interact with invite code data in the database,
    including retrieving codes by hash, email, creator, and validation queries.
    """
    
    def __init__(self):
        super().__init__(InviteCodeOrm)
        logger.debug("Initialized InviteCodeRepository")
    
    async def get_by_code_hash(self, code_hash: str) -> Optional[InviteCodeOrm]:
        """
        Retrieve an invite code by its hash.
        
        Args:
            code_hash (str): The hash of the invite code
            
        Returns:
            InviteCodeOrm: The invite code record if found, None otherwise
        """
        logger.debug(f"Searching for invite code by hash: {code_hash[:10]}...")
        
        if not code_hash or not code_hash.strip():
            logger.warning("Empty code hash provided to get_by_code_hash")
            return None
        
        async with get_db_session() as session:
            try:
                stmt = select(InviteCodeOrm).where(InviteCodeOrm.code_hash == code_hash)
                result = await session.execute(stmt)
                invite_code = result.scalar_one_or_none()
                
                if invite_code:
                    logger.debug(f"Found invite code with hash: {code_hash[:10]}...")
                else:
                    logger.debug(f"No invite code found for hash: {code_hash[:10]}...")
                
                return invite_code
            except Exception as e:
                logger.error(f"Error retrieving invite code by hash: {e}", exc_info=True)
                raise
    
    async def get_by_created_by_id(self, created_by_id: str) -> List[InviteCodeOrm]:
        """
        Retrieve all invite codes created by a specific user.
        
        Args:
            created_by_id (str): The user ID who created the codes
            
        Returns:
            List[InviteCodeOrm]: List of invite codes created by the user
        """
        logger.debug(f"Searching for invite codes created by user: {created_by_id}")
        
        if not created_by_id or not created_by_id.strip():
            logger.warning("Empty created_by_id provided")
            return []
        
        async with get_db_session() as session:
            try:
                stmt = select(InviteCodeOrm).where(
                    InviteCodeOrm.created_by_id == created_by_id
                ).order_by(InviteCodeOrm.created_at.desc())
                result = await session.execute(stmt)
                invite_codes = list(result.scalars().all())
                
                logger.debug(f"Found {len(invite_codes)} invite codes for user: {created_by_id}")
                return invite_codes
            except Exception as e:
                logger.error(f"Error retrieving invite codes by created_by_id {created_by_id}: {e}", exc_info=True)
                raise
    
    async def increment_used_count(self, invite_code_id: str) -> Optional[InviteCodeOrm]:
        """
        Increment the used_count and update last_used_at for an invite code.
        
        Args:
            invite_code_id (str): The UUID of the invite code
            
        Returns:
            InviteCodeOrm: The updated invite code, or None if not found
        """
        logger.debug(f"Incrementing used count for invite code: {invite_code_id}")
        
        async with get_db_session() as session:
            try:
                # Get the invite code
                stmt = select(InviteCodeOrm).where(InviteCodeOrm.id == invite_code_id)
                result = await session.execute(stmt)
                invite_code = result.scalar_one_or_none()
                
                if not invite_code:
                    logger.warning(f"Invite code not found: {invite_code_id}")
                    return None
                
                # Update counts
                current_count = cast(int, invite_code.used_count)
                setattr(invite_code, 'used_count', current_count + 1)
                setattr(invite_code, 'last_used_at', datetime.now(timezone.utc))
                
                await session.flush()
                await session.commit()
                
                logger.debug(f"Updated invite code {invite_code_id}: used_count={invite_code.used_count}")
                return invite_code
            except Exception as e:
                logger.error(f"Error incrementing used count for invite code {invite_code_id}: {e}", exc_info=True)
                raise
    
    async def revoke(self, invite_code_id: str) -> Optional[InviteCodeOrm]:
        """
        Revoke an invite code by setting revoked_at timestamp.
        
        Args:
            invite_code_id (str): The UUID of the invite code
            
        Returns:
            InviteCodeOrm: The updated invite code, or None if not found
        """
        logger.debug(f"Revoking invite code: {invite_code_id}")
        
        async with get_db_session() as session:
            try:
                stmt = select(InviteCodeOrm).where(InviteCodeOrm.id == invite_code_id)
                result = await session.execute(stmt)
                invite_code = result.scalar_one_or_none()
                
                if not invite_code:
                    logger.warning(f"Invite code not found: {invite_code_id}")
                    return None
                
                # revoke at
                setattr(invite_code, 'revoked_at', datetime.now(timezone.utc))
                
                await session.flush()
                await session.commit()
                
                logger.debug(f"Revoked invite code: {invite_code_id}")
                return invite_code
            except Exception as e:
                logger.error(f"Error revoking invite code {invite_code_id}: {e}", exc_info=True)
                raise
