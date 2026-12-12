"""Optional auto-instrumentation hooks.

These call into the per-framework instrumentation libraries when
available. Each hook is safe to call without the corresponding library
installed — it logs and continues.
"""

from __future__ import annotations

import logging
from typing import Any

logger = logging.getLogger("bondfoundry.observability.instrumentation")


def instrument_fastapi(app: Any) -> None:
    try:
        from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
    except Exception:
        logger.debug("FastAPI OTel instrumentation not installed; skipping")
        return
    try:
        FastAPIInstrumentor.instrument_app(app)
    except Exception:
        logger.exception("FastAPI instrumentation failed")


def instrument_httpx() -> None:
    try:
        from opentelemetry.instrumentation.httpx import HTTPXClientInstrumentor
    except Exception:
        logger.debug("httpx OTel instrumentation not installed; skipping")
        return
    try:
        HTTPXClientInstrumentor().instrument()
    except Exception:
        logger.exception("httpx instrumentation failed")


def instrument_sqlalchemy(engine: Any = None) -> None:
    try:
        from opentelemetry.instrumentation.sqlalchemy import SQLAlchemyInstrumentor
    except Exception:
        logger.debug("sqlalchemy OTel instrumentation not installed; skipping")
        return
    try:
        SQLAlchemyInstrumentor().instrument(engine=engine)
    except Exception:
        logger.exception("sqlalchemy instrumentation failed")


__all__ = [
    "instrument_fastapi",
    "instrument_httpx",
    "instrument_sqlalchemy",
]
