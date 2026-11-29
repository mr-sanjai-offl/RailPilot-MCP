"""Shared response formatting, validation, and error handling helpers for MCP tools."""

import logging
import uuid
from collections.abc import Callable, Coroutine
from functools import wraps
from typing import Any, TypeVar

from railpilot.exceptions import RailPilotError, ValidationError

logger = logging.getLogger(__name__)

T = TypeVar("T")


def safe_tool_execution(
    func: Callable[..., Coroutine[Any, Any, dict[str, Any]]],
) -> Callable[..., Coroutine[Any, Any, dict[str, Any]]]:
    """Decorator to catch exceptions, format consistent safe MCP responses, and record metrics."""

    @wraps(func)
    async def wrapper(*args: Any, **kwargs: Any) -> dict[str, Any]:
        tool_name = func.__name__
        try:
            from railpilot.metrics import get_metrics_collector

            get_metrics_collector().record_mcp_call(tool_name)
        except Exception:  # noqa: BLE001
            pass

        try:
            return await func(*args, **kwargs)
        except RailPilotError as exc:
            try:
                from railpilot.metrics import get_metrics_collector

                get_metrics_collector().record_mcp_failure(tool_name, exc.code)
            except Exception:  # noqa: BLE001
                pass

            logger.warning(
                "Tool %s handled domain error [%s]: %s", tool_name, exc.code, exc.message
            )
            return {
                "status": "error",
                "error": {
                    "code": exc.code,
                    "message": exc.message,
                },
            }
        except Exception as exc:  # noqa: BLE001
            try:
                from railpilot.metrics import get_metrics_collector

                get_metrics_collector().record_mcp_failure(tool_name, "INTERNAL_ERROR")
            except Exception:  # noqa: BLE001
                pass

            logger.error("Unhandled error in tool %s: %s", tool_name, exc, exc_info=True)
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
    if not value or not isinstance(value, str):
        raise ValidationError(
            f"Missing or invalid {field_name}. Must be a valid UUID string.",
            details={field_name: value},
        )
    try:
        return uuid.UUID(value.strip())
    except Exception as exc:
        raise ValidationError(
            f"Invalid {field_name} format '{value}'. Must be a valid UUID.",
            details={field_name: value},
        ) from exc


def resolve_tool_user_id(user_id_str: str | None = None) -> uuid.UUID:
    """Parse and resolve user identity with authentication checks."""
    from railpilot.auth.context import resolve_authenticated_user_id

    parsed = parse_uuid(user_id_str, field_name="user_id") if user_id_str else None
    return resolve_authenticated_user_id(parsed)


def validate_string_length(value: str, max_length: int = 500, field_name: str = "text") -> str:
    """Validate string length does not exceed maximum allowed budget."""
    if not isinstance(value, str):
        raise ValidationError(f"Field {field_name} must be a string.")
    if len(value) > max_length:
        raise ValidationError(
            f"Field {field_name} exceeds maximum length of {max_length} characters (received {len(value)})."
        )
    return value.strip()


def validate_limit(limit: int, max_limit: int = 50, field_name: str = "limit") -> int:
    """Validate positive integer pagination/limit bounds."""
    if not isinstance(limit, int) or limit < 1:
        raise ValidationError(f"Field {field_name} must be a positive integer >= 1.")
    if limit > max_limit:
        raise ValidationError(f"Field {field_name} cannot exceed {max_limit} (received {limit}).")
    return limit


def validate_passenger_count(count: int, max_count: int = 6) -> int:
    """Validate passenger selection count against IRCTC booking maximums."""
    if count < 1:
        raise ValidationError("At least one passenger must be selected for booking.")
    if count > max_count:
        raise ValidationError(f"Cannot book more than {max_count} passengers per booking request.")
    return count
