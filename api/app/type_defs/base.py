from typing import TypeVar, Generic
from pydantic import BaseModel


T = TypeVar('T')


class ErrorDetail(BaseModel):
    """Detailed error information"""
    code: str
    message: str
    field: str | None = None  # Field name if validation error


class FrontendAPIResponse(BaseModel, Generic[T]):
    """
    Generic API response model for frontend
    """
    success: bool
    message: str | None = None
    data: T | None = None
    error: str | None = None
    error_code: str | None = None
    error_details: list[ErrorDetail] | None = None


class BackendAPIResponse(BaseModel, Generic[T]):
    """
    Generic API response model for backend
    """
    success: bool
    message: str | None = None
    data: T | None = None
    error: str | None = None
    error_code: str | None = None
    error_details: list[ErrorDetail] | None = None