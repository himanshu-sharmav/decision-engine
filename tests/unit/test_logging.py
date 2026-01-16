"""
Unit tests for logging infrastructure.

Tests structured logging, correlation IDs, and formatters.
"""

import json
import logging
import pytest

from decision_engine.logging_config import (
    get_correlation_id,
    set_correlation_id,
    clear_correlation_id,
    JSONFormatter,
    TextFormatter,
    get_logger,
    get_logger_with_context,
    setup_logging,
)


class TestCorrelationID:
    """Test suite for correlation ID management."""
    
    def test_get_correlation_id_generates_new(self):
        """Test that get_correlation_id generates a new ID if none exists."""
        clear_correlation_id()
        correlation_id = get_correlation_id()
        
        assert correlation_id is not None
        assert len(correlation_id) > 0
    
    def test_set_and_get_correlation_id(self):
        """Test setting and getting correlation ID."""
        test_id = "test-correlation-id-123"
        set_correlation_id(test_id)
        
        assert get_correlation_id() == test_id
    
    def test_clear_correlation_id(self):
        """Test clearing correlation ID."""
        set_correlation_id("test-id")
        clear_correlation_id()
        
        # Should generate a new ID
        new_id = get_correlation_id()
        assert new_id != "test-id"


class TestJSONFormatter:
    """Test suite for JSON formatter."""
    
    def test_json_formatter_basic(self):
        """Test basic JSON formatting."""
        formatter = JSONFormatter()
        record = logging.LogRecord(
            name="test_logger",
            level=logging.INFO,
            pathname="test.py",
            lineno=10,
            msg="Test message",
            args=(),
            exc_info=None
        )
        
        formatted = formatter.format(record)
        log_data = json.loads(formatted)
        
        assert log_data["level"] == "INFO"
        assert log_data["logger"] == "test_logger"
        assert log_data["message"] == "Test message"
        assert "timestamp" in log_data
        assert "correlation_id" in log_data
    
    def test_json_formatter_with_correlation_id(self):
        """Test JSON formatting includes correlation ID."""
        set_correlation_id("test-correlation-123")
        
        formatter = JSONFormatter()
        record = logging.LogRecord(
            name="test_logger",
            level=logging.INFO,
            pathname="test.py",
            lineno=10,
            msg="Test message",
            args=(),
            exc_info=None
        )
        
        formatted = formatter.format(record)
        log_data = json.loads(formatted)
        
        assert log_data["correlation_id"] == "test-correlation-123"
        
        clear_correlation_id()


class TestTextFormatter:
    """Test suite for text formatter."""
    
    def test_text_formatter_includes_correlation_id(self):
        """Test that text formatter includes correlation ID."""
        set_correlation_id("test-correlation-456")
        
        formatter = TextFormatter(fmt="%(levelname)s - %(message)s")
        record = logging.LogRecord(
            name="test_logger",
            level=logging.INFO,
            pathname="test.py",
            lineno=10,
            msg="Test message",
            args=(),
            exc_info=None
        )
        
        formatted = formatter.format(record)
        
        assert "[test-correlation-456]" in formatted
        assert "INFO - Test message" in formatted
        
        clear_correlation_id()


class TestGetLogger:
    """Test suite for get_logger function."""
    
    def test_get_logger_returns_logger(self):
        """Test that get_logger returns a logger instance."""
        logger = get_logger("test_logger")
        
        assert isinstance(logger, logging.Logger)
        assert logger.name == "test_logger"


class TestGetLoggerWithContext:
    """Test suite for get_logger_with_context function."""
    
    def test_get_logger_with_context_returns_adapter(self):
        """Test that get_logger_with_context returns a logger adapter."""
        logger = get_logger_with_context("test_logger", user_id="user123")
        
        assert isinstance(logger, logging.LoggerAdapter)
        assert logger.extra["user_id"] == "user123"


class TestSetupLogging:
    """Test suite for setup_logging function."""
    
    def test_setup_logging_configures_root_logger(self):
        """Test that setup_logging configures the root logger."""
        setup_logging()
        
        root_logger = logging.getLogger()
        
        assert len(root_logger.handlers) > 0
        assert root_logger.level == logging.INFO
