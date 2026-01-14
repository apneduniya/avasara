import json
import logging

from fastapi.encoders import jsonable_encoder
from starlette.requests import Request
from starlette.responses import JSONResponse
from starlette.status import HTTP_422_UNPROCESSABLE_ENTITY, HTTP_500_INTERNAL_SERVER_ERROR

from app.core.error_codes import ErrorCode, ErrorMessage
from app.type_defs.base import ErrorDetail

logger = logging.getLogger(__name__)


def _build_validation_errors(exc, title):
    """Build validation error response with error codes"""
    error_details = [
        ErrorDetail(
            code=ErrorCode.VALIDATION_ERROR.value,
            message=error["msg"],
            field="/".join(map(str, error["loc"]))
        ).model_dump()
        for error in exc.errors()
    ]
    
    return {
        "errors": error_details,
        "error_code": ErrorCode.VALIDATION_ERROR.value,
        "message": ErrorMessage.get_message(ErrorCode.VALIDATION_ERROR)
    }


def _build_error_dict(title, msg, error_code: ErrorCode | None = None):
    """Build error response with error code"""
    code = error_code.value if error_code else ErrorCode.INTERNAL_SERVER_ERROR.value
    user_message = ErrorMessage.get_message(error_code) if error_code else msg
    
    return {
        "errors": [
            {
                "code": code,
                "message": user_message,
            }
        ],
        "error_code": code,
        "message": user_message
    }


async def req_validation_handler(request, exc):
    return JSONResponse(
        status_code=HTTP_422_UNPROCESSABLE_ENTITY,
        content=jsonable_encoder(
            _build_validation_errors(exc, "Request Validation Error")
        ),
    )


async def validation_handler(request, exc):
    return JSONResponse(
        status_code=HTTP_422_UNPROCESSABLE_ENTITY,
        content=jsonable_encoder(
            _build_validation_errors(exc, "Validation Error")
        ),
    )


async def http_exception_handler(request, exc):
    """Handle HTTP exceptions with error codes"""
    # Map common HTTP status codes to error codes
    error_code_map = {
        401: ErrorCode.AUTHENTICATION_REQUIRED,
        403: ErrorCode.INSUFFICIENT_PERMISSIONS,
        404: ErrorCode.RESOURCE_NOT_FOUND,
        409: ErrorCode.RESOURCE_CONFLICT,
        429: ErrorCode.RATE_LIMIT_EXCEEDED,
        503: ErrorCode.SERVICE_UNAVAILABLE,
    }
    
    error_code = error_code_map.get(exc.status_code)
    error_dict = _build_error_dict("HTTP Exception", exc.detail, error_code or ErrorCode.INTERNAL_SERVER_ERROR)
    
    return JSONResponse(
        status_code=exc.status_code,
        content=jsonable_encoder(error_dict),
    )


async def http_error_handler(request, exc):
    data = json.loads(exc.response.text)
    message = "Error"
    if "error_message" in data:
        message = data['error_message']
    elif "message" in data:
        message = data['message']

    logger.exception(f"{message} : {exc.response.url}")
    return JSONResponse(
        status_code=HTTP_500_INTERNAL_SERVER_ERROR,
        content=jsonable_encoder(
            _build_error_dict("Http Error", exc.detail)
        )
    )


async def unhandled_exception_handler(request: Request, exc: Exception):
    """
    Global exception handler for all unhandled exceptions.
    
    This handler catches any exceptions that weren't handled by specific handlers,
    logs them with full details, and returns a sanitized error response to the client.
    
    In production, this prevents sensitive information from being exposed to users.
    """
    logger.exception(
        f"Unhandled exception: {type(exc).__name__}",
        exc_info=exc,
        extra={
            "path": request.url.path,
            "method": request.method,
            "client": request.client.host if request.client else None,
            "request_id": getattr(request.state, 'request_id', None),
        }
    )
    
    # In production, return generic error message
    # In development, include more details
    import os
    environment = os.getenv("ENVIRONMENT", "development")
    
    if environment == "production":
        error_message = ErrorMessage.get_message(ErrorCode.INTERNAL_SERVER_ERROR)
    else:
        error_message = f"Unhandled exception: {type(exc).__name__}: {str(exc)}"
    
    return JSONResponse(
        status_code=HTTP_500_INTERNAL_SERVER_ERROR,
        content=jsonable_encoder(
            _build_error_dict("Internal Server Error", error_message, ErrorCode.INTERNAL_SERVER_ERROR)
        ),
    )


async def attribute_error_handler(request, exc):
    return JSONResponse(
        status_code=HTTP_422_UNPROCESSABLE_ENTITY,
        content=jsonable_encoder(
            _build_error_dict("Attribute Error", str(exc))
        )
    )