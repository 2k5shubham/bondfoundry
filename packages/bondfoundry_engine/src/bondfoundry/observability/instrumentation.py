"""Optional auto-instrumentation hooks.

These call into the per-framework instrumentation libraries when
available. Each hook is safe to call without the corresponding library
installed — it logs and continues.
"""

from __future__ import annotations

import logging

logger = logging.getLogger("bondfoundry.observability.instrumentation")


def instrument_fastapi(app) -> None:  # noqa: ANN001 — FastAPI is optional
    try:
        from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
    except Exception:  # noqa: BLE001
        logger.debug("FastAPI OTel instrumentation not installed; skipping")
        return
    try:
        FastAPIInstrumentor.instrument_app(app)
    except Exception:  # noqa: BLE001
        logger.exception("FastAPI instrumentation failed")


def instrument_httpx() -> None:
    try:
        from opentelemetry.instrumentation.httpx import HTTPXClientInstrumentor
    except Exception:  # noqa: BLE001
        logger.debug("httpx OTel instrumentation not installed; skipping")
        return
    try:
        HTTPXClientInstrumentor().instrument()
    except Exception:  # noqa: BLE001
        logger.exception("httpx instrumentation failed")


def instrument_sqlalchemy(engine=None) -> None:  # noqa: ANN001
    try:
        from opentelemetry.instrumentation.sqlalchemy import SQLAlchemyInstrumentor
    except Exception:  # noqa: BLE001
        logger.debug("sqlalchemy OTel instrumentation not installed; skipping")
        return
    try:
        SQLAlchemyInstrumentor().instrument(engine=engine)
    except Exception:  # noqa: BLE001
        logger.exception("sqlalchemy instrumentation failed")


__all__ = [
    "instrument_fastapi",
    "instrument_httpx",
    "instrument_sqlalchemy",
]
