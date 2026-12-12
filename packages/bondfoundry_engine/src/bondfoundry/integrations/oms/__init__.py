"""OMS/EMS integration framework for BondFoundry.

This module provides a pluggable framework for integrating with
Order Management Systems (OMS) and Execution Management Systems (EMS).

Supported protocols:
- FIX 4.2/4.4
- REST API adapters
- Proprietary adapters

Example:
    from bondfoundry.integrations.oms import get_adapter, Order, OrderSide

    adapter = get_adapter("fix", host="localhost", port=9876)
    await adapter.connect()

    order = Order(
        instrument_id="UST-10Y",
        side=OrderSide.BUY,
        quantity=Decimal("1000000"),
        price=Decimal("99.50"),
    )
    order_id = await adapter.submit_order(order)
"""

from .base import (
    ExecutionReport,
    Order,
    OrderAdapter,
    OrderSide,
    OrderStatus,
    OrderType,
    TimeInForce,
)
from .factory import AdapterType, get_adapter

__all__ = [
    "AdapterType",
    "ExecutionReport",
    "Order",
    "OrderAdapter",
    "OrderSide",
    "OrderStatus",
    "OrderType",
    "TimeInForce",
    "get_adapter",
]
