"""Yield-curve shock generators (parallel, twist, Nelson-Siegel)."""

from __future__ import annotations

from decimal import Decimal
from math import exp


def parallel_shift(
    points: list[tuple[Decimal, Decimal]], bps: Decimal
) -> list[tuple[Decimal, Decimal]]:
    """Shift every tenor by the same bp amount."""
    shift = bps / Decimal("10000")
    return [(t, r + shift) for t, r in points]


def twist_shift(
    points: list[tuple[Decimal, Decimal]],
    *,
    pivot_year: Decimal,
    short_bps: Decimal,
    long_bps: Decimal,
) -> list[tuple[Decimal, Decimal]]:
    """Steepener / flattener around ``pivot_year``.

    Short tenors get ``short_bps``; long tenors get ``long_bps``;
    linear interpolation between them.
    """
    out: list[tuple[Decimal, Decimal]] = []
    short_shift = short_bps / Decimal("10000")
    long_shift = long_bps / Decimal("10000")
    for t, r in points:
        if t <= pivot_year:
            shift = short_shift
        else:
            shift = long_shift
        out.append((t, r + shift))
    return out


def nelson_siegel_shift(
    points: list[tuple[Decimal, Decimal]],
    *,
    level_bps: Decimal,
    slope_bps: Decimal,
    curvature_bps: Decimal,
    tau: Decimal = Decimal("1.5"),
) -> list[tuple[Decimal, Decimal]]:
    """Apply a Nelson-Siegel shape shock — level + slope + curvature."""
    out: list[tuple[Decimal, Decimal]] = []
    for t, r in points:
        t_f = float(t)
        tau_f = float(tau)
        decay = (1 - exp(-t_f / tau_f)) / (t_f / tau_f) if t_f > 0 else 1.0
        curv = decay - exp(-t_f / tau_f)
        shift = (
            float(level_bps)
            + float(slope_bps) * decay
            + float(curvature_bps) * curv
        ) / 10000.0
        out.append((t, r + Decimal(str(shift))))
    return out


__all__ = ["nelson_siegel_shift", "parallel_shift", "twist_shift"]
