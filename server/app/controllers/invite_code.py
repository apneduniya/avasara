from typing import List

from fastapi import APIRouter, HTTPException, Query, Depends
from fastapi_restful.cbv import cbv

from app.core.logging import logger
from app.schemas.invite_code import (
    CreateInviteCodeRequest,
    ValidateInviteCodeRequest,
    InviteCodeResponse,
    InviteCodeSchema,
)
from app.service.invite_code.data import InviteCodeService
from app.types.base import BackendAPIResponse


invite_code_router = APIRouter()


@cbv(invite_code_router)
class InviteCodeController:
    def __init__(self):
        self.invite_code_service = InviteCodeService()
    
    @invite_code_router.post(
        "/",
        response_model=BackendAPIResponse[InviteCodeResponse],
        status_code=201
    )
    async def create_invite_code(
        self,
        request: CreateInviteCodeRequest,
        created_by_id: str = Query(..., description="User ID creating the invite code")
    ):
        """
        Create a new invite code.
        
        Anyone can create an invite code. The code will be generated and returned.
        """
        logger.info(f"Creating invite code for user: {created_by_id}")
        
        try:
            invite_code = await self.invite_code_service.create_invite_code(
                created_by_id=created_by_id,
                request=request
            )
            
            logger.info(f"Successfully created invite code for user: {created_by_id}")
            
            return BackendAPIResponse[InviteCodeResponse](
                success=True,
                message="Invite code created successfully",
                data=invite_code
            )
        except Exception as e:
            logger.error(f"Error creating invite code for user {created_by_id}: {e}", exc_info=True)
            raise HTTPException(
                status_code=500,
                detail=f"Error creating invite code: {e}"
            )
    
    @invite_code_router.post(
        "/validate",
        response_model=BackendAPIResponse[dict],
        status_code=200
    )
    async def validate_invite_code(self, request: ValidateInviteCodeRequest):
        """
        Validate and redeem an invite code.
        
        This will check:
        - Code validity
        - Expiration
        - Usage limits
        - Email restrictions (if applicable)
        - Revocation status
        
        If valid, the code's usage count will be incremented.
        """
        logger.info(f"Validating invite code: {request.code[:10]}...")
        
        try:
            is_valid, error_message, inviter_user_id = await self.invite_code_service.validate_and_redeem(request)
            
            if is_valid:
                logger.info(f"Invite code validation successful, inviter: {inviter_user_id}")
                return BackendAPIResponse[dict](
                    success=True,
                    message="Invite code is valid and has been redeemed",
                    data={
                        "valid": True,
                        "inviter_user_id": inviter_user_id  # Return inviter so frontend can record it during onboarding
                    }
                )
            else:
                logger.warning(f"Invite code validation failed: {error_message}")
                return BackendAPIResponse[dict](
                    success=False,
                    message=error_message or "Invalid invite code",
                    data={"valid": False, "error": error_message}
                )
        except Exception as e:
            logger.error(f"Error validating invite code: {e}", exc_info=True)
            raise HTTPException(
                status_code=500,
                detail=f"Error validating invite code: {e}"
            )
    
    @invite_code_router.get(
        "/my-codes",
        response_model=BackendAPIResponse[List[InviteCodeSchema]],
        status_code=200
    )
    async def get_my_invite_codes(
        self,
        created_by_id: str = Query(..., description="User ID to get invite codes for")
    ):
        """
        Get all invite codes created by a user.
        """
        logger.info(f"Getting invite codes for user: {created_by_id}")
        
        try:
            invite_codes = await self.invite_code_service.get_invite_codes_by_creator(created_by_id)
            
            logger.info(f"Found {len(invite_codes)} invite codes for user: {created_by_id}")
            
            return BackendAPIResponse[List[InviteCodeSchema]](
                success=True,
                message="Invite codes retrieved successfully",
                data=invite_codes
            )
        except Exception as e:
            logger.error(f"Error getting invite codes for user {created_by_id}: {e}", exc_info=True)
            raise HTTPException(
                status_code=500,
                detail=f"Error retrieving invite codes: {e}"
            )
    
    @invite_code_router.post(
        "/{invite_code_id}/revoke",
        response_model=BackendAPIResponse[dict],
        status_code=200
    )
    async def revoke_invite_code(self, invite_code_id: str):
        """
        Revoke an invite code.
        
        This will mark the code as revoked, preventing future use.
        """
        logger.info(f"Revoking invite code: {invite_code_id}")
        
        try:
            success = await self.invite_code_service.revoke_invite_code(invite_code_id)
            
            if success:
                logger.info(f"Successfully revoked invite code: {invite_code_id}")
                return BackendAPIResponse[dict](
                    success=True,
                    message="Invite code revoked successfully",
                    data={"revoked": True}
                )
            else:
                logger.warning(f"Failed to revoke invite code (not found): {invite_code_id}")
                raise HTTPException(
                    status_code=404,
                    detail="Invite code not found"
                )
        except HTTPException:
            raise
        except Exception as e:
            logger.error(f"Error revoking invite code {invite_code_id}: {e}", exc_info=True)
            raise HTTPException(
                status_code=500,
                detail=f"Error revoking invite code: {e}"
            )
