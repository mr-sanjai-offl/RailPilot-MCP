"""Structured application logging configuration with sensitive data redaction."""

import json
import logging
import re
import sys
from typing import Any

from railpilot.config import Settings

# Regex patterns to detect and mask secrets in log messages
SENSITIVE_PATTERNS = [
    re.compile(
        r'(?i)(["\']?(?:password|passwd|secret|token|api[_-]?key|auth|cookie|cvv|card|otp|handoff_token)["\']?\s*[:=]\s*["\'])([^"\']+)(["\'])'
    ),
    re.compile(r"(?i)(bearer\s+)([a-zA-Z0-9_\-\.]{10,})"),
]

REDACTED_TEXT = "[REDACTED]"


class SecretRedactionFilter(logging.Filter):
    """Filter that masks sensitive tokens, passwords, and secrets in log records."""

    def filter(self, record: logging.LogRecord) -> bool:
        if isinstance(record.msg, str):
            record.msg = self._redact(record.msg)
        if record.args:
            if isinstance(record.args, dict):
                record.args = {
                    k: self._redact(v) if isinstance(v, str) else v for k, v in record.args.items()
                }
            elif isinstance(record.args, tuple):
                record.args = tuple(
                    self._redact(arg) if isinstance(arg, str) else arg for arg in record.args
                )
        return True

    @staticmethod
    def _redact(text: str) -> str:
        for pattern in SENSITIVE_PATTERNS:
            text = (
                pattern.sub(r"\g<1>" + REDACTED_TEXT + r"\g<3>", text)
                if "\\g<3>" in pattern.pattern
                else pattern.sub(r"\g<1>" + REDACTED_TEXT, text)
            )
        return text


class StructuredFormatter(logging.Formatter):
    """Human-readable formatter with correlation ID support for development."""

    def format(self, record: logging.LogRecord) -> str:
        timestamp = self.formatTime(record, "%Y-%m-%dT%H:%M:%S%z")
        service = getattr(record, "service", "railpilot")
        request_id = getattr(record, "request_id", None)
        if not request_id:
            try:
                from railpilot.middleware.security import get_current_request_id

                request_id = get_current_request_id()
            except ImportError:
                request_id = ""

        req_str = f" [req:{request_id[:8]}]" if request_id else ""
        base = f"[{timestamp}] [{record.levelname:<8}] [{service}]{req_str} [{record.name}]: {record.getMessage()}"
        if record.exc_info:
            base += "\n" + self.formatException(record.exc_info)
        return base


class JsonFormatter(logging.Formatter):
    """Production structured JSON log formatter."""

    def format(self, record: logging.LogRecord) -> str:
        request_id = getattr(record, "request_id", None)
        if not request_id:
            try:
                from railpilot.middleware.security import get_current_request_id

                request_id = get_current_request_id()
            except ImportError:
                request_id = ""

        log_data: dict[str, Any] = {
            "timestamp": self.formatTime(record, "%Y-%m-%dT%H:%M:%S%z"),
            "level": record.levelname,
            "service": "railpilot",
            "logger": record.name,
            "event": record.getMessage(),
        }

        if request_id:
            log_data["request_id"] = request_id

        duration_ms = getattr(record, "duration_ms", None)
        if duration_ms is not None:
            log_data["duration_ms"] = duration_ms

        if record.exc_info:
            log_data["exception"] = self.formatException(record.exc_info)

        return json.dumps(log_data)


def setup_logging(settings: Settings | None = None) -> None:
    """Initialize structured logging across the application."""
    log_level = getattr(logging, (settings.LOG_LEVEL if settings else "INFO").upper(), logging.INFO)
    is_production = settings.is_production if settings else False

    root_logger = logging.getLogger()
    root_logger.setLevel(log_level)

    # Clear existing handlers to prevent duplicate lines
    root_logger.handlers.clear()

    handler = logging.StreamHandler(sys.stdout)
    handler.setLevel(log_level)

    if is_production:
        handler.setFormatter(JsonFormatter())
    else:
        handler.setFormatter(StructuredFormatter())

    handler.addFilter(SecretRedactionFilter())
    root_logger.addHandler(handler)

    # Quiet overly chatty third-party loggers
    logging.getLogger("uvicorn.access").setLevel(logging.WARNING)
    logging.getLogger("asyncio").setLevel(logging.WARNING)


def get_logger(name: str) -> logging.Logger:
    """Return a logger configured with the given name."""
    return logging.getLogger(name)
