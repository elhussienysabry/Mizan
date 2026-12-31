"""API pagination helpers. Application queries still return the full stored set."""

from __future__ import annotations

from collections.abc import Sequence
from typing import TypeVar

from pydantic import BaseModel, Field

T = TypeVar("T")


class PaginationMeta(BaseModel):
    """Stable pagination metadata."""

    limit: int
    offset: int
    total: int
    returned: int


class PageQuery(BaseModel):
    """Validated pagination query values."""

    limit: int = Field(default=50, ge=1, le=200)
    offset: int = Field(default=0, ge=0)


def paginate(
    items: Sequence[T], *, limit: int, offset: int
) -> tuple[tuple[T, ...], PaginationMeta]:
    """Return one page and its metadata without changing the source sequence."""
    total = len(items)
    page = tuple(items[offset : offset + limit])
    return page, PaginationMeta(limit=limit, offset=offset, total=total, returned=len(page))
