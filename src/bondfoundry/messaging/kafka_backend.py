"""Apache Kafka message broker backend."""

import asyncio
import json
import logging
from typing import Any

from .base import Message, MessageBroker, MessageHandler, MessageStatus

logger = logging.getLogger(__name__)

# Kafka client is optional - only import if available
try:
    from aiokafka import AIOKafkaConsumer, AIOKafkaProducer

    KAFKA_AVAILABLE = True
except ImportError:
    KAFKA_AVAILABLE = False
    AIOKafkaConsumer = None
    AIOKafkaProducer = None


class KafkaMessageBroker(MessageBroker):
    """Apache Kafka message broker.

    Provides high-throughput, distributed message processing with
    partition-based parallelism.

    Requires: pip install aiokafka
    """

    def __init__(
        self,
        connection_url: str = "localhost:9092",
        consumer_group: str = "bondfoundry",
        client_id: str = "bondfoundry-client",
        **kwargs: Any,
    ) -> None:
        """Initialize Kafka broker.

        Args:
            connection_url: Kafka bootstrap servers (comma-separated)
            consumer_group: Consumer group ID
            client_id: Client identifier
            **kwargs: Additional Kafka configuration
        """
        if not KAFKA_AVAILABLE:
            raise ImportError(
                "Kafka support requires aiokafka. Install with: pip install aiokafka"
            )

        super().__init__(connection_url, **kwargs)
        self.bootstrap_servers = connection_url.split(",")
        self.consumer_group = consumer_group
        self.client_id = client_id
        self._producer: Any = None
        self._consumers: dict[str, Any] = {}
        self._consuming = False
        self._consume_tasks: list[asyncio.Task] = []

    async def connect(self) -> None:
        """Connect to Kafka."""
        if self._connected:
            return

        # Create producer
        self._producer = AIOKafkaProducer(
            bootstrap_servers=self.bootstrap_servers,
            client_id=self.client_id,
            value_serializer=lambda v: json.dumps(v).encode("utf-8"),
            key_serializer=lambda k: k.encode("utf-8") if k else None,
        )
        await self._producer.start()
        self._connected = True
        logger.info(f"Connected to Kafka at {self.connection_url}")

    async def disconnect(self) -> None:
        """Disconnect from Kafka."""
        await self.stop_consuming()

        # Stop producer
        if self._producer:
            await self._producer.stop()
            self._producer = None

        # Stop consumers
        for consumer in self._consumers.values():
            await consumer.stop()
        self._consumers.clear()

        self._connected = False
        logger.info("Disconnected from Kafka")

    async def publish(self, topic: str, message: Message) -> str:
        """Publish message to Kafka topic.

        Args:
            topic: Kafka topic name
            message: Message to publish

        Returns:
            Message ID
        """
        if not self._producer:
            raise RuntimeError("Not connected to Kafka")

        message.topic = topic
        data = message.to_dict()

        # Send to Kafka
        result = await self._producer.send_and_wait(
            topic,
            value=data,
            key=message.id,
        )

        logger.debug(
            f"Published message {message.id} to {topic}, "
            f"partition={result.partition}, offset={result.offset}"
        )
        return message.id

    async def subscribe(self, topic: str, handler: MessageHandler) -> None:
        """Subscribe to a Kafka topic.

        Args:
            topic: Kafka topic name
            handler: Message handler function
        """
        if topic in self._consumers:
            logger.warning(f"Already subscribed to {topic}")
            return

        # Create consumer for this topic
        consumer = AIOKafkaConsumer(
            topic,
            bootstrap_servers=self.bootstrap_servers,
            group_id=self.consumer_group,
            client_id=f"{self.client_id}-{topic}",
            value_deserializer=lambda v: json.loads(v.decode("utf-8")),
            auto_offset_reset="earliest",
            enable_auto_commit=False,  # Manual commit for reliability
        )
        await consumer.start()
        self._consumers[topic] = consumer
        self.register_handler(topic, handler)
        logger.info(f"Subscribed to Kafka topic {topic}")

    async def start_consuming(self) -> None:
        """Start consuming messages from subscribed topics."""
        if self._consuming:
            return

        self._consuming = True

        # Create a consume task for each topic
        for topic, consumer in self._consumers.items():
            task = asyncio.create_task(self._consume_topic(topic, consumer))
            self._consume_tasks.append(task)

        logger.info(f"Started consuming from {len(self._consumers)} topics")

    async def stop_consuming(self) -> None:
        """Stop consuming messages."""
        self._consuming = False

        # Cancel all consume tasks
        for task in self._consume_tasks:
            task.cancel()
            try:
                await task
            except asyncio.CancelledError:
                pass

        self._consume_tasks.clear()
        logger.info("Stopped consuming messages")

    async def _consume_topic(self, topic: str, consumer: Any) -> None:
        """Consume messages from a single topic.

        Args:
            topic: Topic name
            consumer: Kafka consumer instance
        """
        handler = self._handlers.get(topic)
        if not handler:
            return

        while self._consuming:
            try:
                # Poll for messages with timeout
                msg_batch = await consumer.getmany(timeout_ms=1000, max_records=10)

                for _tp, messages in msg_batch.items():
                    for record in messages:
                        try:
                            message = Message.from_dict(record.value)
                            message.status = MessageStatus.PROCESSING

                            # Call handler (sync handlers run in executor)
                            if asyncio.iscoroutinefunction(handler):
                                await handler(message)
                            else:
                                await asyncio.get_event_loop().run_in_executor(
                                    None, handler, message
                                )

                            # Commit offset on success
                            await consumer.commit()
                            message.status = MessageStatus.COMPLETED
                            logger.debug(
                                f"Processed message {message.id} from {topic}"
                            )

                        except Exception as e:
                            logger.error(
                                f"Error processing message from {topic}: {e}"
                            )
                            # Don't commit - message will be redelivered

            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Error in consume loop for {topic}: {e}")
                await asyncio.sleep(1)

    async def acknowledge(self, message: Message) -> None:
        """Acknowledge message (commits offset in Kafka)."""
        # Offset commit is handled in _consume_topic
        message.status = MessageStatus.COMPLETED

    async def reject(self, message: Message, requeue: bool = True) -> None:
        """Reject a message.

        In Kafka, rejecting without commit causes automatic redelivery.
        """
        message.retry_count += 1

        if message.retry_count >= message.max_retries:
            message.status = MessageStatus.FAILED
            logger.warning(
                f"Message {message.id} failed after {message.retry_count} attempts"
            )
            # Could send to dead letter topic here
        else:
            message.status = MessageStatus.RETRYING
            logger.info(
                f"Message {message.id} will be redelivered, "
                f"attempt {message.retry_count}"
            )

    async def health_check(self) -> bool:
        """Check Kafka connection health."""
        if not self._producer:
            return False
        try:
            # Try to get cluster metadata
            await self._producer.client.check_version()
            return True
        except Exception:
            return False
