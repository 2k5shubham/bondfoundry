"""Unit tests for OMS (Order Management System) integration module."""

import asyncio
from decimal import Decimal
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from bondfoundry.integrations.oms.base import (
    Order,
    OrderSide,
    OrderStatus,
    OrderType,
    TimeInForce,
    ExecutionReport,
    OrderAdapter,
)
from bondfoundry.integrations.oms.factory import AdapterType, get_adapter
from bondfoundry.integrations.oms.simulator import SimulatorOrderAdapter


class TestOrderDataclass:
    """Test Order dataclass."""

    def test_order_creation_with_defaults(self):
        """Test creating an order with default values."""
        order = Order(
            instrument_id="US912828XG55",
            side=OrderSide.BUY,
            quantity=Decimal("1000"),
            order_type=OrderType.MARKET,
        )

        assert order.instrument_id == "US912828XG55"
        assert order.side == OrderSide.BUY
        assert order.quantity == Decimal("1000")
        assert order.order_type == OrderType.MARKET
        assert order.status == OrderStatus.PENDING  # Default is PENDING, not NEW
        assert order.time_in_force == TimeInForce.DAY
        assert order.filled_quantity == Decimal("0")
        assert order.id is not None  # UUID generated

    def test_order_with_limit_price(self):
        """Test creating a limit order."""
        order = Order(
            instrument_id="US912828XG55",
            side=OrderSide.BUY,
            quantity=Decimal("1000"),
            order_type=OrderType.LIMIT,
            price=Decimal("99.50"),
        )

        assert order.order_type == OrderType.LIMIT
        assert order.price == Decimal("99.50")

    def test_order_remaining_quantity(self):
        """Test remaining_quantity property."""
        order = Order(
            instrument_id="US912828XG55",
            side=OrderSide.BUY,
            quantity=Decimal("1000"),
            order_type=OrderType.MARKET,
        )
        order.filled_quantity = Decimal("300")

        assert order.remaining_quantity == Decimal("700")

    def test_order_is_active(self):
        """Test is_active property for different statuses."""
        order = Order(
            instrument_id="US912828XG55",
            side=OrderSide.BUY,
            quantity=Decimal("1000"),
            order_type=OrderType.MARKET,
        )

        # NEW is active
        order.status = OrderStatus.NEW
        assert order.is_active is True

        # PARTIALLY_FILLED is active
        order.status = OrderStatus.PARTIALLY_FILLED
        assert order.is_active is True

        # FILLED is not active
        order.status = OrderStatus.FILLED
        assert order.is_active is False

        # CANCELLED is not active
        order.status = OrderStatus.CANCELLED
        assert order.is_active is False

    def test_order_signed_quantity(self):
        """Test signed_quantity for buy and sell orders."""
        buy_order = Order(
            instrument_id="US912828XG55",
            side=OrderSide.BUY,
            quantity=Decimal("1000"),
            order_type=OrderType.MARKET,
        )
        assert buy_order.signed_quantity == Decimal("1000")

        sell_order = Order(
            instrument_id="US912828XG55",
            side=OrderSide.SELL,
            quantity=Decimal("1000"),
            order_type=OrderType.MARKET,
        )
        assert sell_order.signed_quantity == Decimal("-1000")


class TestOrderEnums:
    """Test order-related enums."""

    def test_order_side_values(self):
        """Test OrderSide enum values."""
        assert OrderSide.BUY.value == "buy"
        assert OrderSide.SELL.value == "sell"

    def test_order_type_values(self):
        """Test OrderType enum values."""
        assert OrderType.MARKET.value == "market"
        assert OrderType.LIMIT.value == "limit"
        assert OrderType.STOP.value == "stop"
        assert OrderType.STOP_LIMIT.value == "stop_limit"

    def test_order_status_values(self):
        """Test OrderStatus enum values."""
        assert OrderStatus.NEW.value == "new"
        assert OrderStatus.PARTIALLY_FILLED.value == "partially_filled"
        assert OrderStatus.FILLED.value == "filled"
        assert OrderStatus.CANCELLED.value == "cancelled"
        assert OrderStatus.REJECTED.value == "rejected"

    def test_time_in_force_values(self):
        """Test TimeInForce enum values."""
        assert TimeInForce.DAY.value == "day"
        assert TimeInForce.GTC.value == "gtc"
        assert TimeInForce.IOC.value == "ioc"
        assert TimeInForce.FOK.value == "fok"


class TestExecutionReport:
    """Test ExecutionReport dataclass."""

    def test_execution_report_creation(self):
        """Test creating an execution report."""
        report = ExecutionReport(
            order_id="order-123",
            status=OrderStatus.FILLED,
            filled_quantity=Decimal("1000"),
            fill_price=Decimal("99.50"),
        )

        assert report.order_id == "order-123"
        assert report.status == OrderStatus.FILLED
        assert report.filled_quantity == Decimal("1000")
        assert report.fill_price == Decimal("99.50")
        assert report.execution_id is not None

    def test_execution_report_with_text(self):
        """Test execution report with rejection text."""
        report = ExecutionReport(
            order_id="order-123",
            status=OrderStatus.REJECTED,
            text="Insufficient funds",
        )

        assert report.status == OrderStatus.REJECTED
        assert report.text == "Insufficient funds"


class TestAdapterFactory:
    """Test OMS adapter factory."""

    def test_get_simulator_adapter(self):
        """Test creating simulator adapter."""
        adapter = get_adapter(AdapterType.SIMULATOR)

        assert adapter is not None
        assert isinstance(adapter, SimulatorOrderAdapter)

    def test_get_adapter_with_string_type(self):
        """Test creating adapter with string type."""
        adapter = get_adapter("simulator")

        assert adapter is not None
        assert isinstance(adapter, SimulatorOrderAdapter)

    def test_get_rest_adapter_requires_base_url(self):
        """Test REST adapter requires base_url parameter."""
        with pytest.raises(ValueError, match="base_url"):
            get_adapter(AdapterType.REST)

    def test_get_rest_adapter_with_url(self):
        """Test creating REST adapter with URL."""
        adapter = get_adapter(AdapterType.REST, base_url="https://api.broker.com")

        assert adapter is not None
        assert adapter.base_url == "https://api.broker.com"

    def test_invalid_adapter_type_raises_error(self):
        """Test invalid adapter type raises ValueError."""
        with pytest.raises(ValueError, match="Unknown adapter type"):
            get_adapter("invalid_type")


class TestSimulatorOrderAdapter:
    """Test SimulatorOrderAdapter."""

    @pytest.fixture
    def simulator(self):
        """Create a simulator adapter."""
        return SimulatorOrderAdapter(
            fill_probability=1.0,  # Always fill for predictable tests
            fill_latency_ms=10,
            reject_probability=0.0,
        )

    @pytest.fixture
    def sample_order(self):
        """Create a sample order."""
        return Order(
            instrument_id="US912828XG55",
            side=OrderSide.BUY,
            quantity=Decimal("1000"),
            order_type=OrderType.MARKET,
        )

    async def test_connect_sets_connected(self, simulator):
        """Test connect sets connected flag."""
        assert not simulator.is_connected

        await simulator.connect()

        assert simulator.is_connected

        await simulator.disconnect()

    async def test_disconnect_clears_connected(self, simulator):
        """Test disconnect clears connected flag."""
        await simulator.connect()
        await simulator.disconnect()

        assert not simulator.is_connected

    async def test_submit_order_returns_order_id(self, simulator, sample_order):
        """Test submit_order returns order ID."""
        await simulator.connect()

        order_id = await simulator.submit_order(sample_order)

        assert order_id == sample_order.id
        assert sample_order.status == OrderStatus.NEW

        await simulator.disconnect()

    async def test_get_order_returns_submitted_order(self, simulator, sample_order):
        """Test get_order returns previously submitted order."""
        await simulator.connect()
        await simulator.submit_order(sample_order)

        result = await simulator.get_order(sample_order.id)

        assert result is not None
        assert result.id == sample_order.id

        await simulator.disconnect()

    async def test_get_order_returns_none_for_unknown(self, simulator):
        """Test get_order returns None for unknown order."""
        await simulator.connect()

        result = await simulator.get_order("unknown-order-id")

        assert result is None

        await simulator.disconnect()

    async def test_cancel_order_cancels_active_order(self, simulator, sample_order):
        """Test cancel_order cancels an active order."""
        await simulator.connect()
        await simulator.submit_order(sample_order)

        result = await simulator.cancel_order(sample_order.id)

        assert result is True
        assert sample_order.status == OrderStatus.CANCELLED

        await simulator.disconnect()

    async def test_cancel_order_returns_false_for_unknown(self, simulator):
        """Test cancel_order returns False for unknown order."""
        await simulator.connect()

        result = await simulator.cancel_order("unknown-order-id")

        assert result is False

        await simulator.disconnect()

    async def test_modify_order_updates_quantity(self, simulator, sample_order):
        """Test modify_order updates order quantity."""
        await simulator.connect()
        await simulator.submit_order(sample_order)

        result = await simulator.modify_order(
            sample_order.id,
            quantity=Decimal("500")
        )

        assert result is True
        assert sample_order.quantity == Decimal("500")

        await simulator.disconnect()

    async def test_modify_order_updates_price(self, simulator):
        """Test modify_order updates order price."""
        limit_order = Order(
            instrument_id="US912828XG55",
            side=OrderSide.BUY,
            quantity=Decimal("1000"),
            order_type=OrderType.LIMIT,
            price=Decimal("99.00"),
        )

        await simulator.connect()
        await simulator.submit_order(limit_order)

        result = await simulator.modify_order(
            limit_order.id,
            price=Decimal("99.50")
        )

        assert result is True
        assert limit_order.price == Decimal("99.50")

        await simulator.disconnect()

    async def test_get_orders_filters_by_instrument(self, simulator):
        """Test get_orders filters by instrument."""
        order1 = Order(
            instrument_id="US912828XG55",
            side=OrderSide.BUY,
            quantity=Decimal("1000"),
            order_type=OrderType.MARKET,
        )
        order2 = Order(
            instrument_id="DE0001135176",
            side=OrderSide.BUY,
            quantity=Decimal("500"),
            order_type=OrderType.MARKET,
        )

        await simulator.connect()
        await simulator.submit_order(order1)
        await simulator.submit_order(order2)

        result = await simulator.get_orders(instrument_id="US912828XG55")

        assert len(result) == 1
        assert result[0].instrument_id == "US912828XG55"

        await simulator.disconnect()

    async def test_get_orders_filters_by_status(self, simulator, sample_order):
        """Test get_orders filters by status."""
        await simulator.connect()
        await simulator.submit_order(sample_order)

        # Get only NEW orders
        result = await simulator.get_orders(status=OrderStatus.NEW)

        assert len(result) >= 1
        assert all(o.status == OrderStatus.NEW for o in result)

        await simulator.disconnect()

    async def test_get_positions_returns_filled_positions(self, simulator):
        """Test get_positions returns positions from filled orders."""
        await simulator.connect()

        # Set a position directly for testing
        simulator.set_position("US912828XG55", Decimal("1000"))

        positions = await simulator.get_positions()

        assert "US912828XG55" in positions
        assert positions["US912828XG55"] == Decimal("1000")

        await simulator.disconnect()

    async def test_clear_orders_removes_all_orders(self, simulator, sample_order):
        """Test clear_orders removes all orders."""
        await simulator.connect()
        await simulator.submit_order(sample_order)

        simulator.clear_orders()

        result = await simulator.get_order(sample_order.id)
        assert result is None

        await simulator.disconnect()

    async def test_clear_positions_removes_all_positions(self, simulator):
        """Test clear_positions removes all positions."""
        await simulator.connect()
        simulator.set_position("US912828XG55", Decimal("1000"))

        simulator.clear_positions()

        positions = await simulator.get_positions()
        assert len(positions) == 0

        await simulator.disconnect()


class TestOrderAdapterProtocol:
    """Test that adapters implement the OrderAdapter protocol."""

    def test_simulator_is_order_adapter(self):
        """Test SimulatorOrderAdapter is an OrderAdapter."""
        adapter = SimulatorOrderAdapter()
        assert isinstance(adapter, OrderAdapter)

    def test_adapter_has_required_methods(self):
        """Test adapter has all required methods."""
        adapter = SimulatorOrderAdapter()

        # Check all required methods exist
        assert hasattr(adapter, 'connect')
        assert hasattr(adapter, 'disconnect')
        assert hasattr(adapter, 'submit_order')
        assert hasattr(adapter, 'cancel_order')
        assert hasattr(adapter, 'modify_order')
        assert hasattr(adapter, 'get_order')
        assert hasattr(adapter, 'get_orders')
        assert hasattr(adapter, 'get_positions')
        assert hasattr(adapter, 'is_connected')
