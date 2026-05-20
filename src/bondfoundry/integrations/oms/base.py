"""Base classes and protocols for OMS/EMS integration."""

import uuid
from abc import ABC, abstractmethod
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal
from enum import Enum
from typing import Any


class OrderSide(str, Enum):
    """Order side (buy/sell)."""

    BUY = "buy"
    SELL = "sell"


class OrderType(str, Enum):
    """Order type."""

    MARKET = "market"
    LIMIT = "limit"
    STOP = "stop"
    STOP_LIMIT = "stop_limit"


class TimeInForce(str, Enum):
    """Time in force for orders."""

    DAY = "day"  # Good for day
    GTC = "gtc"  # Good till cancelled
    IOC = "ioc"  # Immediate or cancel
    FOK = "fok"  # Fill or kill
    GTD = "gtd"  # Good till date


class OrderStatus(str, Enum):
    """Order status."""

    PENDING = "pending"  # Order created, not yet sent
    NEW = "new"  # Order accepted by OMS
    PARTIALLY_FILLED = "partially_filled"
    FILLED = "filled"
    CANCELLED = "cancelled"
    REJECTED = "rejected"
    EXPIRED = "expired"
    PENDING_CANCEL = "pending_cancel"
    PENDING_REPLACE = "pending_replace"


@dataclass
class Order:
    """Represents a trading order."""

    instrument_id: str
    side: OrderSide
    quantity: Decimal
    order_type: OrderType = OrderType.LIMIT
    price: Decimal | None = None  # Required for limit orders
    stop_price: Decimal | None = None  # Required for stop orders
    time_in_force: TimeInForce = TimeInForce.DAY
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    client_order_id: str | None = None
    status: OrderStatus = OrderStatus.PENDING
    filled_quantity: Decimal = Decimal("0")
    average_price: Decimal | None = None
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)
    account: str | None = None
    broker: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        """Validate order after initialization."""
        if self.client_order_id is None:
            self.client_order_id = self.id

    @property
    def remaining_quantity(self) -> Decimal:
        """Calculate remaining quantity to fill."""
        return self.quantity - self.filled_quantity

    @property
    def is_active(self) -> bool:
        """Check if order is still active."""
        return self.status in {
            OrderStatus.NEW,
            OrderStatus.PARTIALLY_FILLED,
            OrderStatus.PENDING_CANCEL,
            OrderStatus.PENDING_REPLACE,
        }

    @property
    def is_complete(self) -> bool:
        """Check if order is complete (filled, cancelled, etc.)."""
        return self.status in {
            OrderStatus.FILLED,
            OrderStatus.CANCELLED,
            OrderStatus.REJECTED,
            OrderStatus.EXPIRED,
        }

    @property
    def signed_quantity(self) -> Decimal:
        """Get signed quantity (positive for buy, negative for sell)."""
        return self.quantity if self.side == OrderSide.BUY else -self.quantity

    def to_dict(self) -> dict[str, Any]:
        """Convert order to dictionary."""
        return {
            "id": self.id,
            "client_order_id": self.client_order_id,
            "instrument_id": self.instrument_id,
            "side": self.side.value,
            "quantity": str(self.quantity),
            "order_type": self.order_type.value,
            "price": str(self.price) if self.price else None,
            "stop_price": str(self.stop_price) if self.stop_price else None,
            "time_in_force": self.time_in_force.value,
            "status": self.status.value,
            "filled_quantity": str(self.filled_quantity),
            "average_price": str(self.average_price) if self.average_price else None,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
            "account": self.account,
            "broker": self.broker,
            "metadata": self.metadata,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Order":
        """Create order from dictionary."""
        return cls(
            id=data.get("id", str(uuid.uuid4())),
            client_order_id=data.get("client_order_id"),
            instrument_id=data["instrument_id"],
            side=OrderSide(data["side"]),
            quantity=Decimal(data["quantity"]),
            order_type=OrderType(data.get("order_type", "limit")),
            price=Decimal(data["price"]) if data.get("price") else None,
            stop_price=Decimal(data["stop_price"]) if data.get("stop_price") else None,
            time_in_force=TimeInForce(data.get("time_in_force", "day")),
            status=OrderStatus(data.get("status", "pending")),
            filled_quantity=Decimal(data.get("filled_quantity", "0")),
            average_price=Decimal(data["average_price"])
            if data.get("average_price")
            else None,
            created_at=datetime.fromisoformat(data["created_at"])
            if "created_at" in data
            else datetime.utcnow(),
            updated_at=datetime.fromisoformat(data["updated_at"])
            if "updated_at" in data
            else datetime.utcnow(),
            account=data.get("account"),
            broker=data.get("broker"),
            metadata=data.get("metadata", {}),
        )


@dataclass
class ExecutionReport:
    """Represents an execution report/fill."""

    order_id: str
    execution_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    status: OrderStatus = OrderStatus.NEW
    filled_quantity: Decimal = Decimal("0")
    fill_price: Decimal | None = None
    cumulative_quantity: Decimal = Decimal("0")
    leaves_quantity: Decimal = Decimal("0")  # Remaining quantity
    average_price: Decimal | None = None
    timestamp: datetime = field(default_factory=datetime.utcnow)
    text: str | None = None  # Reason for rejection, etc.
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        """Convert execution report to dictionary."""
        return {
            "order_id": self.order_id,
            "execution_id": self.execution_id,
            "status": self.status.value,
            "filled_quantity": str(self.filled_quantity),
            "fill_price": str(self.fill_price) if self.fill_price else None,
            "cumulative_quantity": str(self.cumulative_quantity),
            "leaves_quantity": str(self.leaves_quantity),
            "average_price": str(self.average_price) if self.average_price else None,
            "timestamp": self.timestamp.isoformat(),
            "text": self.text,
            "metadata": self.metadata,
        }


# Type alias for execution report handlers
ExecutionHandler = Callable[[ExecutionReport], Any]


class OrderAdapter(ABC):
    """Abstract base class for OMS/EMS adapters.

    Provides a unified interface for different OMS/EMS systems.
    """

    def __init__(self, **kwargs: Any) -> None:
        """Initialize the adapter.

        Args:
            **kwargs: Adapter-specific configuration
        """
        self.config = kwargs
        self._connected = False
        self._execution_handlers: list[ExecutionHandler] = []
        self._orders: dict[str, Order] = {}

    @property
    def is_connected(self) -> bool:
        """Check if adapter is connected."""
        return self._connected

    def register_execution_handler(self, handler: ExecutionHandler) -> None:
        """Register a handler for execution reports.

        Args:
            handler: Function to call when execution reports are received
        """
        self._execution_handlers.append(handler)

    async def _notify_execution(self, report: ExecutionReport) -> None:
        """Notify all handlers of an execution report.

        Args:
            report: Execution report to send
        """
        for handler in self._execution_handlers:
            try:
                result = handler(report)
                if hasattr(result, "__await__"):
                    await result
            except Exception:
                pass  # Log but don't propagate handler errors

    @abstractmethod
    async def connect(self) -> None:
        """Establish connection to OMS/EMS."""
        pass

    @abstractmethod
    async def disconnect(self) -> None:
        """Close connection to OMS/EMS."""
        pass

    @abstractmethod
    async def submit_order(self, order: Order) -> str:
        """Submit a new order.

        Args:
            order: Order to submit

        Returns:
            Order ID assigned by OMS
        """
        pass

    @abstractmethod
    async def cancel_order(self, order_id: str) -> bool:
        """Cancel an existing order.

        Args:
            order_id: ID of order to cancel

        Returns:
            True if cancel request accepted
        """
        pass

    @abstractmethod
    async def modify_order(
        self,
        order_id: str,
        quantity: Decimal | None = None,
        price: Decimal | None = None,
    ) -> bool:
        """Modify an existing order.

        Args:
            order_id: ID of order to modify
            quantity: New quantity (optional)
            price: New price (optional)

        Returns:
            True if modify request accepted
        """
        pass

    @abstractmethod
    async def get_order(self, order_id: str) -> Order | None:
        """Get order by ID.

        Args:
            order_id: Order ID

        Returns:
            Order if found, None otherwise
        """
        pass

    @abstractmethod
    async def get_orders(
        self,
        instrument_id: str | None = None,
        status: OrderStatus | None = None,
    ) -> list[Order]:
        """Get orders matching criteria.

        Args:
            instrument_id: Filter by instrument (optional)
            status: Filter by status (optional)

        Returns:
            List of matching orders
        """
        pass

    @abstractmethod
    async def get_positions(self) -> dict[str, Decimal]:
        """Get current positions.

        Returns:
            Dictionary mapping instrument_id to quantity
        """
        pass

    async def health_check(self) -> bool:
        """Check adapter health.

        Returns:
            True if adapter is healthy
        """
        return self._connected
