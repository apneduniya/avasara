from datetime import datetime
from typing import Optional, Dict

from pydantic import BaseModel


class StatusSchema(BaseModel):
    """Status information for the application."""
    status: str
    environment: str
    version: str
    timestamp: datetime
    database: dict
    redis: Optional[dict] = None
    rabbitmq: Optional[dict] = None
    scheduler: Optional[dict] = None
    background_workers: Optional[Dict[str, dict]] = None
