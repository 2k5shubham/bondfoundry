"""REST API adapter for OMS/EMS integration."""

import logging
from decimal import Decimal
from typing import Any

import httpx

from .base import (
    ExecutionReport,
    Order,
    OrderAdapter,
    OrderStatus,
)

logger = logging.getLogger(__name__)


class RESTOrderAdapter(OrderAdapter):
    """REST API-based OMS adapter.

    Generic adapter for OMS/EMS systems with REST APIs.
    Can be subclassed for specific broker implementations.
    """

    def __init__(
        self,
        base_url: str,
        api_key: str | None = None,
        api_secret: str | None = None,
        timeout: float = 30.0,
        **kwargs: Any,
    ) -> None:
        """Initialize REST adapter.

        Args:
            base_url: Base URL for the OMS API
            api_key: API key for authentication
            api_secret: API secret for authentication
            timeout: Request timeout in seconds
            **kwargs: Additional configuration
        """
        super().__init__(**kwargs)
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.api_secret = api_secret
        self.timeout = timeout
        self._client: httpx.AsyncClient | None = None

    def _get_headers(self) -> dict[str, str]:
        """Get authentication headers.

        Returns:
            Dictionary of headers
        """
        headers: dict[str, str] = {"Content-Type": "application/json"}
        if self.api_key:
            headers["X-API-Key"] = self.api_key
        return headers

    async def connect(self) -> None:
        """Establish connection to OMS."""
        if self._connected:
            return

        self._client = httpx.AsyncClient(
            base_url=self.base_url,
            headers=self._get_headers(),
            timeout=self.timeout,
        )

        # Verify connection with health check
        try:
            response = await self._client.get("/health")
            response.raise_for_status()
            self._connected = True
            logger.info(f"Connected to OMS at {self.base_url}")
        except httpx.HTTPError as e:
            await self._client.aclose()
            self._client = None
            raise ConnectionError(f"Failed to connect to OMS: {e}") from e

    async def disconnect(self) -> None:
        """Close connection to OMS."""
        if self._client:
            await self._client.aclose()
            self._client = None
        self._connected = False
        logger.info("Disconnected from OMS")

    async def submit_order(self, order: Order) -> str:
        """Submit a new order.

        Args:
            order: Order to submit

        Returns:
            Order ID assigned by OMS
        """
        if not self._client:
            raise RuntimeError("Not connected to OMS")

        response = await self._client.post("/orders", json=order.to_dict())
        response.raise_for_status()

        data = response.json()
        order_id: str = data.get("order_id", order.id)

        # Update local order tracking
        order.status = OrderStatus.NEW
        self._orders[order_id] = order

        logger.info(f"Submitted order {order_id}: {order.side.value} {order.quantity}")
        return order_id

    async def cancel_order(self, order_id: str) -> bool:
        """Cancel an existing order.

        Args:
            order_id: ID of order to cancel

        Returns:
            True if cancel request accepted
        """
        if not self._client:
            raise RuntimeError("Not connected to OMS")

        try:
            response = await self._client.delete(f"/orders/{order_id}")
            response.raise_for_status()

            if order_id in self._orders:
                self._orders[order_id].status = OrderStatus.PENDING_CANCEL

            logger.info(f"Cancel request sent for order {order_id}")
            return True
        except httpx.HTTPError as e:
            logger.error(f"Failed to cancel order {order_id}: {e}")
            return False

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
        if not self._client:
            raise RuntimeError("Not connected to OMS")

        updates: dict[str, str] = {}
        if quantity is not None:
            updates["quantity"] = str(quantity)
        if price is not None:
            updates["price"] = str(price)

        if not updates:
            return True  # Nothing to update

        try:
            response = await self._client.patch(f"/orders/{order_id}", json=updates)
            response.raise_for_status()

            if order_id in self._orders:
                order = self._orders[order_id]
                order.status = OrderStatus.PENDING_REPLACE
                if quantity is not None:
                    order.quantity = quantity
                if price is not None:
                    order.price = price

            logger.info(f"Modify request sent for order {order_id}")
            return True
        except httpx.HTTPError as e:
            logger.error(f"Failed to modify order {order_id}: {e}")
            return False

    async def get_order(self, order_id: str) -> Order | None:
        """Get order by ID.

        Args:
            order_id: Order ID

        Returns:
            Order if found, None otherwise
        """
        if not self._client:
            raise RuntimeError("Not connected to OMS")

        try:
            response = await self._client.get(f"/orders/{order_id}")
            response.raise_for_status()
            data = response.json()
            return Order.from_dict(data)
        except httpx.HTTPStatusError as e:
            if e.response.status_code == 404:
                return None
            raise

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
        if not self._client:
            raise RuntimeError("Not connected to OMS")

        params: dict[str, str] = {}
        if instrument_id:
            params["instrument_id"] = instrument_id
        if status:
            params["status"] = status.value

        response = await self._client.get("/orders", params=params)
        response.raise_for_status()

        data = response.json()
        return [Order.from_dict(item) for item in data.get("orders", [])]

    async def get_positions(self) -> dict[str, Decimal]:
        """Get current positions.

        Returns:
            Dictionary mapping instrument_id to quantity
        """
        if not self._client:
            raise RuntimeError("Not connected to OMS")

        response = await self._client.get("/positions")
        response.raise_for_status()

        data = response.json()
        return {
            pos["instrument_id"]: Decimal(pos["quantity"])
            for pos in data.get("positions", [])
        }

    async def subscribe_executions(self) -> None:
        """Subscribe to execution reports via SSE or WebSocket.

        This is a placeholder - actual implementation would depend on
        the specific OMS API capabilities.
        """
        logger.warning("Execution subscription not implemented for REST adapter")

    async def _process_execution(self, data: dict[str, Any]) -> None:
        """Process an execution report from the OMS.

        Args:
            data: Raw execution data from OMS
        """
        report = ExecutionReport(
            order_id=data["order_id"],
            execution_id=data.get("execution_id", ""),
            status=OrderStatus(data["status"]),
            filled_quantity=Decimal(data.get("filled_quantity", "0")),
            fill_price=Decimal(data["fill_price"]) if data.get("fill_price") else None,
            cumulative_quantity=Decimal(data.get("cumulative_quantity", "0")),
            leaves_quantity=Decimal(data.get("leaves_quantity", "0")),
            average_price=Decimal(data["average_price"])
            if data.get("average_price")
            else None,
            text=data.get("text"),
        )

        # Update local order state
        if report.order_id in self._orders:
            order = self._orders[report.order_id]
            order.status = report.status
            order.filled_quantity = report.cumulative_quantity
            order.average_price = report.average_price

        # Notify handlers
        await self._notify_execution(report)

    async def health_check(self) -> bool:
        """Check OMS connection health."""
        if not self._client:
            return False
        try:
            response = await self._client.get("/health")
            return response.status_code == 200
        except Exception:
            return False
