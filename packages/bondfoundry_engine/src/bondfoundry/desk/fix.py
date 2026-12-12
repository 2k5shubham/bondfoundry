"""FIX 4.4 helpers for the desk toolkit.

Wraps :mod:`bondfoundry_fix` — the same strict ``NewOrderSingle (D)``
validator the FIX acceptor runs before an order reaches the policy gate —
so an agent or a developer can check an OMS message offline and see how
the gateway would translate it into a ``create_trade`` call.
"""

from __future__ import annotations

from datetime import UTC, datetime
from decimal import Decimal
from typing import Any, Literal

SOH = "\x01"


def _parse(raw: str) -> Any:
    import simplefix

    text = raw.strip()
    if SOH not in text:
        # Accept the human-readable "|" or "^" delimited form people paste from logs.
        for sep in ("|", "^"):
            if sep in text:
                text = text.replace(sep, SOH)
                break
    if not text.endswith(SOH):
        text += SOH
    parser = simplefix.FixParser()
    parser.append_buffer(text.encode("ascii"))
    msg = parser.get_message()
    if msg is None:
        raise ValueError("could not parse a complete FIX message (need 8=FIX.4.4 ... 10=xxx)")
    return msg


def validate_new_order(raw: str, materiality_usd: Decimal | None = None) -> dict[str, Any]:
    """Validate a FIX 4.4 NewOrderSingle exactly as the BondFoundry acceptor does."""
    from bondfoundry_fix.fields import FixValidationError, validate_new_order_single

    try:
        msg = _parse(raw)
    except ValueError as exc:
        return {"valid": False, "reject": "BusinessMessageReject (35=j)", "reason": str(exc)}
    try:
        order = validate_new_order_single(msg)
    except FixValidationError as exc:
        return {
            "valid": False,
            "reject": "BusinessMessageReject (35=j)",
            "reason": exc.reason,
            "ref_msg_type": exc.ref_msg_type,
        }
    notional = (
        order.quantity * order.price / Decimal("100") if order.price is not None else order.quantity
    )
    out: dict[str, Any] = {
        "valid": True,
        "order": {
            "cl_ord_id": order.cl_ord_id,
            "isin": order.isin,
            "side": order.side,
            "quantity": str(order.quantity),
            "price": str(order.price) if order.price is not None else None,
            "ord_type": order.ord_type,
            "time_in_force": order.time_in_force,
            "settl_date": order.settl_date,
            "account": order.account,
            "transact_time": order.transact_time,
        },
        "gateway_translation": {
            "tool": "create_trade",
            "tier": "T2",
            "actor_kind": "engine",
            "approx_notional": str(notional.quantize(Decimal("0.01"))),
            "note": (
                "The acceptor maps the FIX session to an engine:fix:* actor and calls "
                "create_trade. Engine actors cannot auto-confirm above materiality, so "
                "large orders come back as a pending approval (ExecType=A) until a human approves."
            ),
        },
    }
    if materiality_usd is not None:
        out["gateway_translation"]["above_materiality"] = notional > materiality_usd
    return out


def build_new_order(
    isin: str,
    side: Literal["BUY", "SELL"],
    quantity: Decimal,
    price: Decimal | None = None,
    cl_ord_id: str = "ORD-1",
    sender_comp_id: str = "OMS01",
    target_comp_id: str = "BONDFOUNDRY",
    account: str | None = None,
    settl_date: str | None = None,
    seq_num: int = 2,
) -> dict[str, Any]:
    """Build a well-formed FIX 4.4 NewOrderSingle (useful for tests and the simulator)."""
    import simplefix

    now = datetime.now(tz=UTC).strftime("%Y%m%d-%H:%M:%S.%f")[:-3]
    msg = simplefix.FixMessage()
    msg.append_pair(8, "FIX.4.4", header=True)
    msg.append_pair(35, "D", header=True)
    msg.append_pair(49, sender_comp_id, header=True)
    msg.append_pair(56, target_comp_id, header=True)
    msg.append_pair(34, seq_num, header=True)
    msg.append_pair(52, now, header=True)
    msg.append_pair(11, cl_ord_id)
    if account:
        msg.append_pair(1, account)
    msg.append_pair(55, isin)
    msg.append_pair(48, isin)
    msg.append_pair(22, "4")  # SecurityIDSource = ISIN
    msg.append_pair(54, "1" if side == "BUY" else "2")
    msg.append_pair(38, str(quantity))
    if price is not None:
        msg.append_pair(40, "2")
        msg.append_pair(44, str(price))
    else:
        msg.append_pair(40, "1")
    msg.append_pair(59, "0")
    if settl_date:
        msg.append_pair(64, settl_date)
    msg.append_pair(60, now)
    raw = msg.encode().decode("ascii")
    return {"fix": raw.replace(SOH, "|"), "soh_delimited": raw}


__all__ = ["build_new_order", "validate_new_order"]
