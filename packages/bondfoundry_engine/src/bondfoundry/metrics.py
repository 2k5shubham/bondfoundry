"""Prometheus metrics for observability."""

import time
import typing
from collections import defaultdict
from dataclasses import dataclass, field

from fastapi import APIRouter, FastAPI, Request, Response
from fastapi.responses import PlainTextResponse
from starlette.middleware.base import BaseHTTPMiddleware

router = APIRouter()


@dataclass
class Counter:
    """Simple counter metric."""

    name: str
    help: str
    labels: list[str] = field(default_factory=list)
    _values: dict[tuple, float] = field(default_factory=lambda: defaultdict(float))

    def inc(self, value: float = 1, **label_values: str) -> None:
        """Increment counter."""
        key = tuple(label_values.get(lbl, "") for lbl in self.labels)
        self._values[key] += value

    def to_prometheus(self) -> str:
        """Format as Prometheus text."""
        lines = [f"# HELP {self.name} {self.help}", f"# TYPE {self.name} counter"]
        for label_key, value in self._values.items():
            if self.labels:
                label_str = ",".join(
                    f'{lbl}="{val}"' for lbl, val in zip(self.labels, label_key, strict=True)
                )
                lines.append(f"{self.name}{{{label_str}}} {value}")
            else:
                lines.append(f"{self.name} {value}")
        return "\n".join(lines)


@dataclass
class Histogram:
    """Simple histogram metric with predefined buckets."""

    name: str
    help: str
    labels: list[str] = field(default_factory=list)
    buckets: list[float] = field(
        default_factory=lambda: [0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1, 2.5, 5, 10]
    )
    _counts: dict[tuple, dict[float, int]] = field(
        default_factory=lambda: defaultdict(lambda: defaultdict(int))
    )
    _sums: dict[tuple, float] = field(default_factory=lambda: defaultdict(float))
    _totals: dict[tuple, int] = field(default_factory=lambda: defaultdict(int))

    def observe(self, value: float, **label_values: str) -> None:
        """Record an observation."""
        key = tuple(label_values.get(lbl, "") for lbl in self.labels)
        self._sums[key] += value
        self._totals[key] += 1
        # Only increment the smallest bucket that contains the value
        for bucket in sorted(self.buckets):
            if value <= bucket:
                self._counts[key][bucket] += 1
                break

    def to_prometheus(self) -> str:
        """Format as Prometheus text."""
        lines = [f"# HELP {self.name} {self.help}", f"# TYPE {self.name} histogram"]

        for label_key in set(self._counts.keys()) | set(self._sums.keys()):
            label_str = ""
            if self.labels:
                label_str = ",".join(
                    f'{lbl}="{val}"' for lbl, val in zip(self.labels, label_key, strict=True)
                )

            # Bucket counts (cumulative)
            cumulative = 0
            for bucket in self.buckets:
                cumulative += self._counts[label_key].get(bucket, 0)
                bucket_labels = f'{label_str},le="{bucket}"' if label_str else f'le="{bucket}"'
                lines.append(f"{self.name}_bucket{{{bucket_labels}}} {cumulative}")

            # +Inf bucket
            inf_labels = f'{label_str},le="+Inf"' if label_str else 'le="+Inf"'
            lines.append(f"{self.name}_bucket{{{inf_labels}}} {self._totals[label_key]}")

            # Sum and count
            if label_str:
                lines.append(f"{self.name}_sum{{{label_str}}} {self._sums[label_key]}")
                lines.append(f"{self.name}_count{{{label_str}}} {self._totals[label_key]}")
            else:
                lines.append(f"{self.name}_sum {self._sums[label_key]}")
                lines.append(f"{self.name}_count {self._totals[label_key]}")

        return "\n".join(lines)


@dataclass
class Gauge:
    """Simple gauge metric."""

    name: str
    help: str
    labels: list[str] = field(default_factory=list)
    _values: dict[tuple, float] = field(default_factory=lambda: defaultdict(float))

    def set(self, value: float, **label_values: str) -> None:
        """Set gauge value."""
        key = tuple(label_values.get(lbl, "") for lbl in self.labels)
        self._values[key] = value

    def inc(self, value: float = 1, **label_values: str) -> None:
        """Increment gauge."""
        key = tuple(label_values.get(lbl, "") for lbl in self.labels)
        self._values[key] += value

    def dec(self, value: float = 1, **label_values: str) -> None:
        """Decrement gauge."""
        key = tuple(label_values.get(lbl, "") for lbl in self.labels)
        self._values[key] -= value

    def to_prometheus(self) -> str:
        """Format as Prometheus text."""
        lines = [f"# HELP {self.name} {self.help}", f"# TYPE {self.name} gauge"]
        for label_key, value in self._values.items():
            if self.labels:
                label_str = ",".join(
                    f'{lbl}="{val}"' for lbl, val in zip(self.labels, label_key, strict=True)
                )
                lines.append(f"{self.name}{{{label_str}}} {value}")
            else:
                lines.append(f"{self.name} {value}")
        return "\n".join(lines)


# Global metrics registry
class MetricsRegistry:
    """Registry for all metrics."""

    def __init__(self) -> None:
        self.metrics: dict[str, Counter | Histogram | Gauge] = {}

    def register(self, metric: Counter | Histogram | Gauge) -> None:
        """Register a metric."""
        self.metrics[metric.name] = metric

    def get(self, name: str) -> Counter | Histogram | Gauge | None:
        """Get metric by name."""
        return self.metrics.get(name)

    def to_prometheus(self) -> str:
        """Format all metrics as Prometheus text."""
        return "\n\n".join(m.to_prometheus() for m in self.metrics.values())


# Global registry instance
registry = MetricsRegistry()

# Define standard metrics
http_requests_total = Counter(
    name="http_requests_total",
    help="Total HTTP requests",
    labels=["method", "path", "status"],
)
registry.register(http_requests_total)

http_request_duration_seconds = Histogram(
    name="http_request_duration_seconds",
    help="HTTP request latency in seconds",
    labels=["method", "path"],
)
registry.register(http_request_duration_seconds)

http_requests_in_progress = Gauge(
    name="http_requests_in_progress",
    help="HTTP requests currently being processed",
    labels=["method"],
)
registry.register(http_requests_in_progress)

pricing_calculations_total = Counter(
    name="pricing_calculations_total",
    help="Total pricing calculations",
    labels=["currency", "status"],
)
registry.register(pricing_calculations_total)

eod_valuations_total = Counter(
    name="eod_valuations_total",
    help="Total EOD valuations run",
    labels=["portfolio_id", "status"],
)
registry.register(eod_valuations_total)

curve_ingestions_total = Counter(
    name="curve_ingestions_total",
    help="Total curve ingestion operations",
    labels=["source", "currency", "status"],
)
registry.register(curve_ingestions_total)


RequestResponseEndpoint = typing.Callable[[Request], typing.Awaitable[Response]]


class MetricsMiddleware(BaseHTTPMiddleware):
    """Middleware to collect HTTP metrics."""

    def __init__(self, app: typing.Any, exclude_paths: list[str] | None = None) -> None:
        super().__init__(app)
        self.exclude_paths = exclude_paths or ["/metrics", "/health"]

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        """Collect request metrics."""
        if request.url.path in self.exclude_paths:
            return await call_next(request)

        method = request.method
        path = self._normalize_path(request.url.path)

        # Track in-progress
        http_requests_in_progress.inc(method=method)

        start_time = time.perf_counter()
        try:
            response = await call_next(request)
            status_code = str(response.status_code)
        except Exception:
            status_code = "500"
            raise
        finally:
            # Record duration
            duration = time.perf_counter() - start_time
            http_request_duration_seconds.observe(duration, method=method, path=path)

            # Record request count
            http_requests_total.inc(method=method, path=path, status=status_code)

            # Decrement in-progress
            http_requests_in_progress.dec(method=method)

        return response

    def _normalize_path(self, path: str) -> str:
        """Normalize path by replacing IDs with placeholders."""
        import re

        # Replace numeric IDs
        path = re.sub(r"/\d+", "/{id}", path)
        # Replace UUIDs
        path = re.sub(
            r"/[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}",
            "/{uuid}",
            path,
        )
        # Replace ISINs
        path = re.sub(r"/[A-Z]{2}[A-Z0-9]{9}[0-9]", "/{isin}", path)
        return path


@router.get("/metrics", response_class=PlainTextResponse)
async def get_metrics() -> str:
    """Prometheus metrics endpoint."""
    return registry.to_prometheus()


def setup_metrics(app: FastAPI) -> None:
    """Set up metrics collection."""
    app.add_middleware(MetricsMiddleware)
    app.include_router(router)
