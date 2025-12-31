import typing as t


from pydantic import BaseModel


T = t.TypeVar('T')


class ErrorDetail(BaseModel):
    """Detailed error information"""
    code: str
    message: str
    field: t.Optional[str] = None  # Field name if validation error


class FrontendAPIResponse(BaseModel, t.Generic[T]):
    """
    Generic API response model for frontend
    """
    success: bool
    message: t.Optional[str] = None
    data: t.Optional[T] = None
    error: t.Optional[str] = None
    error_code: t.Optional[str] = None
    error_details: t.Optional[t.List[ErrorDetail]] = None


class BackendAPIResponse(BaseModel, t.Generic[T]):
    """
    Generic API response model for backend
    """
    success: bool
    message: t.Optional[str] = None
    data: t.Optional[T] = None
    error: t.Optional[str] = None
    error_code: t.Optional[str] = None
    error_details: t.Optional[t.List[ErrorDetail]] = None
    success: bool
    message: t.Optional[str] = None
    data: t.Optional[T] = None
    error: t.Optional[str] = None