from dataclasses import dataclass
from datetime import datetime
from typing import Any, Dict, Optional, List
from aio_pika import ExchangeType
from pydantic import BaseModel
from app.core.config import config


@dataclass
class RabbitMQConfig:
    """RabbitMQ configuration"""
    url: str = config.RABBITMQ_URL
    host: str = config.RABBITMQ_HOST
    port: int = config.RABBITMQ_PORT
    username: str = config.RABBITMQ_USERNAME
    password: str = config.RABBITMQ_PASSWORD
    virtual_host: str = config.RABBITMQ_VIRTUAL_HOST
    exchange_name: str = config.RABBITMQ_EXCHANGE_NAME
    exchange_type: ExchangeType = ExchangeType.DIRECT

    def __post_init__(self):
        """Convert exchange_type string to ExchangeType enum"""
        if isinstance(self.exchange_type, str):
            self.exchange_type = ExchangeType[self.exchange_type.upper()]
    
    @property
    def has_url(self) -> bool:
        """Check if a valid RabbitMQ URL is configured"""
        return bool(self.url and self.url.strip())


@dataclass
class RabbitMQMessage:
    """RabbitMQ message structure"""
    body: Any
    routing_key: str
    headers: Optional[Dict[str, Any]] = None
    timestamp: datetime = datetime.utcnow() 


class OpportunityNotification(BaseModel):
    """Opportunity notification data with enriched matching information"""
    username: str
    message: str
    timestamp: str  # ISO format string (e.g., "2024-01-01T00:00:00+00:00")
    
    opportunity_id: Optional[int] = None
    matched_skills: Optional[List[str]] = None
    opportunity_type: Optional[str] = None
    location_match: Optional[bool] = None