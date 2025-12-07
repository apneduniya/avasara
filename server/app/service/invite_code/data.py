import hashlib
import secrets
from datetime import datetime
from typing import Optional, List

from fastapi import HTTPException

from app.core.logging import logger
from app.repository.invite_code import InviteCodeRepository
from app.schemas.invite_code import (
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
        store_raw_code: bool = True
    ) -> InviteCodeResponse:
        """
        Create a new invite code.
        
        Args:
            created_by_id (str): The user ID creating the code
            request (CreateInviteCodeRequest): Creation request parameters
            store_raw_code (bool): Whether to store the raw code (default: True)
            
        Returns:
            InviteCodeResponse: The created invite code details
        """
        logger.info(f"Creating invite code for user: {created_by_id}")
        
        # Generate code
        raw_code = self._generate_code()
        code_hash = self._hash_code(raw_code)
        
        # Check if code hash already exists (very unlikely but handle it)
        existing = await self.invite_code_repository.get_by_code_hash(code_hash)
        if existing:
            logger.warning("Code hash collision detected, regenerating...")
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
        
        # Save to database
        orm = invite_code_schema.to_orm()
        await self.invite_code_repository.save(orm)
        
        logger.info(f"Created invite code with ID: {orm.id}")
        
        return InviteCodeResponse(
            code=raw_code,
            expires_at=request.expires_at,
            max_uses=request.max_uses,
            email=request.email,
            metadata=request.metadata,
        )
    
    async def validate_invite_code(
        self,
        request: ValidateInviteCodeRequest
    ) -> tuple[bool, Optional[str], Optional[str]]:
        """
        Validate an invite code without redeeming it.
        
        This only checks if the code is valid, but does NOT increment usage count.
        Use this when user first visits with an invite code to check if it's valid.
        
        Args:
            request (ValidateInviteCodeRequest): Validation request with code and optional email
            
        Returns:
            tuple[bool, Optional[str], Optional[str]]: (is_valid, error_message, inviter_user_id)
            - is_valid: Whether the code is valid
            - error_message: Error message if invalid, None if valid
            - inviter_user_id: The user_id of the person who created the invite code
        """
        logger.info(f"Validating invite code (without redeeming): {request.code[:10]}...")
        
        # Hash the provided code
        code_hash = self._hash_code(request.code)
        
        # Find the invite code
        invite_code_orm = await self.invite_code_repository.get_by_code_hash(code_hash)
        
        if not invite_code_orm:
            logger.warning(f"Invite code not found: {request.code[:10]}...")
            return False, "Invalid invite code", None
        
        # Check if revoked
        if invite_code_orm.revoked_at:
            logger.warning(f"Invite code is revoked: {invite_code_orm.id}")
            return False, "This invite code has been revoked", None
        
        # Check expiration
        if invite_code_orm.expires_at and invite_code_orm.expires_at < datetime.utcnow():
            logger.warning(f"Invite code expired: {invite_code_orm.id}")
            return False, "This invite code has expired", None
        
        # Check usage limit
        if invite_code_orm.used_count >= invite_code_orm.max_uses:
            logger.warning(f"Invite code usage limit reached: {invite_code_orm.id}")
            return False, "This invite code has reached its usage limit", None
        
        # Check email restriction
        if invite_code_orm.email:
            if not request.email:
                logger.warning(f"Email required for invite code: {invite_code_orm.id}")
                return False, "Email is required for this invite code", None
            if invite_code_orm.email.lower() != request.email.lower():
                logger.warning(f"Email mismatch for invite code: {invite_code_orm.id}")
                return False, "This invite code is restricted to a different email", None
        
        # All checks passed - code is valid
        inviter_user_id = invite_code_orm.created_by_id
        
        logger.info(f"Invite code is valid (not redeemed): {invite_code_orm.id}, inviter: {inviter_user_id}")
        return True, None, inviter_user_id
    
    async def redeem_invite_code(
        self,
        request: ValidateInviteCodeRequest
    ) -> tuple[bool, Optional[str], Optional[str]]:
        """
        Redeem an invite code (increment usage count).
        
        This should be called when the user actually completes registration/onboarding.
        First validates the code, then redeems it if valid.
        
        Args:
            request (ValidateInviteCodeRequest): Redemption request with code and optional email
            
        Returns:
            tuple[bool, Optional[str], Optional[str]]: (is_valid, error_message, inviter_user_id)
            - is_valid: Whether the code was successfully redeemed
            - error_message: Error message if redemption failed, None if successful
            - inviter_user_id: The user_id of the person who created the invite code
        """
        logger.info(f"Redeeming invite code: {request.code[:10]}...")
        
        # First validate the code
        is_valid, error_message, inviter_user_id = await self.validate_invite_code(request)
        
        if not is_valid:
            return False, error_message, None
        
        # Code is valid - now redeem it (increment usage count)
        code_hash = self._hash_code(request.code)
        invite_code_orm = await self.invite_code_repository.get_by_code_hash(code_hash)
        
        if not invite_code_orm:
            logger.error(f"Invite code not found during redemption (should not happen): {request.code[:10]}...")
            return False, "Invite code not found", None
        
        # Increment usage count
        await self.invite_code_repository.increment_used_count(str(invite_code_orm.id))
        
        logger.info(f"Successfully redeemed invite code: {invite_code_orm.id}, inviter: {inviter_user_id}")
        return True, None, inviter_user_id
    
    async def get_invite_codes_by_creator(self, created_by_id: str) -> List[InviteCodeSchema]:
        """
        Get all invite codes created by a user.
        
        Args:
            created_by_id (str): The user ID
            
        Returns:
            List[InviteCodeSchema]: List of invite codes
        """
        logger.debug(f"Getting invite codes for creator: {created_by_id}")
        
        invite_codes_orm = await self.invite_code_repository.get_by_created_by_id(created_by_id)
        
        invite_codes = []
        for orm in invite_codes_orm:
            invite_codes.append(InviteCodeSchema.from_orm_entity(orm))
        
        logger.debug(f"Found {len(invite_codes)} invite codes for creator: {created_by_id}")
        return invite_codes
    
    async def get_invite_code_by_id(self, invite_code_id: str) -> Optional[InviteCodeSchema]:
        """
        Get an invite code by its ID.
        
        Args:
            invite_code_id (str): The UUID of the invite code
            
        Returns:
            Optional[InviteCodeSchema]: The invite code if found, None otherwise
        """
        logger.debug(f"Getting invite code by ID: {invite_code_id}")
        
        invite_code_orm = await self.invite_code_repository.get_by_id(invite_code_id)
        
        if not invite_code_orm:
            return None
        
        return InviteCodeSchema.from_orm_entity(invite_code_orm)
    
    async def revoke_invite_code(self, invite_code_id: str, user_id: str) -> bool:
        """
        Revoke an invite code.
        
        Args:
            invite_code_id (str): The UUID of the invite code
            user_id (str): The user ID attempting to revoke (must be the creator)
            
        Returns:
            bool: True if revoked successfully, False otherwise
            
        Raises:
            HTTPException: If the user is not the creator of the invite code
        """
        logger.info(f"Revoking invite code: {invite_code_id} by user: {user_id}")
        
        # First verify ownership
        invite_code = await self.get_invite_code_by_id(invite_code_id)
        if not invite_code:
            logger.warning(f"Invite code not found: {invite_code_id}")
            return False
        
        if invite_code.created_by_id != user_id:
            logger.warning(f"User {user_id} attempted to revoke invite code {invite_code_id} created by {invite_code.created_by_id}")
            raise HTTPException(
                status_code=403,
                detail="You can only revoke your own invite codes"
            )
        
        result = await self.invite_code_repository.revoke(invite_code_id)
        
        if result:
            logger.info(f"Successfully revoked invite code: {invite_code_id}")
            return True
        else:
            logger.warning(f"Failed to revoke invite code (not found): {invite_code_id}")
            return False
