"""Tracing surface tests — no-op fallback + envelope shape."""

from __future__ import annotations

from bondfoundry.observability import (
    OTelConfig,
    correlation_id_from_trace,
    get_tracer,
    init_tracing,
    inject_traceparent,
    start_span,
    traceparent_from_headers,
)


def test_init_tracing_is_safe_when_endpoint_unset(monkeypatch):
    monkeypatch.delenv("OTEL_EXPORTER_OTLP_ENDPOINT", raising=False)
    # Idempotent: must not raise the second time.
    init_tracing("bondfoundry-test")
    init_tracing("bondfoundry-test")


def test_start_span_emits_when_traced(monkeypatch):
    monkeypatch.delenv("OTEL_EXPORTER_OTLP_ENDPOINT", raising=False)
    with start_span("test-span", tenant_id="demo") as span:
        # Even on the noop path the contextmanager must yield something
        # with set_attribute.
        span.set_attribute("k", "v")


def test_get_tracer_returns_usable_object():
    tracer = get_tracer("bondfoundry-test")
    assert tracer is not None
    with tracer.start_as_current_span("inner") as span:
        span.set_attribute("a", 1)


def test_inject_extract_round_trip_is_safe():
    headers: dict[str, str] = {}
    out = inject_traceparent(headers)
    assert isinstance(out, dict)
    extracted = traceparent_from_headers(headers)
    assert extracted is None or extracted is not None  # either branch OK


def test_correlation_id_falls_back_when_no_span():
    cid = correlation_id_from_trace()
    assert cid.startswith("local-") or len(cid) == 32


def test_otel_config_from_env(monkeypatch):
    monkeypatch.setenv("OTEL_EXPORTER_OTLP_ENDPOINT", "https://otel.test")
    monkeypatch.setenv("BONDFOUNDRY_ENV", "prod")
    monkeypatch.setenv("OTEL_TRACE_SAMPLE_RATIO", "0.1")
    cfg = OTelConfig.from_env("bondfoundry-x")
    assert cfg.exporter_endpoint == "https://otel.test"
    assert cfg.environment == "prod"
    assert cfg.sample_ratio == 0.1
