"""Base classes and protocols for message brokers."""

import uuid
from abc import ABC, abstractmethod
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any


class MessageStatus(str, Enum):
    """Status of a message in the queue."""

    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    RETRYING = "retrying"


@dataclass
class Message:
    """Represents a message in the queue."""

    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    topic: str = ""
    payload: dict[str, Any] = field(default_factory=dict)
    status: MessageStatus = MessageStatus.PENDING
    created_at: datetime = field(default_factory=datetime.utcnow)
    retry_count: int = 0
    max_retries: int = 3
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        """Convert message to dictionary for serialization."""
        return {
            "id": self.id,
            "topic": self.topic,
            "payload": self.payload,
            "status": self.status.value,
            "created_at": self.created_at.isoformat(),
            "retry_count": self.retry_count,
            "max_retries": self.max_retries,
            "metadata": self.metadata,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Message":
        """Create message from dictionary."""
        return cls(
            id=data.get("id", str(uuid.uuid4())),
            topic=data.get("topic", ""),
            payload=data.get("payload", {}),
            status=MessageStatus(data.get("status", "pending")),
            created_at=datetime.fromisoformat(data["created_at"])
            if "created_at" in data
            else datetime.utcnow(),
            retry_count=data.get("retry_count", 0),
            max_retries=data.get("max_retries", 3),
            metadata=data.get("metadata", {}),
        )


# Type alias for message handlers
MessageHandler = Callable[[Message], Any]


class MessageBroker(ABC):
    """Abstract base class for message brokers.

    Provides a unified interface for different messaging backends
    (Redis, Kafka, SQS, etc.).
    """

    def __init__(self, connection_url: str, **kwargs: Any) -> None:
        """Initialize the broker.

        Args:
            connection_url: Connection string for the broker
            **kwargs: Additional broker-specific configuration
        """
        self.connection_url = connection_url
        self.config = kwargs
        self._handlers: dict[str, MessageHandler] = {}
        self._connected = False

    @abstractmethod
    async def connect(self) -> None:
        """Establish connection to the broker."""
        pass

    @abstractmethod
    async def disconnect(self) -> None:
        """Close connection to the broker."""
        pass

    @abstractmethod
    async def publish(self, topic: str, message: Message) -> str:
        """Publish a message to a topic.

        Args:
            topic: Topic/queue name
            message: Message to publish

        Returns:
            Message ID
        """
        pass

    @abstractmethod
    async def subscribe(self, topic: str, handler: MessageHandler) -> None:
        """Subscribe to a topic with a handler.

        Args:
            topic: Topic/queue name
            handler: Function to handle received messages
        """
        pass

    @abstractmethod
    async def start_consuming(self) -> None:
        """Start consuming messages from subscribed topics."""
        pass

    @abstractmethod
    async def stop_consuming(self) -> None:
        """Stop consuming messages."""
        pass

    @abstractmethod
    async def acknowledge(self, message: Message) -> None:
        """Acknowledge successful processing of a message."""
        pass

    @abstractmethod
    async def reject(self, message: Message, requeue: bool = True) -> None:
        """Reject a message, optionally requeuing it.

        Args:
            message: Message to reject
            requeue: Whether to requeue the message for retry
        """
        pass

    @property
    def is_connected(self) -> bool:
        """Check if broker is connected."""
        return self._connected

    def register_handler(self, topic: str, handler: MessageHandler) -> None:
        """Register a handler for a topic.

        Args:
            topic: Topic/queue name
            handler: Function to handle messages
        """
        self._handlers[topic] = handler

    async def health_check(self) -> bool:
        """Check broker health.

        Returns:
            True if broker is healthy, False otherwise
        """
        return self._connected
