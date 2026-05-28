"""Messaging backends for BondFoundry.

This module provides pluggable message broker backends for background task processing.
Supported backends:
- Redis (default, via Dramatiq)
- Kafka
- AWS SQS
"""

from .base import Message, MessageBroker, MessageHandler
from .factory import BrokerType, get_broker

__all__ = [
    "MessageBroker",
    "MessageHandler",
    "Message",
    "get_broker",
    "BrokerType",
]
