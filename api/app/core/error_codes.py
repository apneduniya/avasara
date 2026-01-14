"""
Error codes for standardized error responses.
"""

import typing as t
from enum import Enum


class ErrorCode(str, Enum):
    """Standard error codes for API responses"""
    
    # Authentication & Authorization (1xxx)
    AUTHENTICATION_REQUIRED = "AUTH_001"
    INVALID_TOKEN = "AUTH_002"
    TOKEN_EXPIRED = "AUTH_003"
    INSUFFICIENT_PERMISSIONS = "AUTH_004"
    INVALID_BOT_SIGNATURE = "AUTH_005"
    
    # Validation Errors (2xxx)
    VALIDATION_ERROR = "VAL_001"
    INVALID_INPUT = "VAL_002"
    MISSING_REQUIRED_FIELD = "VAL_003"
    INVALID_FORMAT = "VAL_004"
    
    # Resource Errors (3xxx)
    RESOURCE_NOT_FOUND = "RES_001"
    RESOURCE_ALREADY_EXISTS = "RES_002"
    RESOURCE_CONFLICT = "RES_003"
    
    # Server Errors (5xxx)
    INTERNAL_SERVER_ERROR = "SRV_001"
    DATABASE_ERROR = "SRV_002"
    EXTERNAL_SERVICE_ERROR = "SRV_003"
    RATE_LIMIT_EXCEEDED = "SRV_004"
    
    # Service Unavailable (6xxx)
    SERVICE_UNAVAILABLE = "UNAV_001"
    DATABASE_UNAVAILABLE = "UNAV_002"
    REDIS_UNAVAILABLE = "UNAV_003"
    RABBITMQ_UNAVAILABLE = "UNAV_004"


class ErrorMessage:
    """User-friendly error messages"""
    
    MESSAGES = {
        ErrorCode.AUTHENTICATION_REQUIRED: "Authentication is required to access this resource",
        ErrorCode.INVALID_TOKEN: "The provided authentication token is invalid",
        ErrorCode.TOKEN_EXPIRED: "Your session has expired. Please log in again",
        ErrorCode.INSUFFICIENT_PERMISSIONS: "You do not have permission to perform this action",
        ErrorCode.INVALID_BOT_SIGNATURE: "Invalid bot authentication signature",
        
        ErrorCode.VALIDATION_ERROR: "The request data is invalid",
        ErrorCode.INVALID_INPUT: "One or more input fields are invalid",
        ErrorCode.MISSING_REQUIRED_FIELD: "A required field is missing",
        ErrorCode.INVALID_FORMAT: "The data format is invalid",
        
        ErrorCode.RESOURCE_NOT_FOUND: "The requested resource was not found",
        ErrorCode.RESOURCE_ALREADY_EXISTS: "This resource already exists",
        ErrorCode.RESOURCE_CONFLICT: "The request conflicts with the current state of the resource",
        
        ErrorCode.INTERNAL_SERVER_ERROR: "An internal server error occurred. Please try again later",
        ErrorCode.DATABASE_ERROR: "A database error occurred. Please try again later",
        ErrorCode.EXTERNAL_SERVICE_ERROR: "An external service error occurred. Please try again later",
        ErrorCode.RATE_LIMIT_EXCEEDED: "Too many requests. Please try again later",
        
        ErrorCode.SERVICE_UNAVAILABLE: "The service is temporarily unavailable",
        ErrorCode.DATABASE_UNAVAILABLE: "The database is temporarily unavailable",
        ErrorCode.REDIS_UNAVAILABLE: "The cache service is temporarily unavailable",
        ErrorCode.RABBITMQ_UNAVAILABLE: "The message queue is temporarily unavailable",
    }
    
    @classmethod
    def get_message(cls, error_code: ErrorCode, custom_message: t.Optional[str] = None) -> str:
        """
        Get user-friendly error message for an error code.
        
        Args:
            error_code: The error code
            custom_message: Optional custom message to override default
            
        Returns:
            User-friendly error message
        """
        if custom_message:
            return custom_message
        return cls.MESSAGES.get(error_code, "An error occurred")

