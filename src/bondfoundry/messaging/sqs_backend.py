"""AWS SQS message broker backend."""

import asyncio
import json
import logging
from typing import Any

from .base import Message, MessageBroker, MessageHandler, MessageStatus

logger = logging.getLogger(__name__)

# Boto3 is optional - only import if available
try:
    import aioboto3

    SQS_AVAILABLE = True
except ImportError:
    SQS_AVAILABLE = False
    aioboto3 = None


class SQSMessageBroker(MessageBroker):
    """AWS SQS message broker.

    Provides reliable, scalable message queuing using AWS Simple Queue Service.
    Supports both standard and FIFO queues.

    Requires: pip install aioboto3
    """

    def __init__(
        self,
        connection_url: str = "us-east-1",  # AWS region
        queue_prefix: str = "bondfoundry-",
        visibility_timeout: int = 30,
        wait_time_seconds: int = 20,  # Long polling
        **kwargs: Any,
    ) -> None:
        """Initialize SQS broker.

        Args:
            connection_url: AWS region name
            queue_prefix: Prefix for queue names
            visibility_timeout: Message visibility timeout in seconds
            wait_time_seconds: Long polling wait time
            **kwargs: Additional AWS configuration (aws_access_key_id, aws_secret_access_key, etc.)
        """
        if not SQS_AVAILABLE:
            raise ImportError(
                "SQS support requires aioboto3. Install with: pip install aioboto3"
            )

        super().__init__(connection_url, **kwargs)
        self.region = connection_url
        self.queue_prefix = queue_prefix
        self.visibility_timeout = visibility_timeout
        self.wait_time_seconds = wait_time_seconds
        self._session: Any = None
        self._sqs_client: Any = None
        self._queue_urls: dict[str, str] = {}
        self._consuming = False
        self._consume_tasks: list[asyncio.Task] = []
        self._receipt_handles: dict[str, str] = {}  # message_id -> receipt_handle

    async def connect(self) -> None:
        """Connect to AWS SQS."""
        if self._connected:
            return

        self._session = aioboto3.Session(
            region_name=self.region,
            aws_access_key_id=self.config.get("aws_access_key_id"),
            aws_secret_access_key=self.config.get("aws_secret_access_key"),
        )

        # Create SQS client
        self._sqs_client = await self._session.client("sqs").__aenter__()
        self._connected = True
        logger.info(f"Connected to AWS SQS in {self.region}")

    async def disconnect(self) -> None:
        """Disconnect from AWS SQS."""
        await self.stop_consuming()

        if self._sqs_client:
            await self._sqs_client.__aexit__(None, None, None)
            self._sqs_client = None

        self._queue_urls.clear()
        self._connected = False
        logger.info("Disconnected from AWS SQS")

    async def _get_or_create_queue(self, topic: str) -> str:
        """Get or create an SQS queue for a topic.

        Args:
            topic: Topic name (becomes queue name with prefix)

        Returns:
            Queue URL
        """
        if topic in self._queue_urls:
            return self._queue_urls[topic]

        queue_name = f"{self.queue_prefix}{topic}"

        queue_url: str
        try:
            # Try to get existing queue
            response = await self._sqs_client.get_queue_url(QueueName=queue_name)
            queue_url = str(response["QueueUrl"])
        except self._sqs_client.exceptions.QueueDoesNotExist:
            # Create new queue
            response = await self._sqs_client.create_queue(
                QueueName=queue_name,
                Attributes={
                    "VisibilityTimeout": str(self.visibility_timeout),
                    "ReceiveMessageWaitTimeSeconds": str(self.wait_time_seconds),
                },
            )
            queue_url = str(response["QueueUrl"])
            logger.info(f"Created SQS queue: {queue_name}")

        self._queue_urls[topic] = queue_url
        return queue_url

    async def publish(self, topic: str, message: Message) -> str:
        """Publish message to SQS queue.

        Args:
            topic: Topic/queue name
            message: Message to publish

        Returns:
            SQS Message ID
        """
        if not self._sqs_client:
            raise RuntimeError("Not connected to SQS")

        message.topic = topic
        queue_url = await self._get_or_create_queue(topic)

        response = await self._sqs_client.send_message(
            QueueUrl=queue_url,
            MessageBody=json.dumps(message.to_dict()),
            MessageAttributes={
                "MessageId": {
                    "DataType": "String",
                    "StringValue": message.id,
                },
            },
        )

        sqs_message_id: str = response["MessageId"]
        logger.debug(f"Published message {message.id} to {topic}, sqs_id={sqs_message_id}")
        return sqs_message_id

    async def subscribe(self, topic: str, handler: MessageHandler) -> None:
        """Subscribe to an SQS queue.

        Args:
            topic: Topic/queue name
            handler: Message handler function
        """
        if not self._sqs_client:
            raise RuntimeError("Not connected to SQS")

        # Ensure queue exists
        await self._get_or_create_queue(topic)
        self.register_handler(topic, handler)
        logger.info(f"Subscribed to SQS queue {topic}")

    async def start_consuming(self) -> None:
        """Start consuming messages from subscribed queues."""
        if self._consuming:
            return

        self._consuming = True

        # Create a consume task for each topic
        for topic in self._handlers.keys():
            task = asyncio.create_task(self._consume_queue(topic))
            self._consume_tasks.append(task)

        logger.info(f"Started consuming from {len(self._handlers)} queues")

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

    async def _consume_queue(self, topic: str) -> None:
        """Consume messages from a single queue.

        Args:
            topic: Topic/queue name
        """
        handler = self._handlers.get(topic)
        if not handler:
            return

        queue_url = self._queue_urls.get(topic)
        if not queue_url:
            queue_url = await self._get_or_create_queue(topic)

        while self._consuming:
            try:
                # Long poll for messages
                response = await self._sqs_client.receive_message(
                    QueueUrl=queue_url,
                    MaxNumberOfMessages=10,
                    WaitTimeSeconds=self.wait_time_seconds,
                    AttributeNames=["All"],
                    MessageAttributeNames=["All"],
                )

                messages = response.get("Messages", [])

                for sqs_msg in messages:
                    try:
                        body = json.loads(sqs_msg["Body"])
                        message = Message.from_dict(body)
                        message.status = MessageStatus.PROCESSING

                        # Store receipt handle for acknowledgment
                        self._receipt_handles[message.id] = sqs_msg["ReceiptHandle"]

                        # Call handler
                        if asyncio.iscoroutinefunction(handler):
                            await handler(message)
                        else:
                            await asyncio.get_event_loop().run_in_executor(
                                None, handler, message
                            )

                        # Acknowledge on success
                        await self.acknowledge(message)

                    except Exception as e:
                        logger.error(f"Error processing SQS message: {e}")
                        # Message will be redelivered after visibility timeout

            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Error in consume loop for {topic}: {e}")
                await asyncio.sleep(1)

    async def acknowledge(self, message: Message) -> None:
        """Acknowledge message (delete from SQS)."""
        if not self._sqs_client:
            return

        receipt_handle = self._receipt_handles.pop(message.id, None)
        if not receipt_handle:
            logger.warning(f"No receipt handle for message {message.id}")
            return

        queue_url = self._queue_urls.get(message.topic)
        if not queue_url:
            return

        try:
            await self._sqs_client.delete_message(
                QueueUrl=queue_url,
                ReceiptHandle=receipt_handle,
            )
            message.status = MessageStatus.COMPLETED
            logger.debug(f"Acknowledged message {message.id}")
        except Exception as e:
            logger.error(f"Failed to acknowledge message {message.id}: {e}")

    async def reject(self, message: Message, requeue: bool = True) -> None:
        """Reject a message.

        Args:
            message: Message to reject
            requeue: Whether to requeue (make visible immediately)
        """
        if not self._sqs_client:
            return

        receipt_handle = self._receipt_handles.get(message.id)
        if not receipt_handle:
            return

        queue_url = self._queue_urls.get(message.topic)
        if not queue_url:
            return

        message.retry_count += 1

        if requeue and message.retry_count < message.max_retries:
            # Make message visible immediately for retry
            try:
                await self._sqs_client.change_message_visibility(
                    QueueUrl=queue_url,
                    ReceiptHandle=receipt_handle,
                    VisibilityTimeout=0,  # Make visible immediately
                )
                message.status = MessageStatus.RETRYING
                logger.info(f"Requeuing message {message.id}")
            except Exception as e:
                logger.error(f"Failed to requeue message {message.id}: {e}")
        else:
            # Max retries exceeded - delete and log
            message.status = MessageStatus.FAILED
            logger.warning(
                f"Message {message.id} failed after {message.retry_count} attempts"
            )
            await self.acknowledge(message)
            # Could send to dead letter queue here

    async def health_check(self) -> bool:
        """Check SQS connection health."""
        if not self._sqs_client:
            return False
        try:
            # List queues as health check
            await self._sqs_client.list_queues(MaxResults=1)
            return True
        except Exception:
            return False
