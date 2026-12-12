"""Illustrative demo book: instruments, curves, positions and trades.

Loaded by ``bondfoundry-seed --demo-book`` so a fresh ``docker compose``
stack has something to price. Everything here is **sample data** for
demos and screenshots — terms and curve levels are illustrative, not
reference data or market quotes. Values mirror ``examples/data/``.
"""

from __future__ import annotations

from datetime import date, timedelta
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..models import Curve, CurvePoint, Instrument, Position, Trade
from ..models.curve import CurveSource, CurveType
from ..models.instrument import CouponFrequency, DayCountConvention, InstrumentType
from ..models.trade import TradeSide, TradeSource

CURVE_DATE = date(2024, 12, 16)

INSTRUMENTS: list[dict[str, object]] = [
    {"isin": "US912828XG55", "issuer": "US Treasury", "currency": "USD", "coupon": "2.5",
     "frequency": "semiannual", "day_count": "ACT/ACT", "issue_date": "2022-01-15", "maturity_date": "2025-01-15"},
    {"isin": "US912828XH49", "issuer": "US Treasury", "currency": "USD", "coupon": "1.75",
     "frequency": "semiannual", "day_count": "ACT/ACT", "issue_date": "2021-02-15", "maturity_date": "2026-02-15"},
    {"isin": "DE0001102309", "issuer": "Federal Republic of Germany", "currency": "EUR", "coupon": "0",
     "frequency": "annual", "day_count": "ACT/ACT", "issue_date": "2019-03-08", "maturity_date": "2029-03-11",
     "instrument_type": "zero_coupon"},
    {"isin": "FR0010466938", "issuer": "Republic of France", "currency": "EUR", "coupon": "0.75",
     "frequency": "annual", "day_count": "ACT/ACT", "issue_date": "2017-05-25", "maturity_date": "2027-05-25"},
    {"isin": "GB00B15KXV33", "issuer": "UK Debt Management Office", "currency": "GBP", "coupon": "4.25",
     "frequency": "semiannual", "day_count": "ACT/ACT", "issue_date": "2005-06-07", "maturity_date": "2025-06-07"},
    {"isin": "XS1234567890", "issuer": "Illustrative Supranational", "currency": "USD", "coupon": "3.125",
     "frequency": "semiannual", "day_count": "30E/360", "issue_date": "2020-09-15", "maturity_date": "2030-09-15"},
]  # fmt: skip

CURVES: dict[str, list[tuple[str, str]]] = {
    "USD": [("0.25", "0.0475"), ("0.5", "0.0470"), ("1", "0.0460"), ("2", "0.0445"), ("3", "0.0435"),
            ("5", "0.0425"), ("7", "0.0420"), ("10", "0.0418"), ("15", "0.0425"), ("20", "0.0435"),
            ("30", "0.0450")],
    "EUR": [("0.25", "0.0325"), ("0.5", "0.0330"), ("1", "0.0340"), ("2", "0.0355"), ("3", "0.0370"),
            ("5", "0.0395"), ("7", "0.0415"), ("10", "0.0440"), ("15", "0.0465"), ("20", "0.0480"),
            ("30", "0.0495")],
    "GBP": [("0.25", "0.0450"), ("0.5", "0.0455"), ("1", "0.0465"), ("2", "0.0475"), ("3", "0.0485"),
            ("5", "0.0500"), ("7", "0.0510"), ("10", "0.0520"), ("15", "0.0530"), ("20", "0.0535"),
            ("30", "0.0540")],
}  # fmt: skip

# (isin, side, face quantity, price, trade date, counterparty)
TRADES: list[tuple[str, str, str, str, str, str]] = [
    ("US912828XH49", "BUY", "5000000", "96.75", "2024-11-04", "DEALER-A"),
    ("XS1234567890", "BUY", "2500000", "94.10", "2024-11-12", "DEALER-B"),
    ("DE0001102309", "BUY", "4000000", "84.90", "2024-11-20", "DEALER-C"),
    ("FR0010466938", "BUY", "3000000", "93.20", "2024-12-02", "DEALER-C"),
    ("GB00B15KXV33", "BUY", "1500000", "99.80", "2024-12-09", "DEALER-D"),
]


async def load_demo_book(
    session: AsyncSession, tenant_id: str, portfolio_id: str
) -> dict[str, int]:
    """Idempotently insert the illustrative book. Returns counts of rows added."""
    added = {"instruments": 0, "curves": 0, "trades": 0, "positions": 0}

    for spec in INSTRUMENTS:
        isin = str(spec["isin"])
        if (
            await session.execute(select(Instrument).where(Instrument.isin == isin))
        ).scalar_one_or_none():
            continue
        session.add(
            Instrument(
                isin=isin,
                issuer=str(spec["issuer"]),
                currency=str(spec["currency"]),
                instrument_type=InstrumentType(str(spec.get("instrument_type", "fixed"))),
                coupon=Decimal(str(spec["coupon"])),
                frequency=CouponFrequency(str(spec["frequency"])),
                day_count=DayCountConvention(str(spec["day_count"])),
                issue_date=date.fromisoformat(str(spec["issue_date"])),
                maturity_date=date.fromisoformat(str(spec["maturity_date"])),
                face_value=Decimal("100"),
                deflation_floor=True,
            )
        )
        added["instruments"] += 1
    await session.flush()

    for ccy, nodes in CURVES.items():
        exists = (
            await session.execute(
                select(Curve).where(Curve.currency == ccy, Curve.date == CURVE_DATE)
            )
        ).scalar_one_or_none()
        if exists:
            continue
        curve = Curve(
            date=CURVE_DATE,
            currency=ccy,
            type=CurveType.ZERO,
            source=CurveSource.STATIC_CSV,
        )
        session.add(curve)
        await session.flush()
        for term, rate in nodes:
            session.add(
                CurvePoint(
                    curve_id=curve.id,
                    term=Decimal(term),
                    rate=Decimal(rate),
                    maturity_date=CURVE_DATE + timedelta(days=int(float(term) * 365.25)),
                )
            )
        added["curves"] += 1

    have_trades = (
        await session.execute(select(Trade.id).where(Trade.portfolio_id == portfolio_id).limit(1))
    ).first()
    if not have_trades:
        ccy_by_isin = {str(s["isin"]): str(s["currency"]) for s in INSTRUMENTS}
        for isin, side, qty, px, td, cpty in TRADES:
            trade_date = date.fromisoformat(td)
            session.add(
                Trade(
                    tenant_id=tenant_id,
                    portfolio_id=portfolio_id,
                    isin=isin,
                    trade_date=trade_date,
                    settle_date=trade_date + timedelta(days=2),
                    side=TradeSide(side),
                    quantity=Decimal(qty),
                    price=Decimal(px),
                    currency=ccy_by_isin[isin],
                    counterparty=cpty,
                    source=TradeSource.MANUAL,
                )
            )
            session.add(
                Position(
                    tenant_id=tenant_id,
                    portfolio_id=portfolio_id,
                    isin=isin,
                    as_of=CURVE_DATE,
                    quantity=Decimal(qty),
                    cost_basis=Decimal(px),
                )
            )
            added["trades"] += 1
            added["positions"] += 1
    return added


__all__ = ["CURVE_DATE", "load_demo_book"]
