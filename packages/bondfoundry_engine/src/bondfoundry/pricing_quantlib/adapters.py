"""Engine factory — pick toy vs QuantLib backend based on env.

```
BONDFOUNDRY_PRICING_BACKEND=toy        # default; in-tree fast path
BONDFOUNDRY_PRICING_BACKEND=quantlib   # production, requires QuantLib
```

When the env var asks for QuantLib but it's not installed, the factory
raises rather than silently falling back — adopters who opt in want
to know if their wheel didn't install.
"""

from __future__ import annotations

import logging
import os
from typing import Literal

logger = logging.getLogger("bondfoundry.pricing_quantlib.adapters")

Backend = Literal["toy", "quantlib"]


def selected_backend() -> Backend:
    val = os.environ.get("BONDFOUNDRY_PRICING_BACKEND", "toy").lower()
    if val not in ("toy", "quantlib"):
        raise ValueError(f"BONDFOUNDRY_PRICING_BACKEND={val!r}; expected toy|quantlib")
    return val  # type: ignore[return-value]


def is_quantlib_active() -> bool:
    if selected_backend() != "quantlib":
        return False
    from .pricing import QuantLibBondPricingEngine

    if not QuantLibBondPricingEngine.is_available():
        raise RuntimeError(
            "BONDFOUNDRY_PRICING_BACKEND=quantlib but the QuantLib wheel is not installed. "
            "Install with: uv sync --extra quantlib"
        )
    return True


__all__ = ["Backend", "is_quantlib_active", "selected_backend"]
