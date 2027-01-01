"""Shared search helpers for operator catalogue queries.

These helpers only filter already-stored records. They do not invent labels,
identifiers, or business outcomes.
"""

from __future__ import annotations

MAX_SEARCH_LENGTH = 200


def normalize_catalogue_search(value: str | None) -> str | None:
    """Return a case-folded search string, or None when the query is empty."""
    if value is None:
        return None
    if not isinstance(value, str):
        raise ValueError("q must be text")
    text = value.strip()
    if not text:
        return None
    if len(text) > MAX_SEARCH_LENGTH:
        raise ValueError(f"q must be at most {MAX_SEARCH_LENGTH} characters")
    return text.casefold()


def matches_catalogue_search(query: str | None, *values: object) -> bool:
    """Return True when query is absent or any supplied value contains it."""
    if query is None:
        return True
    for value in values:
        if value is None:
            continue
        if query in str(value).casefold():
            return True
    return False
