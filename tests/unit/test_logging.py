"""Tests for structured logging module."""

import json
import logging

import pytest

from bondfoundry.logging import (
    CorrelationFilter,
    JSONFormatter,
    get_correlation_id,
    get_logger,
    set_correlation_id,
    setup_logging,
)


class TestCorrelationId:
    """Tests for correlation ID management."""

    def test_set_and_get_correlation_id(self):
        """Test setting and getting correlation ID."""
        # Set explicit ID
        cid = set_correlation_id("test-123")
        assert cid == "test-123"
        assert get_correlation_id() == "test-123"

    def test_generate_correlation_id(self):
        """Test generating correlation ID when none provided."""
        cid = set_correlation_id(None)
        assert cid is not None
        assert len(cid) == 36  # UUID format

    def test_correlation_id_context_var(self):
        """Test correlation ID is stored in context."""
        set_correlation_id("context-test")
        assert get_correlation_id() == "context-test"


class TestJSONFormatter:
    """Tests for JSON log formatter."""

    def test_basic_format(self):
        """Test basic JSON formatting."""
        formatter = JSONFormatter()
        record = logging.LogRecord(
            name="test",
            level=logging.INFO,
            pathname="",
            lineno=0,
            msg="Test message",
            args=(),
            exc_info=None,
        )

        result = formatter.format(record)
        data = json.loads(result)

        assert data["message"] == "Test message"
        assert data["level"] == "INFO"
        assert data["logger"] == "test"
        assert "timestamp" in data

    def test_format_with_correlation_id(self):
        """Test JSON formatting includes correlation ID."""
        set_correlation_id("json-test-id")
        formatter = JSONFormatter()
        record = logging.LogRecord(
            name="test",
            level=logging.INFO,
            pathname="",
            lineno=0,
            msg="Test",
            args=(),
            exc_info=None,
        )

        result = formatter.format(record)
        data = json.loads(result)

        assert data["correlation_id"] == "json-test-id"

    def test_format_with_extra_fields(self):
        """Test extra fields are included."""
        formatter = JSONFormatter(extra_fields={"service": "test-service"})
        record = logging.LogRecord(
            name="test",
            level=logging.INFO,
            pathname="",
            lineno=0,
            msg="Test",
            args=(),
            exc_info=None,
        )

        result = formatter.format(record)
        data = json.loads(result)

        assert data["service"] == "test-service"


class TestCorrelationFilter:
    """Tests for correlation filter."""

    def test_filter_adds_correlation_id(self):
        """Test filter adds correlation ID to record."""
        set_correlation_id("filter-test")
        filter = CorrelationFilter()
        record = logging.LogRecord(
            name="test",
            level=logging.INFO,
            pathname="",
            lineno=0,
            msg="Test",
            args=(),
            exc_info=None,
        )

        result = filter.filter(record)

        assert result is True
        assert record.correlation_id == "filter-test"


class TestSetupLogging:
    """Tests for logging setup."""

    def test_setup_logging_creates_handlers(self):
        """Test setup_logging configures handlers."""
        setup_logging(level="DEBUG", json_format=True, service_name="test")

        logger = get_logger("test.setup")
        assert logger is not None

    def test_get_logger_returns_logger(self):
        """Test get_logger returns a logger instance."""
        logger = get_logger("test.module")
        assert isinstance(logger, logging.Logger)
        assert logger.name == "test.module"
