"""
Logging infrastructure with structured JSON logging.

Provides structured logging capabilities with correlation IDs for request tracing.
Supports both JSON and text formats based on configuration.
"""

import json
import logging
import sys
import uuid
from contextvars import ContextVar
from datetime import datetime, timezone
from typing import Any, Optional

from .config import get_settings


# Context variable for correlation ID (thread-safe)
correlation_id_var: ContextVar[Optional[str]] = ContextVar("correlation_id", default=None)


def get_correlation_id() -> str:
    """
    Get the current correlation ID from context.
    
    If no correlation ID is set, generates a new one.
    
    Returns:
        str: The correlation ID
    """
    correlation_id = correlation_id_var.get()
    if correlation_id is None:
        correlation_id = str(uuid.uuid4())
        correlation_id_var.set(correlation_id)
    return correlation_id


def set_correlation_id(correlation_id: str) -> None:
    """
    Set the correlation ID for the current context.
    
    Args:
        correlation_id: The correlation ID to set
    """
    correlation_id_var.set(correlation_id)


def clear_correlation_id() -> None:
    """Clear the correlation ID from the current context."""
    correlation_id_var.set(None)


class JSONFormatter(logging.Formatter):
    """
    Custom JSON formatter for structured logging.
    
    Formats log records as JSON objects with consistent structure:
    - timestamp: ISO 8601 timestamp
    - level: Log level (INFO, ERROR, etc.)
    - logger: Logger name
    - message: Log message
    - correlation_id: Request correlation ID
    - Additional fields from extra dict
    """
    
    def format(self, record: logging.LogRecord) -> str:
        """
        Format a log record as JSON.
        
        Args:
            record: The log record to format
            
        Returns:
            str: JSON-formatted log message
        """
        log_data = {
            "timestamp": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "correlation_id": get_correlation_id(),
        }
        
        # Add exception info if present
        if record.exc_info:
            log_data["exception"] = self.formatException(record.exc_info)
        
        # Add extra fields from record
        if hasattr(record, "extra_fields"):
            log_data.update(record.extra_fields)
        
        # Add any other custom attributes
        for key, value in record.__dict__.items():
            if key not in [
                "name", "msg", "args", "created", "filename", "funcName",
                "levelname", "levelno", "lineno", "module", "msecs",
                "message", "pathname", "process", "processName", "relativeCreated",
                "thread", "threadName", "exc_info", "exc_text", "stack_info",
                "extra_fields"
            ]:
                log_data[key] = value
        
        return json.dumps(log_data)


class TextFormatter(logging.Formatter):
    """
    Custom text formatter with correlation ID.
    
    Formats log records as human-readable text with correlation ID included.
    """
    
    def format(self, record: logging.LogRecord) -> str:
        """
        Format a log record as text.
        
        Args:
            record: The log record to format
            
        Returns:
            str: Text-formatted log message
        """
        correlation_id = get_correlation_id()
        original_format = super().format(record)
        return f"[{correlation_id}] {original_format}"


def setup_logging() -> None:
    """
    Set up logging configuration based on application settings.
    
    Configures:
    - Log level from settings
    - Log format (JSON or text) from settings
    - Handler for stdout
    - Root logger configuration
    """
    settings = get_settings()
    
    # Get log level
    log_level = getattr(logging, settings.log_level.upper(), logging.INFO)
    
    # Create handler
    handler = logging.StreamHandler(sys.stdout)
    handler.setLevel(log_level)
    
    # Set formatter based on configuration
    if settings.log_format.lower() == "json":
        formatter = JSONFormatter()
    else:
        formatter = TextFormatter(
            fmt="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S"
        )
    
    handler.setFormatter(formatter)
    
    # Configure root logger
    root_logger = logging.getLogger()
    root_logger.setLevel(log_level)
    root_logger.handlers.clear()
    root_logger.addHandler(handler)
    
    # Reduce noise from third-party libraries
    logging.getLogger("uvicorn").setLevel(logging.WARNING)
    logging.getLogger("uvicorn.access").setLevel(logging.WARNING)


def get_logger(name: str) -> logging.Logger:
    """
    Get a logger instance with the specified name.
    
    Args:
        name: The logger name (typically __name__)
        
    Returns:
        logging.Logger: The logger instance
    """
    return logging.getLogger(name)


class LoggerAdapter(logging.LoggerAdapter):
    """
    Logger adapter that adds extra fields to log records.
    
    Useful for adding context-specific information to all log messages.
    """
    
    def process(self, msg: str, kwargs: Any) -> tuple[str, Any]:
        """
        Process the log message and kwargs.
        
        Adds extra fields to the log record.
        
        Args:
            msg: The log message
            kwargs: Additional keyword arguments
            
        Returns:
            tuple: (message, kwargs) with extra fields added
        """
        # Ensure extra dict exists
        if "extra" not in kwargs:
            kwargs["extra"] = {}
        
        # Add adapter's extra fields
        kwargs["extra"]["extra_fields"] = {**self.extra, **kwargs["extra"]}
        
        return msg, kwargs


def get_logger_with_context(name: str, **context: Any) -> LoggerAdapter:
    """
    Get a logger with additional context fields.
    
    Args:
        name: The logger name
        **context: Additional context fields to include in all log messages
        
    Returns:
        LoggerAdapter: Logger adapter with context
    """
    logger = get_logger(name)
    return LoggerAdapter(logger, context)
