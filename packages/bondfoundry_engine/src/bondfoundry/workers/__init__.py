"""BondFoundry background tasks — built on fastworker.

Public entry points:

- :data:`client` — singleton ``fastworker.Client`` for submitting tasks
- ``tasks`` module — every ``@task``-decorated handler
- ``runtime`` module — control-plane + worker console scripts
- ``schedules`` module — recurring/cron tasks
"""

from . import schedules, tasks  # noqa: F401  (registers tasks with fastworker)
from .client import client, get_client

__all__ = ["client", "get_client", "schedules", "tasks"]
