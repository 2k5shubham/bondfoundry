"""Tests for Prometheus metrics module."""

import pytest

from bondfoundry.metrics import Counter, Gauge, Histogram, MetricsRegistry


class TestCounter:
    """Tests for Counter metric."""

    def test_counter_increment(self):
        """Test counter increment."""
        counter = Counter(name="test_counter", help="Test counter")
        counter.inc()
        counter.inc(5)

        output = counter.to_prometheus()
        assert "test_counter 6" in output

    def test_counter_with_labels(self):
        """Test counter with labels."""
        counter = Counter(
            name="test_counter_labels",
            help="Test counter with labels",
            labels=["method", "status"],
        )
        counter.inc(method="GET", status="200")
        counter.inc(method="POST", status="201")
        counter.inc(2, method="GET", status="200")

        output = counter.to_prometheus()
        assert 'test_counter_labels{method="GET",status="200"} 3' in output
        assert 'test_counter_labels{method="POST",status="201"} 1' in output

    def test_counter_prometheus_format(self):
        """Test Prometheus text format."""
        counter = Counter(name="http_total", help="Total HTTP requests")
        counter.inc()

        output = counter.to_prometheus()
        assert "# HELP http_total Total HTTP requests" in output
        assert "# TYPE http_total counter" in output


class TestGauge:
    """Tests for Gauge metric."""

    def test_gauge_set(self):
        """Test gauge set value."""
        gauge = Gauge(name="test_gauge", help="Test gauge")
        gauge.set(42)

        output = gauge.to_prometheus()
        assert "test_gauge 42" in output

    def test_gauge_inc_dec(self):
        """Test gauge increment and decrement."""
        gauge = Gauge(name="test_gauge_inc", help="Test gauge inc/dec")
        gauge.set(10)
        gauge.inc(5)
        gauge.dec(3)

        output = gauge.to_prometheus()
        assert "test_gauge_inc 12" in output

    def test_gauge_with_labels(self):
        """Test gauge with labels."""
        gauge = Gauge(
            name="active_connections",
            help="Active connections",
            labels=["service"],
        )
        gauge.set(5, service="api")
        gauge.set(10, service="worker")

        output = gauge.to_prometheus()
        assert 'active_connections{service="api"} 5' in output
        assert 'active_connections{service="worker"} 10' in output


class TestHistogram:
    """Tests for Histogram metric."""

    def test_histogram_observe(self):
        """Test histogram observation."""
        histogram = Histogram(
            name="test_histogram",
            help="Test histogram",
            buckets=[0.1, 0.5, 1.0, 5.0],
        )
        histogram.observe(0.05)
        histogram.observe(0.3)
        histogram.observe(2.0)

        output = histogram.to_prometheus()
        assert "test_histogram_bucket" in output
        assert "test_histogram_sum" in output
        assert "test_histogram_count" in output

    def test_histogram_buckets_cumulative(self):
        """Test histogram buckets are cumulative."""
        histogram = Histogram(
            name="latency",
            help="Request latency",
            buckets=[0.1, 0.5, 1.0],
        )
        histogram.observe(0.05)  # <= 0.1
        histogram.observe(0.3)   # <= 0.5
        histogram.observe(0.8)   # <= 1.0

        output = histogram.to_prometheus()
        # All 3 observations should be in the 1.0 bucket (cumulative)
        assert 'latency_bucket{le="1"} 3' in output or 'latency_bucket{le="1.0"} 3' in output

    def test_histogram_with_labels(self):
        """Test histogram with labels."""
        histogram = Histogram(
            name="http_duration",
            help="HTTP request duration",
            labels=["method"],
            buckets=[0.1, 1.0],
        )
        histogram.observe(0.05, method="GET")
        histogram.observe(0.5, method="POST")

        output = histogram.to_prometheus()
        assert 'method="GET"' in output
        assert 'method="POST"' in output


class TestMetricsRegistry:
    """Tests for MetricsRegistry."""

    def test_register_and_get(self):
        """Test registering and getting metrics."""
        registry = MetricsRegistry()
        counter = Counter(name="test_reg", help="Test")
        registry.register(counter)

        retrieved = registry.get("test_reg")
        assert retrieved is counter

    def test_get_unknown_returns_none(self):
        """Test getting unknown metric returns None."""
        registry = MetricsRegistry()
        assert registry.get("unknown") is None

    def test_to_prometheus_all_metrics(self):
        """Test formatting all metrics."""
        registry = MetricsRegistry()
        registry.register(Counter(name="counter1", help="Counter 1"))
        registry.register(Gauge(name="gauge1", help="Gauge 1"))

        output = registry.to_prometheus()
        assert "counter1" in output
        assert "gauge1" in output
