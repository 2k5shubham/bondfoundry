"""OpenTelemetry tracing surface for BondFoundry.

Centralises the SDK boot, propagation helpers, and the
``correlation_id`` ↔ ``trace_id`` join. Every service (engine REST,
engine MCP, agent, FIX acceptor, notifications dispatcher, fastworker)
calls :func:`init_tracing` at startup; the rest of the codebase uses
:func:`get_tracer` / :func:`start_span` to emit spans.

OTel is optional. When ``OTEL_EXPORTER_OTLP_ENDPOINT`` is unset the
``init_tracing`` call is a no-op and the helpers below silently
degrade to no-op spans so unit tests don't need to install the SDK.
"""

from __future__ import annotations

from .config import (
    OTelConfig,
    correlation_id_from_trace,
    get_tracer,
    init_tracing,
    inject_traceparent,
    start_span,
    traceparent_from_headers,
)

__all__ = [
    "OTelConfig",
    "correlation_id_from_trace",
    "get_tracer",
    "init_tracing",
    "inject_traceparent",
    "start_span",
    "traceparent_from_headers",
]
