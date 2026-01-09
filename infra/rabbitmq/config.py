import os
from pydantic_settings import BaseSettings
from aio_pika import ExchangeType


class RabbitMQConfig(BaseSettings):
    """RabbitMQ configuration"""
    RABBITMQ_URL: str = os.getenv("RABBITMQ_URL", "")
    RABBITMQ_HOST: str = os.getenv("RABBITMQ_HOST", "localhost")
    RABBITMQ_PORT: int = int(os.getenv("RABBITMQ_PORT", "5672"))
    RABBITMQ_USERNAME: str = os.getenv("RABBITMQ_USERNAME", "guest")
    RABBITMQ_PASSWORD: str = os.getenv("RABBITMQ_PASSWORD", "guest")
    RABBITMQ_VIRTUAL_HOST: str = os.getenv("RABBITMQ_VIRTUAL_HOST", "/")
    RABBITMQ_EXCHANGE_NAME: str = os.getenv("RABBITMQ_EXCHANGE_NAME", "default_exchange")
    RABBITMQ_EXCHANGE_TYPE: str = os.getenv("RABBITMQ_EXCHANGE_TYPE", "direct")

    @property
    def exchange_type(self) -> ExchangeType:
        return ExchangeType[self.RABBITMQ_EXCHANGE_TYPE.upper()]


rabbitmq_config = RabbitMQConfig()
