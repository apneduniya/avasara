from datetime import datetime
from typing import Optional

from pydantic import BaseModel


class StatusSchema(BaseModel):
    """Status information for the application."""
    status: str
    environment: str
    version: str
    timestamp: datetime
    database: dict
    scheduler: Optional[dict] = None
