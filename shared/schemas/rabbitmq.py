from dataclasses import dataclass
from datetime import datetime
from typing import Any, Dict, Optional, List

from aio_pika import ExchangeType
from pydantic import BaseModel

from infra.config import config


@dataclass
class RabbitMQConfig:
    """RabbitMQ configuration"""
    url: str = ""
    host: str = "localhost"
    port: int = 5672
    username: str = "guest"
    password: str = "guest"
    virtual_host: str = "/"
    exchange_name: str = "default_exchange"
    exchange_type: ExchangeType = ExchangeType.DIRECT

    def __post_init__(self):
        """Initialize from config and convert exchange_type string to ExchangeType enum"""
        self.url = config.RABBITMQ_URL
        self.host = config.RABBITMQ_HOST
        self.port = config.RABBITMQ_PORT
        self.username = config.RABBITMQ_USERNAME
        self.password = config.RABBITMQ_PASSWORD
        self.virtual_host = config.RABBITMQ_VIRTUAL_HOST
        self.exchange_name = config.RABBITMQ_EXCHANGE_NAME
        
        if isinstance(self.exchange_type, str):
            self.exchange_type = ExchangeType[self.exchange_type.upper()]


@dataclass
class RabbitMQMessage:
    """RabbitMQ message structure"""
    body: Any
    routing_key: str
    headers: Optional[Dict[str, Any]] = None
    timestamp: Optional[datetime] = None
    
    def __post_init__(self):
        if self.timestamp is None:
            self.timestamp = datetime.utcnow()


class OpportunityNotification(BaseModel):
    """Opportunity notification data with enriched matching information"""
    username: str
    message: str
    timestamp: str  # ISO format string (e.g., "2024-01-01T00:00:00+00:00")
    
    opportunity_id: Optional[int] = None
    matched_skills: Optional[List[str]] = None
    opportunity_type: Optional[str] = None
    location_match: Optional[bool] = None
