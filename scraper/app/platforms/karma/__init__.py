"""
Karma platform adapters.
"""

from app.platforms.karma.karma_grants import KarmaGrantsResourceHub
from app.platforms.karma.routes import KarmaAPIRoutes

__all__ = ["KarmaGrantsResourceHub", "KarmaAPIRoutes"]
