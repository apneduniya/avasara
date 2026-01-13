from typing import List, cast
from datetime import datetime, timezone
from contextlib import AsyncExitStack

from sqlalchemy import select, and_, or_
from sqlalchemy.ext.asyncio import AsyncSession

from shared.models.invite_code import InviteCodeOrm
from app.repository.base import GenericRepository
from infra.postgres.session import get_db_session
from app.core.logging import logger


class InviteCodeRepository(GenericRepository[InviteCodeOrm]):
    """
    Repository class for managing invite code-related database operations.
    
    This repository provides methods to interact with invite code data in the database,
    including retrieving codes by hash, email, creator, and validation queries.
    """
    
    def __init__(self):
        super().__init__(InviteCodeOrm)
        logger.debug("Initialized InviteCodeRepository")
    
    async def get_by_code_hash(self, code_hash: str, session: AsyncSession | None = None) -> InviteCodeOrm | None:
        """Retrieve an invite code by its hash."""
        if not code_hash or not code_hash.strip():
            return None
        
        stmt = select(InviteCodeOrm).where(InviteCodeOrm.code_hash == code_hash)
        async with AsyncExitStack() as stack:
            s = session or await stack.enter_async_context(get_db_session())
            return (await s.execute(stmt)).scalar_one_or_none()
    
    async def get_by_created_by_id(self, created_by_id: str, session: AsyncSession | None = None) -> List[InviteCodeOrm]:
        """Retrieve all invite codes created by a specific user."""
        if not created_by_id or not created_by_id.strip():
            return []
        
        stmt = select(InviteCodeOrm).where(
            InviteCodeOrm.created_by_id == created_by_id
        ).order_by(InviteCodeOrm.created_at.desc())
        
        async with AsyncExitStack() as stack:
            s = session or await stack.enter_async_context(get_db_session())
            return list((await s.execute(stmt)).scalars().all())
    
    async def increment_used_count(self, invite_code_id: str, session: AsyncSession | None = None) -> InviteCodeOrm | None:
        """Increment the used_count and update last_used_at for an invite code."""
        async with AsyncExitStack() as stack:
            s = session or await stack.enter_async_context(get_db_session())
            # Use SELECT FOR UPDATE for atomic increment
            stmt = select(InviteCodeOrm).where(InviteCodeOrm.id == invite_code_id).with_for_update()
            invite_code = (await s.execute(stmt)).scalar_one_or_none()
            
            if not invite_code:
                return None
            
            setattr(invite_code, 'used_count', cast(int, invite_code.used_count) + 1)
            setattr(invite_code, 'last_used_at', datetime.now(timezone.utc))
            await s.flush()
            return invite_code
    
    async def revoke(self, invite_code_id: str, session: AsyncSession | None = None) -> InviteCodeOrm | None:
        """Revoke an invite code by setting revoked_at timestamp."""
        async with AsyncExitStack() as stack:
            s = session or await stack.enter_async_context(get_db_session())
            stmt = select(InviteCodeOrm).where(InviteCodeOrm.id == invite_code_id).with_for_update()
            invite_code = (await s.execute(stmt)).scalar_one_or_none()
            
            if not invite_code:
                return None
            
            setattr(invite_code, 'revoked_at', datetime.now(timezone.utc))
            await s.flush()
            return invite_code
