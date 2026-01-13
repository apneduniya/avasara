from typing import Any

from fastapi import APIRouter, HTTPException, Query, Depends, Request
from fastapi_restful.cbv import cbv
from starlette.responses import Response
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.logging import logger
from app.core.auth import get_current_user_id
from infra.postgres import get_db
from app.core.rate_limit import authenticated_rate_limit, public_rate_limit
from app.core.metrics import (
    track_invite_code_created,
    track_invite_code_validated,
    track_invite_code_redeemed
)
from infra.config import config
from shared.schemas.invite_code import (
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
        authenticated_user_id: str = Depends(get_current_user_id),
        db: AsyncSession = Depends(get_db)
    ):
        """Create a new invite code."""
        logger.info(f"Creating invite code for authenticated user: {authenticated_user_id}")
        try:
            invite_code = await self.invite_code_service.create_invite_code(
                created_by_id=authenticated_user_id,
                request=create_invite_code_request,
                session=db
            )
            
            if config.METRICS_ENABLED:
                track_invite_code_created(authenticated_user_id)
            
            return BackendAPIResponse[InviteCodeResponse](
                success=True,
                message="Invite code created successfully",
                data=invite_code
            )
        except Exception as e:
            logger.error(f"Error creating invite code: {e}", exc_info=True)
            raise HTTPException(status_code=500, detail=str(e))
    
    @invite_code_router.post(
        "/validate",
        response_model=BackendAPIResponse[dict],
        status_code=200
    )
    @public_rate_limit(requests=20, period=60)
    async def validate_invite_code(
        self, 
        request: Request, 
        response: Response, 
        validate_invite_code_request: ValidateInviteCodeRequest,
        db: AsyncSession = Depends(get_db)
    ):
        """Validate an invite code."""
        try:
            is_valid, error_message, inviter_user_id = await self.invite_code_service.validate_invite_code(
                validate_invite_code_request, 
                session=db
            )
            
            if is_valid:
                if config.METRICS_ENABLED:
                    track_invite_code_validated("valid")
                return BackendAPIResponse[dict](
                    success=True,
                    message="Invite code is valid",
                    data={"valid": True, "inviter_user_id": inviter_user_id}
                )
            else:
                if config.METRICS_ENABLED:
                    track_invite_code_validated("invalid")
                return BackendAPIResponse[dict](
                    success=False,
                    message=error_message or "Invalid invite code",
                    data={"valid": False, "error": error_message}
                )
        except Exception as e:
            logger.error(f"Error validating invite code: {e}", exc_info=True)
            raise HTTPException(status_code=500, detail=str(e))
    
    @invite_code_router.post(
        "/redeem",
        response_model=BackendAPIResponse[dict],
        status_code=200
    )
    @public_rate_limit(requests=5, period=60)
    async def redeem_invite_code(
        self, 
        request: Request, 
        response: Response, 
        redeem_invite_code_request: ValidateInviteCodeRequest,
        db: AsyncSession = Depends(get_db)
    ):
        """Redeem an invite code."""
        try:
            is_valid, error_message, inviter_user_id = await self.invite_code_service.redeem_invite_code(
                redeem_invite_code_request, 
                session=db
            )
            
            if is_valid:
                if config.METRICS_ENABLED:
                    track_invite_code_redeemed("success")
                return BackendAPIResponse[dict](
                    success=True,
                    message="Invite code redeemed successfully",
                    data={"valid": True, "redeemed": True, "inviter_user_id": inviter_user_id}
                )
            else:
                if config.METRICS_ENABLED:
                    track_invite_code_redeemed("failed")
                return BackendAPIResponse[dict](
                    success=False,
                    message=error_message or "Failed to redeem invite code",
                    data={"valid": False, "redeemed": False, "error": error_message}
                )
        except Exception as e:
            logger.error(f"Error redeeming invite code: {e}", exc_info=True)
            raise HTTPException(status_code=500, detail=str(e))
    
    @invite_code_router.get(
        "/my-codes",
        response_model=BackendAPIResponse[list[InviteCodeSchema]],
        status_code=200
    )
    @authenticated_rate_limit(requests=30, period=60)
    async def get_my_invite_codes(
        self,
        request: Request,
        response: Response,
        authenticated_user_id: str = Depends(get_current_user_id),
        db: AsyncSession = Depends(get_db)
    ):
        """Get all invite codes created by the authenticated user."""
        try:
            invite_codes = await self.invite_code_service.get_invite_codes_by_creator(authenticated_user_id, session=db)
            return BackendAPIResponse[list[InviteCodeSchema]](
                success=True,
                message="Invite codes retrieved successfully",
                data=invite_codes
            )
        except Exception as e:
            logger.error(f"Error retrieving invite codes: {e}", exc_info=True)
            raise HTTPException(status_code=500, detail=str(e))
    
    @invite_code_router.post(
        "/{invite_code_id}/revoke",
        response_model=BackendAPIResponse[dict],
        status_code=200
    )
    @authenticated_rate_limit(requests=10, period=60)
    async def revoke_invite_code(
        self,
        invite_code_id: str,
        request: Request,
        response: Response,
        authenticated_user_id: str = Depends(get_current_user_id),
        db: AsyncSession = Depends(get_db)
    ):
        """Revoke an invite code."""
        try:
            success = await self.invite_code_service.revoke_invite_code(invite_code_id, authenticated_user_id, session=db)
            if success:
                return BackendAPIResponse[dict](success=True, message="Invite code revoked successfully", data={"revoked": True})
            else:
                raise HTTPException(status_code=404, detail="Invite code not found")
        except HTTPException:
            raise
        except Exception as e:
            logger.error(f"Error revoking invite code: {e}", exc_info=True)
            raise HTTPException(status_code=500, detail=str(e))
