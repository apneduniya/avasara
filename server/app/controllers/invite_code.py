from typing import List

from fastapi import APIRouter, HTTPException, Query, Depends, Request
from fastapi_restful.cbv import cbv
from starlette.responses import Response

from app.core.logging import logger
from app.core.auth import get_current_user_id
from app.core.rate_limit import authenticated_rate_limit, public_rate_limit
from app.core.metrics import (
    track_invite_code_created,
    track_invite_code_validated,
    track_invite_code_redeemed
)
from app.config.settings import config
from app.schemas.invite_code import (
    CreateInviteCodeRequest,
    ValidateInviteCodeRequest,
    InviteCodeResponse,
    InviteCodeSchema,
)
from app.service.invite_code.data import InviteCodeService
from app.type_defs.base import BackendAPIResponse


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
    @authenticated_rate_limit(requests=10, period=60)  # Creating invite codes should be limited
    async def create_invite_code(
        self,
        request: Request,
        response: Response,
        create_invite_code_request: CreateInviteCodeRequest,
        authenticated_user_id: str = Depends(get_current_user_id)
    ):
        """
        Create a new invite code.
        
        Requires authentication. Users can only create invite codes for themselves.
        """
        logger.info(f"Creating invite code for authenticated user: {authenticated_user_id}")
        
        try:
            invite_code = await self.invite_code_service.create_invite_code(
                created_by_id=authenticated_user_id,
                request=create_invite_code_request
            )
            
            logger.info(f"Successfully created invite code for user: {authenticated_user_id}")
            
            # Track metrics
            if config.METRICS_ENABLED:
                track_invite_code_created(authenticated_user_id)
            
            return BackendAPIResponse[InviteCodeResponse](
                success=True,
                message="Invite code created successfully",
                data=invite_code
            )
        except Exception as e:
            logger.error(f"Error creating invite code for user {authenticated_user_id}: {e}", exc_info=True)
            raise HTTPException(
                status_code=500,
                detail=f"Error creating invite code: {e}"
            )
    
    @invite_code_router.post(
        "/validate",
        response_model=BackendAPIResponse[dict],
        status_code=200
    )
    @public_rate_limit(requests=20, period=60)  # Public validation endpoint
    async def validate_invite_code(self, request: Request, response: Response, validate_invite_code_request: ValidateInviteCodeRequest):
        """
        Validate an invite code
        
        This endpoint only checks if the code is valid. It does NOT increment usage count.
        Use this when user first visits with an invite code to check validity.
        
        Checks:
        - Code validity
        - Expiration
        - Usage limits
        - Email restrictions (if applicable)
        - Revocation status
        
        The code will NOT be redeemed until /redeem is called.
        """
        logger.info(f"Validating invite code (without redeeming): {validate_invite_code_request.code[:10]}...")
        
        try:
            is_valid, error_message, inviter_user_id = await self.invite_code_service.validate_invite_code(validate_invite_code_request)
            
            if is_valid:
                logger.info(f"Invite code validation successful, inviter: {inviter_user_id}")
                
                # Track metrics
                if config.METRICS_ENABLED:
                    track_invite_code_validated("valid")
                
                return BackendAPIResponse[dict](
                    success=True,
                    message="Invite code is valid",
                    data={
                        "valid": True,
                        "inviter_user_id": inviter_user_id  # Return inviter so frontend can record it during onboarding
                    }
                )
            else:
                logger.warning(f"Invite code validation failed: {error_message}")
                
                # Track metrics
                if config.METRICS_ENABLED:
                    track_invite_code_validated("invalid")
                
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
    
    @invite_code_router.post(
        "/redeem",
        response_model=BackendAPIResponse[dict],
        status_code=200
    )
    @public_rate_limit(requests=5, period=60)  # Critical: redemption should be limited
    async def redeem_invite_code(self, request: Request, response: Response, redeem_invite_code_request: ValidateInviteCodeRequest):
        """
        Redeem an invite code (increment usage count).
        
        This endpoint validates the code and then redeems it by incrementing the usage count.
        Call this when the user actually completes registration/onboarding.
        
        This will:
        - Validate the code (check expiration, usage limits, etc.)
        - Increment the usage count
        - Return the inviter_user_id for recording
        
        Use this after the user has successfully registered/onboarded.
        """
        logger.info(f"Redeeming invite code: {redeem_invite_code_request.code[:10]}...")
        
        try:
            is_valid, error_message, inviter_user_id = await self.invite_code_service.redeem_invite_code(redeem_invite_code_request)
            
            if is_valid:
                logger.info(f"Invite code redemption successful, inviter: {inviter_user_id}")
                
                # Track metrics
                if config.METRICS_ENABLED:
                    track_invite_code_redeemed("success")
                
                return BackendAPIResponse[dict](
                    success=True,
                    message="Invite code has been redeemed successfully",
                    data={
                        "valid": True,
                        "redeemed": True,
                        "inviter_user_id": inviter_user_id
                    }
                )
            else:
                logger.warning(f"Invite code redemption failed: {error_message}")
                
                # Track metrics
                if config.METRICS_ENABLED:
                    track_invite_code_redeemed("failed")
                
                return BackendAPIResponse[dict](
                    success=False,
                    message=error_message or "Failed to redeem invite code",
                    data={"valid": False, "redeemed": False, "error": error_message}
                )
        except Exception as e:
            logger.error(f"Error redeeming invite code: {e}", exc_info=True)
            raise HTTPException(
                status_code=500,
                detail=f"Error redeeming invite code: {e}"
            )
    
    @invite_code_router.get(
        "/my-codes",
        response_model=BackendAPIResponse[List[InviteCodeSchema]],
        status_code=200
    )
    @authenticated_rate_limit(requests=30, period=60)  # Moderate rate limit
    async def get_my_invite_codes(
        self,
        request: Request,
        response: Response,
        authenticated_user_id: str = Depends(get_current_user_id)
    ):
        """
        Get all invite codes created by the authenticated user.
        
        Requires authentication. Users can only see their own invite codes.
        """
        logger.info(f"Getting invite codes for authenticated user: {authenticated_user_id}")
        
        try:
            invite_codes = await self.invite_code_service.get_invite_codes_by_creator(authenticated_user_id)
            
            logger.info(f"Found {len(invite_codes)} invite codes for user: {authenticated_user_id}")
            
            return BackendAPIResponse[List[InviteCodeSchema]](
                success=True,
                message="Invite codes retrieved successfully",
                data=invite_codes
            )
        except Exception as e:
            logger.error(f"Error getting invite codes for user {authenticated_user_id}: {e}", exc_info=True)
            raise HTTPException(
                status_code=500,
                detail=f"Error retrieving invite codes: {e}"
            )
    
    @invite_code_router.post(
        "/{invite_code_id}/revoke",
        response_model=BackendAPIResponse[dict],
        status_code=200
    )
    @authenticated_rate_limit(requests=10, period=60)  # Revocation should be limited
    async def revoke_invite_code(
        self,
        invite_code_id: str,
        request: Request,
        response: Response,
        authenticated_user_id: str = Depends(get_current_user_id)
    ):
        """
        Revoke an invite code.
        
        Requires authentication. Users can only revoke their own invite codes.
        This will mark the code as revoked, preventing future use.
        """
        logger.info(f"Revoking invite code: {invite_code_id} by authenticated user: {authenticated_user_id}")
        
        try:
            success = await self.invite_code_service.revoke_invite_code(invite_code_id, authenticated_user_id)
            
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
