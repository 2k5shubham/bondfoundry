"""OMS Simulator for testing and development."""

import asyncio
import logging
import random
from datetime import datetime
from decimal import Decimal
from typing import Any

from .base import (
    ExecutionReport,
    Order,
    OrderAdapter,
    OrderStatus,
    OrderType,
)

logger = logging.getLogger(__name__)


class SimulatorOrderAdapter(OrderAdapter):
    """Simulated OMS adapter for testing.

    Provides a fully functional OMS simulation including:
    - Order lifecycle management
    - Simulated fills with configurable latency
    - Position tracking
    - Market impact simulation
    """

    def __init__(
        self,
        fill_probability: float = 0.8,
        fill_latency_ms: int = 100,
        partial_fill_probability: float = 0.3,
        reject_probability: float = 0.05,
        **kwargs: Any,
    ) -> None:
        """Initialize simulator.

        Args:
            fill_probability: Probability of fill per simulation tick (0-1)
            fill_latency_ms: Simulated latency in milliseconds
            partial_fill_probability: Probability of partial fill vs full fill
            reject_probability: Probability of order rejection
            **kwargs: Additional configuration
        """
        super().__init__(**kwargs)
        self.fill_probability = fill_probability
        self.fill_latency_ms = fill_latency_ms
        self.partial_fill_probability = partial_fill_probability
        self.reject_probability = reject_probability
        self._positions: dict[str, Decimal] = {}
        self._running = False
        self._simulation_task: asyncio.Task[None] | None = None

    async def connect(self) -> None:
        """Start the simulator."""
        if self._connected:
            return

        self._connected = True
        self._running = True
        self._simulation_task = asyncio.create_task(self._simulation_loop())
        logger.info("OMS Simulator connected")

    async def disconnect(self) -> None:
        """Stop the simulator."""
        self._running = False

        if self._simulation_task:
            self._simulation_task.cancel()
            try:
                await self._simulation_task
            except asyncio.CancelledError:
                pass
            self._simulation_task = None

        self._connected = False
        logger.info("OMS Simulator disconnected")

    async def _simulation_loop(self) -> None:
        """Main simulation loop for processing orders."""
        while self._running:
            try:
                await asyncio.sleep(self.fill_latency_ms / 1000.0)

                # Process active orders
                for _order_id, order in list(self._orders.items()):
                    if order.is_active and order.status == OrderStatus.NEW:
                        await self._simulate_order(order)

            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Simulation error: {e}")

    async def _simulate_order(self, order: Order) -> None:
        """Simulate order execution.

        Args:
            order: Order to simulate
        """
        # Random rejection
        if random.random() < self.reject_probability:
            await self._reject_order(order, "Simulated rejection")
            return

        # Simulate fill
        if random.random() < self.fill_probability:
            if random.random() < self.partial_fill_probability:
                await self._partial_fill(order)
            else:
                await self._fill_order(order)

    async def _fill_order(self, order: Order) -> None:
        """Fully fill an order.

        Args:
            order: Order to fill
        """
        fill_price = self._get_fill_price(order)
        fill_quantity = order.remaining_quantity

        order.filled_quantity = order.quantity
        order.average_price = fill_price
        order.status = OrderStatus.FILLED
        order.updated_at = datetime.utcnow()

        # Update position
        self._update_position(order, fill_quantity)

        # Create execution report
        report = ExecutionReport(
            order_id=order.id,
            status=OrderStatus.FILLED,
            filled_quantity=fill_quantity,
            fill_price=fill_price,
            cumulative_quantity=order.filled_quantity,
            leaves_quantity=Decimal("0"),
            average_price=order.average_price,
        )

        await self._notify_execution(report)
        logger.debug(f"Order {order.id} filled at {fill_price}")

    async def _partial_fill(self, order: Order) -> None:
        """Partially fill an order.

        Args:
            order: Order to partially fill
        """
        remaining = order.remaining_quantity
        fill_quantity = remaining * Decimal(str(random.uniform(0.1, 0.5)))
        fill_quantity = fill_quantity.quantize(Decimal("0.01"))

        if fill_quantity <= 0:
            return

        fill_price = self._get_fill_price(order)

        # Update average price
        prev_value = order.filled_quantity * (order.average_price or Decimal("0"))
        new_value = fill_quantity * fill_price
        total_qty = order.filled_quantity + fill_quantity
        order.average_price = (prev_value + new_value) / total_qty

        order.filled_quantity += fill_quantity
        order.status = OrderStatus.PARTIALLY_FILLED
        order.updated_at = datetime.utcnow()

        # Update position
        self._update_position(order, fill_quantity)

        # Create execution report
        report = ExecutionReport(
            order_id=order.id,
            status=OrderStatus.PARTIALLY_FILLED,
            filled_quantity=fill_quantity,
            fill_price=fill_price,
            cumulative_quantity=order.filled_quantity,
            leaves_quantity=order.remaining_quantity,
            average_price=order.average_price,
        )

        await self._notify_execution(report)
        logger.debug(f"Order {order.id} partially filled: {fill_quantity} at {fill_price}")

    async def _reject_order(self, order: Order, reason: str) -> None:
        """Reject an order.

        Args:
            order: Order to reject
            reason: Rejection reason
        """
        order.status = OrderStatus.REJECTED
        order.updated_at = datetime.utcnow()

        report = ExecutionReport(
            order_id=order.id,
            status=OrderStatus.REJECTED,
            text=reason,
        )

        await self._notify_execution(report)
        logger.debug(f"Order {order.id} rejected: {reason}")

    def _get_fill_price(self, order: Order) -> Decimal:
        """Get simulated fill price.

        Args:
            order: Order to get fill price for

        Returns:
            Simulated fill price
        """
        if order.order_type == OrderType.MARKET:
            # Simulate market impact
            base_price = Decimal("100")  # Default reference
            slippage = Decimal(str(random.uniform(-0.001, 0.001)))
            return base_price * (1 + slippage)
        elif order.price is not None:
            # Fill at limit price with small improvement chance
            improvement = Decimal(str(random.uniform(0, 0.0005)))
            from .base import OrderSide

            if order.side == OrderSide.BUY:
                return order.price * (1 - improvement)
            else:
                return order.price * (1 + improvement)
        return Decimal("100")

    def _update_position(self, order: Order, fill_quantity: Decimal) -> None:
        """Update position based on fill.

        Args:
            order: Order that was filled
            fill_quantity: Quantity filled
        """
        from .base import OrderSide

        current = self._positions.get(order.instrument_id, Decimal("0"))
        if order.side == OrderSide.BUY:
            self._positions[order.instrument_id] = current + fill_quantity
        else:
            self._positions[order.instrument_id] = current - fill_quantity

    async def submit_order(self, order: Order) -> str:
        """Submit a new order.

        Args:
            order: Order to submit

        Returns:
            Order ID
        """
        order.status = OrderStatus.NEW
        order.updated_at = datetime.utcnow()
        self._orders[order.id] = order

        # Send new order acknowledgment
        report = ExecutionReport(
            order_id=order.id,
            status=OrderStatus.NEW,
            leaves_quantity=order.quantity,
        )
        await self._notify_execution(report)

        logger.info(f"Simulated order submitted: {order.id}")
        return order.id

    async def cancel_order(self, order_id: str) -> bool:
        """Cancel an existing order.

        Args:
            order_id: ID of order to cancel

        Returns:
            True if cancel successful
        """
        order = self._orders.get(order_id)
        if not order:
            return False

        if not order.is_active:
            return False

        order.status = OrderStatus.CANCELLED
        order.updated_at = datetime.utcnow()

        report = ExecutionReport(
            order_id=order.id,
            status=OrderStatus.CANCELLED,
            cumulative_quantity=order.filled_quantity,
            leaves_quantity=Decimal("0"),
        )
        await self._notify_execution(report)

        logger.info(f"Simulated order cancelled: {order_id}")
        return True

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
            True if modify successful
        """
        order = self._orders.get(order_id)
        if not order:
            return False

        if not order.is_active:
            return False

        if quantity is not None:
            order.quantity = quantity
        if price is not None:
            order.price = price

        order.updated_at = datetime.utcnow()
        logger.info(f"Simulated order modified: {order_id}")
        return True

    async def get_order(self, order_id: str) -> Order | None:
        """Get order by ID.

        Args:
            order_id: Order ID

        Returns:
            Order if found, None otherwise
        """
        return self._orders.get(order_id)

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
        orders = list(self._orders.values())

        if instrument_id:
            orders = [o for o in orders if o.instrument_id == instrument_id]
        if status:
            orders = [o for o in orders if o.status == status]

        return orders

    async def get_positions(self) -> dict[str, Decimal]:
        """Get current positions.

        Returns:
            Dictionary mapping instrument_id to quantity
        """
        return dict(self._positions)

    def set_position(self, instrument_id: str, quantity: Decimal) -> None:
        """Set position for testing.

        Args:
            instrument_id: Instrument ID
            quantity: Position quantity
        """
        self._positions[instrument_id] = quantity

    def clear_orders(self) -> None:
        """Clear all orders for testing."""
        self._orders.clear()

    def clear_positions(self) -> None:
        """Clear all positions for testing."""
        self._positions.clear()
