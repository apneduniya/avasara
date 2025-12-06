"""
Authentication service module.

Provides services for verifying user authentication via better-auth.
"""

from app.service.auth.session import auth_service, AuthService

__all__ = ["auth_service", "AuthService"]

