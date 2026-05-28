"""Singleton fastworker client.

The client is created lazily on first use so importing this module
doesn't open a network connection during test collection. Use
:func:`get_client` to get an initialized instance; call
:func:`close_client` from FastAPI's shutdown hook.
"""

from __future__ import annotations

import asyncio
import logging
import os
from typing import TYPE_CHECKING, Optional

if TYPE_CHECKING:  # pragma: no cover
    from fastworker import Client

logger = logging.getLogger("bondfoundry.workers.client")

_client: Optional["Client"] = None
_lock = asyncio.Lock()


async def get_client() -> "Client":
    """Return the lazily-initialised fastworker client."""
    global _client
    if _client is not None:
        return _client
    async with _lock:
        if _client is not None:
            return _client
        from fastworker import Client

        discovery = os.environ.get(
            "BONDFOUNDRY_FASTWORKER_CONTROL_PLANE", "tcp://localhost:6000"
        )
        client = Client(discovery_address=discovery)
        await client.start()
        _client = client
        logger.info("fastworker client connected", extra={"discovery": discovery})
    return _client


def client() -> "Client":
    """Sync-style accessor — only valid after :func:`get_client` has run.

    Raises RuntimeError when called before initialisation; the caller
    should await ``get_client()`` instead.
    """
    if _client is None:
        raise RuntimeError(
            "fastworker client not initialised — call await get_client() first"
        )
    return _client


async def close_client() -> None:
    """Tear down the client. Called from app shutdown hooks."""
    global _client
    if _client is None:
        return
    _client.stop()
    _client = None
