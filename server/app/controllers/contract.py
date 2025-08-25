from typing import Optional

from fastapi import APIRouter, HTTPException, Query, Depends
from fastapi_restful.cbv import cbv

from app.service.contract.get_data import SmartContractAPI
from app.types.contract import UserRegistrationStatus
from app.types.base import BackendAPIResponse
from app.core.logging import logger


contract_router = APIRouter()


@cbv(contract_router)
class ContractController:
    def __init__(self):
        self.smart_contract_service = SmartContractAPI()

    @contract_router.get("/check-user-registration", response_model=BackendAPIResponse[UserRegistrationStatus])
    async def check_user_registration(
        self,
        username: str = Query(..., description="Username to check registration status for"),
    ) -> BackendAPIResponse[UserRegistrationStatus]:
        """
        Check if a user is registered in the system based on their username.
        """
        logger.info(f"Checking user registration status for username: {username}")
        
        if not username or not username.strip():
            logger.warning("Empty username provided for registration check")
            raise HTTPException(status_code=400, detail="Username cannot be empty")
        
        try:
            logger.debug(f"Calling smart contract service for username: {username}")
            registration_status = self.smart_contract_service.check_user_registration(username)
            logger.info(f"Registration check completed for username: {username}, is_registered: {registration_status.is_registered}")
            
            return BackendAPIResponse(
                success=True,
                message="User registration status retrieved successfully",
                data=registration_status
            )
            
        except ValueError as e:
            logger.warning(f"Validation error checking user registration for {username}: {str(e)}")
            raise HTTPException(
                status_code=400,
                detail=str(e)
            )
        except Exception as e:
            logger.error(f"Unexpected error checking user registration for {username}: {str(e)}", exc_info=True)
            raise HTTPException(
                status_code=500,
                detail="An error occurred while checking user registration"
            ) 