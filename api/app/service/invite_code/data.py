import hashlib
import secrets
import typing as t
from typing import cast

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.logging import logger
from app.repository.invite_code import InviteCodeRepository
from shared.constants.timestamp import utc_now, UTCDateTime
from shared.schemas.invite_code import (
    InviteCodeSchema,
    CreateInviteCodeRequest,
    ValidateInviteCodeRequest,
    InviteCodeResponse,
)


class InviteCodeService:
    """
    Service class for managing invite code operations.
    
    Handles:
    - Code generation using secure random tokens
    - Code hashing for secure storage
    - Code validation and redemption
    - Usage tracking
    - Expiration and revocation checks
    """
    
    def __init__(self):
        self.invite_code_repository = InviteCodeRepository()
        logger.debug("Initialized InviteCodeService")
    
    def _generate_code(self) -> str:
        """
        Generate a random invite code.
        
        Returns:
            str: A random URL-safe code (43 characters, 256 bits of entropy)
        """
        # Generate a random code using secrets module for cryptographically secure randomness
        # 32 bytes = 256 bits of entropy, token_urlsafe produces URL-safe base64 encoding
        code = secrets.token_urlsafe(32)
        return code
    
    def _hash_code(self, code: str) -> str:
        """
        Hash an invite code for secure storage.
        
        Uses SHA-256 to create a hash that can be stored in the database
        without exposing the actual code. This prevents code enumeration attacks.
        
        Args:
            code (str): The raw invite code
            
        Returns:
            str: SHA-256 hash of the code (hexadecimal)
        """
        return hashlib.sha256(code.encode('utf-8')).hexdigest()
    
    async def create_invite_code(
        self,
        created_by_id: str,
        request: CreateInviteCodeRequest,
        store_raw_code: bool = True,
        session: AsyncSession | None = None
    ) -> InviteCodeResponse:
        """Create a new invite code."""
        logger.info(f"Creating invite code for user: {created_by_id}")
        
        # Generate code
        raw_code = self._generate_code()
        code_hash = self._hash_code(raw_code)
        
        # Check if code hash already exists
        existing = await self.invite_code_repository.get_by_code_hash(code_hash, session=session)
        if existing:
            raw_code = self._generate_code()
            code_hash = self._hash_code(raw_code)
        
        # Create schema
        invite_code_schema = InviteCodeSchema(
            code_hash=code_hash,
            raw_code=raw_code if store_raw_code else None,
            email=request.email,
            created_by_id=created_by_id,
            max_uses=request.max_uses,
            used_count=0,
            expires_at=request.expires_at,
            revoked_at=None,
            metadata=request.metadata,
            last_used_at=None,
        )
        
        # Save to database using shared session
        orm = invite_code_schema.to_orm()
        await self.invite_code_repository.save(orm, session=session)
        
        return InviteCodeResponse(
            code=raw_code,
            expires_at=request.expires_at,
            max_uses=request.max_uses,
            email=request.email,
            metadata=request.metadata,
        )
    
    async def validate_invite_code(
        self,
        request: ValidateInviteCodeRequest,
        session: AsyncSession | None = None
    ) -> tuple[bool, str | None, str | None]:
        """Validate an invite code without redeeming it."""
        code_hash = self._hash_code(request.code)
        invite_code_orm = await self.invite_code_repository.get_by_code_hash(code_hash, session=session)
        
        if not invite_code_orm:
            return False, "Invalid invite code", None
        
        revoked_at = cast(t.Optional[UTCDateTime], invite_code_orm.revoked_at)
        if revoked_at is not None:
            return False, "This invite code has been revoked", None
        
        expires_at = cast(t.Optional[UTCDateTime], invite_code_orm.expires_at)
        if expires_at is not None and expires_at < utc_now():
            return False, "This invite code has expired", None
        
        used_count = cast(int, invite_code_orm.used_count)
        max_uses = cast(int, invite_code_orm.max_uses)
        if used_count >= max_uses:
            return False, "This invite code has reached its usage limit", None
        
        invite_email = cast(t.Optional[str], invite_code_orm.email)
        if invite_email:
            if not request.email or invite_email.lower() != request.email.lower():
                return False, "This invite code is restricted to a different email", None
        
        return True, None, cast(t.Optional[str], invite_code_orm.created_by_id)
    
    async def redeem_invite_code(
        self,
        request: ValidateInviteCodeRequest,
        session: AsyncSession | None = None
    ) -> tuple[bool, str | None, str | None]:
        """Redeem an invite code (increment usage count)."""
        is_valid, error_message, inviter_user_id = await self.validate_invite_code(request, session=session)
        if not is_valid:
            return False, error_message, None
        
        code_hash = self._hash_code(request.code)
        invite_code_orm = await self.invite_code_repository.get_by_code_hash(code_hash, session=session)
        
        if not invite_code_orm:
            return False, "Invite code not found", None
        
        await self.invite_code_repository.increment_used_count(str(invite_code_orm.id), session=session)
        return True, None, inviter_user_id
    
    async def get_invite_codes_by_creator(self, created_by_id: str, session: AsyncSession | None = None) -> list[InviteCodeSchema]:
        """Get all invite codes created by a user."""
        invite_codes_orm = await self.invite_code_repository.get_by_created_by_id(created_by_id, session=session)
        return [InviteCodeSchema.from_orm_entity(orm) for orm in invite_codes_orm]
    
    async def get_invite_code_by_id(self, invite_code_id: str, session: AsyncSession | None = None) -> InviteCodeSchema | None:
        """Get an invite code by its ID."""
        invite_code_orm = await self.invite_code_repository.get_by_id(int(invite_code_id), session=session)
        return InviteCodeSchema.from_orm_entity(invite_code_orm) if invite_code_orm else None
    
    async def revoke_invite_code(self, invite_code_id: str, user_id: str, session: AsyncSession | None = None) -> bool:
        """Revoke an invite code."""
        invite_code = await self.get_invite_code_by_id(invite_code_id, session=session)
        if not invite_code:
            return False
        
        if invite_code.created_by_id != user_id:
            from fastapi import HTTPException
            raise HTTPException(status_code=403, detail="You can only revoke your own invite codes")
        
        result = await self.invite_code_repository.revoke(invite_code_id, session=session)
        return result is not None
