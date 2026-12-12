"""Message broker factory for selecting and creating broker instances."""

import logging
from enum import Enum
from typing import Any

from .base import MessageBroker

logger = logging.getLogger(__name__)


class BrokerType(str, Enum):
    """Supported message broker types."""

    REDIS = "redis"
    KAFKA = "kafka"
    SQS = "sqs"


def get_broker(
    broker_type: BrokerType | str,
    connection_url: str,
    **kwargs: Any,
) -> MessageBroker:
    """Create a message broker instance.

    Args:
        broker_type: Type of broker to create
        connection_url: Connection URL/string for the broker
        **kwargs: Additional broker-specific configuration

    Returns:
        MessageBroker instance

    Raises:
        ValueError: If broker type is not supported
        ImportError: If required dependencies are not installed

    Example:
        >>> broker = get_broker(BrokerType.REDIS, "redis://localhost:6379")
        >>> await broker.connect()
        >>> await broker.publish("trades", message)
    """
    if isinstance(broker_type, str):
        broker_type = BrokerType(broker_type.lower())

    if broker_type == BrokerType.REDIS:
        from .redis_backend import RedisMessageBroker

        return RedisMessageBroker(connection_url, **kwargs)

    elif broker_type == BrokerType.KAFKA:
        from .kafka_backend import KafkaMessageBroker

        return KafkaMessageBroker(connection_url, **kwargs)

    elif broker_type == BrokerType.SQS:
        from .sqs_backend import SQSMessageBroker

        return SQSMessageBroker(connection_url, **kwargs)

    else:
        raise ValueError(f"Unsupported broker type: {broker_type}")


def get_broker_from_config() -> MessageBroker:
    """Create a message broker from application configuration.

    Reads broker configuration from environment/settings and creates
    the appropriate broker instance.

    Returns:
        Configured MessageBroker instance
    """
    from ..config import get_settings

    settings = get_settings()

    # Get broker type from settings (default to redis for backward compatibility)
    broker_type_str = getattr(settings, "broker_type", "redis")
    broker_type = BrokerType(broker_type_str.lower())

    # Get connection URL based on broker type
    if broker_type == BrokerType.REDIS:
        connection_url = getattr(settings, "redis_url", "redis://localhost:6379/0")

    elif broker_type == BrokerType.KAFKA:
        connection_url = getattr(settings, "kafka_bootstrap_servers", "localhost:9092")

    elif broker_type == BrokerType.SQS:
        connection_url = getattr(settings, "aws_region", "us-east-1")

    else:
        raise ValueError(f"Unsupported broker type: {broker_type}")

    # Get additional configuration
    kwargs: dict[str, Any] = {}

    if broker_type == BrokerType.SQS:
        kwargs["aws_access_key_id"] = getattr(settings, "aws_access_key_id", None)
        kwargs["aws_secret_access_key"] = getattr(settings, "aws_secret_access_key", None)

    logger.info(f"Creating {broker_type.value} message broker")
    return get_broker(broker_type, connection_url, **kwargs)
