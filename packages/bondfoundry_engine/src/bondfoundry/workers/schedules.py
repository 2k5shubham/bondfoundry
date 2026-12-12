"""Recurring background tasks (cron + interval).

Loaded automatically when ``bondfoundry.workers`` is imported.
"""

from __future__ import annotations

import logging
from typing import Any

from fastworker import task

from .tasks import check_stale_curves_task

logger = logging.getLogger("bondfoundry.workers.schedules")


@task(cron="*/15 * * * *")
def stale_curve_sweep() -> dict[str, Any]:
    """Check the curve set every 15 minutes; flag anything > 1 day old.

    Auto-refresh is OFF by default — the sweep produces an audit trail
    of staleness which the agent (or a human) can act on. Operators
    flip ``BONDFOUNDRY_STALE_CURVE_AUTOREFRESH=1`` to opt in.
    """
    import os

    auto = os.environ.get("BONDFOUNDRY_STALE_CURVE_AUTOREFRESH") in {"1", "true", "yes"}
    result: dict[str, Any] = check_stale_curves_task(max_age_days=1, auto_refresh=auto)
    return result
