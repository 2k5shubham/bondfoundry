"""FIX protocol adapter for OMS/EMS integration.

Requires: pip install quickfix

The FIX (Financial Information eXchange) protocol is the industry standard
for real-time electronic trading of securities. This adapter supports:
- FIX 4.2 and 4.4 protocols
- New Order Single (35=D)
- Order Cancel Request (35=F)
- Order Cancel/Replace Request (35=G)
- Execution Reports (35=8)
"""

import asyncio
import logging
from decimal import Decimal
from typing import Any

from .base import (
    ExecutionReport,
    Order,
    OrderAdapter,
    OrderSide,
    OrderStatus,
    OrderType,
    TimeInForce,
)

logger = logging.getLogger(__name__)

# Strong references to fire-and-forget handler tasks (asyncio keeps only weak refs).
_BACKGROUND_TASKS: set[asyncio.Future[object]] = set()

# FIX library is optional
try:
    import quickfix as fix

    FIX_AVAILABLE = True
except ImportError:
    FIX_AVAILABLE = False
    fix = None


# FIX tag mappings
class FIXTags:
    """Common FIX message tags."""

    ClOrdID = 11
    OrderID = 37
    ExecID = 17
    OrdStatus = 39
    Side = 54
    OrderQty = 38
    OrdType = 40
    Price = 44
    StopPx = 99
    TimeInForce = 59
    Symbol = 55
    ExecType = 150
    LeavesQty = 151
    CumQty = 14
    AvgPx = 6
    LastQty = 32
    LastPx = 31
    Text = 58


# FIX value mappings
SIDE_TO_FIX = {
    OrderSide.BUY: "1",
    OrderSide.SELL: "2",
}
FIX_TO_SIDE = {v: k for k, v in SIDE_TO_FIX.items()}

ORDER_TYPE_TO_FIX = {
    OrderType.MARKET: "1",
    OrderType.LIMIT: "2",
    OrderType.STOP: "3",
    OrderType.STOP_LIMIT: "4",
}
FIX_TO_ORDER_TYPE = {v: k for k, v in ORDER_TYPE_TO_FIX.items()}

TIF_TO_FIX = {
    TimeInForce.DAY: "0",
    TimeInForce.GTC: "1",
    TimeInForce.IOC: "3",
    TimeInForce.FOK: "4",
    TimeInForce.GTD: "6",
}
FIX_TO_TIF = {v: k for k, v in TIF_TO_FIX.items()}

STATUS_MAP = {
    "0": OrderStatus.NEW,
    "1": OrderStatus.PARTIALLY_FILLED,
    "2": OrderStatus.FILLED,
    "4": OrderStatus.CANCELLED,
    "8": OrderStatus.REJECTED,
    "C": OrderStatus.EXPIRED,
    "6": OrderStatus.PENDING_CANCEL,
    "E": OrderStatus.PENDING_REPLACE,
}


class FIXOrderAdapter(OrderAdapter):
    """FIX protocol OMS adapter.

    Implements FIX 4.2/4.4 protocol for order management.
    """

    def __init__(
        self,
        config_file: str | None = None,
        sender_comp_id: str = "CLIENT",
        target_comp_id: str = "BROKER",
        host: str = "localhost",
        port: int = 9876,
        fix_version: str = "FIX.4.4",
        **kwargs: Any,
    ) -> None:
        """Initialize FIX adapter.

        Args:
            config_file: Path to FIX session config file
            sender_comp_id: Sender CompID for FIX session
            target_comp_id: Target CompID for FIX session
            host: FIX server host
            port: FIX server port
            fix_version: FIX protocol version
            **kwargs: Additional configuration
        """
        if not FIX_AVAILABLE:
            raise ImportError("FIX support requires quickfix. Install with: pip install quickfix")

        super().__init__(**kwargs)
        self.config_file = config_file
        self.sender_comp_id = sender_comp_id
        self.target_comp_id = target_comp_id
        self.host = host
        self.port = port
        self.fix_version = fix_version

        self._initiator: Any = None
        self._session_id: Any = None
        self._pending_orders: dict[str, Order] = {}

    async def connect(self) -> None:
        """Establish FIX session."""
        if self._connected:
            return

        # Create FIX session configuration
        settings = self._create_settings()

        # Create application handler
        application = FIXApplication(self)

        # Create store and log factories
        store_factory = fix.FileStoreFactory(settings)
        log_factory = fix.ScreenLogFactory(settings)

        # Create initiator
        self._initiator = fix.SocketInitiator(application, store_factory, settings, log_factory)
        self._initiator.start()

        self._connected = True
        logger.info(f"FIX session started: {self.sender_comp_id} -> {self.target_comp_id}")

    def _create_settings(self) -> Any:
        """Create FIX session settings.

        Returns:
            FIX SessionSettings object
        """
        if self.config_file:
            return fix.SessionSettings(self.config_file)

        # Create settings programmatically
        settings = fix.SessionSettings()

        # Add default section
        settings.set(fix.Dictionary())

        # Add session section
        session_dict = fix.Dictionary()
        session_dict.setString("ConnectionType", "initiator")
        session_dict.setString("BeginString", self.fix_version)
        session_dict.setString("SenderCompID", self.sender_comp_id)
        session_dict.setString("TargetCompID", self.target_comp_id)
        session_dict.setString("SocketConnectHost", self.host)
        session_dict.setString("SocketConnectPort", str(self.port))
        session_dict.setString("StartTime", "00:00:00")
        session_dict.setString("EndTime", "23:59:59")
        session_dict.setString("HeartBtInt", "30")
        session_dict.setString("FileStorePath", "/tmp/fix/store")
        session_dict.setString("FileLogPath", "/tmp/fix/log")

        self._session_id = fix.SessionID(self.fix_version, self.sender_comp_id, self.target_comp_id)
        settings.set(self._session_id, session_dict)

        return settings

    async def disconnect(self) -> None:
        """Close FIX session."""
        if self._initiator:
            self._initiator.stop()
            self._initiator = None

        self._connected = False
        logger.info("FIX session stopped")

    async def submit_order(self, order: Order) -> str:
        """Submit order via FIX.

        Args:
            order: Order to submit

        Returns:
            Client order ID
        """
        if not self._connected:
            raise RuntimeError("Not connected to FIX session")

        # Create New Order Single message (35=D)
        message = fix.Message()
        header = message.getHeader()

        header.setField(fix.BeginString(self.fix_version))
        header.setField(fix.MsgType(fix.MsgType_NewOrderSingle))

        # Order details
        message.setField(fix.ClOrdID(order.client_order_id or order.id))
        message.setField(fix.Symbol(order.instrument_id))
        message.setField(fix.Side(SIDE_TO_FIX[order.side]))
        message.setField(fix.OrderQty(float(order.quantity)))
        message.setField(fix.OrdType(ORDER_TYPE_TO_FIX[order.order_type]))
        message.setField(fix.TimeInForce(TIF_TO_FIX[order.time_in_force]))

        if order.price is not None:
            message.setField(fix.Price(float(order.price)))
        if order.stop_price is not None:
            message.setField(fix.StopPx(float(order.stop_price)))

        # Send message
        fix.Session.sendToTarget(message, self._session_id)

        # Track pending order
        order.status = OrderStatus.PENDING
        self._pending_orders[order.client_order_id or order.id] = order
        self._orders[order.id] = order

        logger.info(f"FIX order submitted: {order.id}")
        return order.id

    async def cancel_order(self, order_id: str) -> bool:
        """Cancel order via FIX.

        Args:
            order_id: Order ID to cancel

        Returns:
            True if cancel request sent
        """
        if not self._connected:
            raise RuntimeError("Not connected to FIX session")

        order = self._orders.get(order_id)
        if not order:
            return False

        # Create Order Cancel Request (35=F)
        message = fix.Message()
        header = message.getHeader()

        header.setField(fix.BeginString(self.fix_version))
        header.setField(fix.MsgType(fix.MsgType_OrderCancelRequest))

        message.setField(fix.OrigClOrdID(order.client_order_id or order.id))
        message.setField(fix.ClOrdID(f"CXL-{order.id}"))
        message.setField(fix.Symbol(order.instrument_id))
        message.setField(fix.Side(SIDE_TO_FIX[order.side]))
        message.setField(fix.OrderQty(float(order.quantity)))

        fix.Session.sendToTarget(message, self._session_id)

        order.status = OrderStatus.PENDING_CANCEL
        logger.info(f"FIX cancel request sent: {order_id}")
        return True

    async def modify_order(
        self,
        order_id: str,
        quantity: Decimal | None = None,
        price: Decimal | None = None,
    ) -> bool:
        """Modify order via FIX.

        Args:
            order_id: Order ID to modify
            quantity: New quantity (optional)
            price: New price (optional)

        Returns:
            True if modify request sent
        """
        if not self._connected:
            raise RuntimeError("Not connected to FIX session")

        order = self._orders.get(order_id)
        if not order:
            return False

        # Create Order Cancel/Replace Request (35=G)
        message = fix.Message()
        header = message.getHeader()

        header.setField(fix.BeginString(self.fix_version))
        header.setField(fix.MsgType(fix.MsgType_OrderCancelReplaceRequest))

        message.setField(fix.OrigClOrdID(order.client_order_id or order.id))
        message.setField(fix.ClOrdID(f"REP-{order.id}"))
        message.setField(fix.Symbol(order.instrument_id))
        message.setField(fix.Side(SIDE_TO_FIX[order.side]))
        message.setField(fix.OrdType(ORDER_TYPE_TO_FIX[order.order_type]))

        message.setField(fix.OrderQty(float(quantity or order.quantity)))
        if price is not None:
            message.setField(fix.Price(float(price)))
        elif order.price is not None:
            message.setField(fix.Price(float(order.price)))

        fix.Session.sendToTarget(message, self._session_id)

        order.status = OrderStatus.PENDING_REPLACE
        logger.info(f"FIX modify request sent: {order_id}")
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

        Note: FIX doesn't have a standard position query.
        This returns locally tracked positions.

        Returns:
            Dictionary mapping instrument_id to quantity
        """
        positions: dict[str, Decimal] = {}

        for order in self._orders.values():
            if order.status == OrderStatus.FILLED:
                instrument = order.instrument_id
                qty = order.filled_quantity
                if order.side == OrderSide.SELL:
                    qty = -qty
                positions[instrument] = positions.get(instrument, Decimal("0")) + qty

        return positions

    def handle_execution_report(self, message: Any) -> None:
        """Process incoming execution report.

        Args:
            message: FIX execution report message
        """
        cl_ord_id = message.getField(FIXTags.ClOrdID)
        status_code = message.getField(FIXTags.OrdStatus)

        order = self._pending_orders.get(cl_ord_id) or self._orders.get(cl_ord_id)
        if not order:
            logger.warning(f"Unknown order in execution report: {cl_ord_id}")
            return

        # Parse execution report
        status = STATUS_MAP.get(status_code, OrderStatus.NEW)

        report = ExecutionReport(
            order_id=order.id,
            execution_id=message.getField(FIXTags.ExecID)
            if message.isSetField(FIXTags.ExecID)
            else "",
            status=status,
        )

        if message.isSetField(FIXTags.LastQty):
            report.filled_quantity = Decimal(str(message.getField(FIXTags.LastQty)))
        if message.isSetField(FIXTags.LastPx):
            report.fill_price = Decimal(str(message.getField(FIXTags.LastPx)))
        if message.isSetField(FIXTags.CumQty):
            report.cumulative_quantity = Decimal(str(message.getField(FIXTags.CumQty)))
        if message.isSetField(FIXTags.LeavesQty):
            report.leaves_quantity = Decimal(str(message.getField(FIXTags.LeavesQty)))
        if message.isSetField(FIXTags.AvgPx):
            report.average_price = Decimal(str(message.getField(FIXTags.AvgPx)))
        if message.isSetField(FIXTags.Text):
            report.text = message.getField(FIXTags.Text)

        # Update order
        order.status = status
        order.filled_quantity = report.cumulative_quantity
        order.average_price = report.average_price

        # Move from pending to active
        if cl_ord_id in self._pending_orders:
            del self._pending_orders[cl_ord_id]

        logger.debug(f"Execution report: {order.id} -> {status.value}")

        # Notify handlers (run synchronously for now)

        for handler in self._execution_handlers:
            try:
                result = handler(report)
                if hasattr(result, "__await__"):
                    task = asyncio.ensure_future(result)
                    _BACKGROUND_TASKS.add(task)
                    task.add_done_callback(_BACKGROUND_TASKS.discard)
            except Exception as e:
                logger.error(f"Handler error: {e}")


class FIXApplication:
    """FIX application handler."""

    def __init__(self, adapter: FIXOrderAdapter) -> None:
        """Initialize application.

        Args:
            adapter: Parent FIX adapter
        """
        self.adapter = adapter

    def onCreate(self, session_id: Any) -> None:
        """Called when session is created."""
        logger.info(f"FIX session created: {session_id}")

    def onLogon(self, session_id: Any) -> None:
        """Called when logon completes."""
        logger.info(f"FIX logon: {session_id}")

    def onLogout(self, session_id: Any) -> None:
        """Called when logout completes."""
        logger.info(f"FIX logout: {session_id}")

    def toAdmin(self, message: Any, session_id: Any) -> None:
        """Called for outgoing admin messages."""
        pass

    def fromAdmin(self, message: Any, session_id: Any) -> None:
        """Called for incoming admin messages."""
        pass

    def toApp(self, message: Any, session_id: Any) -> None:
        """Called for outgoing application messages."""
        pass

    def fromApp(self, message: Any, session_id: Any) -> None:
        """Called for incoming application messages."""
        msg_type = message.getHeader().getField(fix.MsgType())

        if msg_type == fix.MsgType_ExecutionReport:
            self.adapter.handle_execution_report(message)
