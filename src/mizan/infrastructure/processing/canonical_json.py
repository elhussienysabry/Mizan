"""Deterministic canonical JSON serialization and SHA-256 integrity helpers.

Canonical JSON contract for MIZAN mapping definitions:

* Values are restricted to JSON types: object, array, string, integer, boolean,
  and null. Floating-point values (including NaN and Infinity), non-string
  object keys, and every non-JSON Python type (for example ``Decimal``,
  ``bytes``, ``tuple``, ``set``, or arbitrary objects) are rejected.
* Objects are serialized with their keys sorted lexicographically by Unicode
  code point at every nesting depth. Arrays preserve their supplied order.
* Serialization uses compact separators (no insignificant whitespace), UTF-8
  encoding, and no ASCII-only escaping (``ensure_ascii=False``). Strings still
  use the standard JSON escapes required for quotes, backslashes, and control
  characters.
* Integers are emitted in base ten without reformatting, booleans and null as
  lowercase JSON literals, and no value is silently coerced or normalized.
* Instead of using Python's ``repr()`` or any unstable serializer, the
  canonical form is produced by Python's standard JSON encoder after strict
  value validation, encoded directly as UTF-8 bytes.
* The SHA-256 digest is the lowercase hexadecimal digest of those exact bytes.
"""

from __future__ import annotations

import hashlib
import json

_CANONICAL_SEPARATORS = (",", ":")
_CANONICAL_ENCODING = "utf-8"


class CanonicalJsonError(ValueError):
    """Raised when a value cannot be represented by MIZAN canonical JSON."""


def _validate_json_value(
    value: object,
    *,
    path: str,
    active_containers: set[int],
) -> None:
    if value is None or isinstance(value, bool | str):
        return
    if isinstance(value, int):
        # bool is handled above because it is a subclass of int.
        return
    if isinstance(value, float):
        raise CanonicalJsonError(
            f"floating-point values are not supported in canonical JSON at {path}"
        )
    if isinstance(value, dict):
        container_id = id(value)
        if container_id in active_containers:
            raise CanonicalJsonError(f"cyclic object value at {path}")
        active_containers.add(container_id)
        try:
            for key, item in value.items():
                if not isinstance(key, str):
                    raise CanonicalJsonError(
                        f"object keys must be strings in canonical JSON at {path}"
                    )
                _validate_json_value(
                    item,
                    path=f"{path}.{key}",
                    active_containers=active_containers,
                )
        finally:
            active_containers.remove(container_id)
        return
    if isinstance(value, list):
        container_id = id(value)
        if container_id in active_containers:
            raise CanonicalJsonError(f"cyclic array value at {path}")
        active_containers.add(container_id)
        try:
            for index, item in enumerate(value):
                _validate_json_value(
                    item,
                    path=f"{path}[{index}]",
                    active_containers=active_containers,
                )
        finally:
            active_containers.remove(container_id)
        return
    raise CanonicalJsonError(f"unsupported canonical JSON value at {path}: {type(value).__name__}")


def canonical_json_bytes(value: object) -> bytes:
    """Return the exact UTF-8 canonical JSON bytes for one JSON value."""
    _validate_json_value(value, path="$", active_containers=set())
    try:
        serialized = json.dumps(
            value,
            ensure_ascii=False,
            sort_keys=True,
            separators=_CANONICAL_SEPARATORS,
            allow_nan=False,
        )
        return serialized.encode(_CANONICAL_ENCODING)
    except (TypeError, ValueError, UnicodeEncodeError) as exc:
        raise CanonicalJsonError(f"value is not serializable as canonical JSON: {exc}") from exc


def canonical_json_sha256(value: object) -> str:
    """Return the lowercase hexadecimal SHA-256 of the canonical JSON bytes."""
    return hashlib.sha256(canonical_json_bytes(value)).hexdigest()


__all__ = [
    "CanonicalJsonError",
    "canonical_json_bytes",
    "canonical_json_sha256",
]
