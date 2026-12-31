"""JSON-safe conversion helpers for API responses.

Financial Decimal values are serialized as strings. Provenance, eligibility,
disposition, financial conditions, and technical conditions stay separate.
"""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from enum import Enum
from typing import Any
from uuid import UUID


def decimal_to_text(value: Decimal | None) -> str | None:
    """Return an exact decimal string. Never convert through float."""
    if value is None:
        return None
    return format(value, "f")


def datetime_to_text(value: datetime | None) -> str | None:
    """Return an ISO-8601 timestamp that keeps the recorded timezone."""
    if value is None:
        return None
    return value.isoformat()


def enum_to_text(value: Enum | str | None) -> str | None:
    if value is None:
        return None
    if isinstance(value, Enum):
        return str(value.value)
    return str(value)


def uuid_to_text(value: UUID | None) -> str | None:
    if value is None:
        return None
    return str(value)


def json_safe(value: Any) -> Any:
    """Convert nested application values into JSON-safe structures."""
    if value is None or isinstance(value, str | int | bool):
        return value
    if isinstance(value, float):
        raise TypeError("floating-point values are not allowed in API responses")
    if isinstance(value, Decimal):
        return decimal_to_text(value)
    if isinstance(value, UUID):
        return str(value)
    if isinstance(value, datetime):
        return datetime_to_text(value)
    if isinstance(value, Enum):
        return value.value
    if isinstance(value, dict):
        return {str(key): json_safe(item) for key, item in value.items()}
    if isinstance(value, list | tuple):
        return [json_safe(item) for item in value]
    if hasattr(value, "__dataclass_fields__"):
        return {
            field_name: json_safe(getattr(value, field_name))
            for field_name in value.__dataclass_fields__
        }
    raise TypeError(f"unsupported API serialization type: {type(value).__name__}")
