"""Shared response formatting and error handling helpers for MCP tools."""

import logging
import uuid
from collections.abc import Callable, Coroutine
from functools import wraps
from typing import Any, TypeVar

from railpilot.exceptions import RailPilotError

logger = logging.getLogger(__name__)

T = TypeVar("T")


def safe_tool_execution(
    func: Callable[..., Coroutine[Any, Any, dict[str, Any]]],
) -> Callable[..., Coroutine[Any, Any, dict[str, Any]]]:
    """Decorator to catch exceptions and format consistent, safe MCP responses."""

    @wraps(func)
    async def wrapper(*args: Any, **kwargs: Any) -> dict[str, Any]:
        try:
            return await func(*args, **kwargs)
        except RailPilotError as exc:
            logger.warning(
                "Tool %s handled domain error [%s]: %s", func.__name__, exc.code, exc.message
            )
            return {
                "status": "error",
                "error": {
                    "code": exc.code,
                    "message": exc.message,
                },
            }
        except Exception as exc:  # noqa: BLE001
            logger.error("Unhandled error in tool %s: %s", func.__name__, exc, exc_info=True)
            return {
                "status": "error",
                "error": {
                    "code": "INTERNAL_ERROR",
                    "message": "An internal error occurred while processing the request.",
                },
            }

    return wrapper


def parse_uuid(value: str, field_name: str = "id") -> uuid.UUID:
    """Parse a UUID string safely or raise a RailPilotError with VALIDATION_ERROR."""
    try:
        return uuid.UUID(value.strip())
    except Exception as exc:
        from railpilot.exceptions import ValidationError

        raise ValidationError(
            f"Invalid {field_name} format '{value}'. Must be a valid UUID.",
            details={field_name: value},
        ) from exc
