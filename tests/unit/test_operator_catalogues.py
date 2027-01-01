"""Unit tests for operator catalogue search and ingestion source listing."""

from __future__ import annotations

from pathlib import Path

import pytest

from mizan.application.use_cases.catalogue_search import (
    matches_catalogue_search,
    normalize_catalogue_search,
)
from mizan.application.use_cases.list_ingestion_sources import (
    IngestionSourceQueryError,
    list_ingestion_source_directories,
)


@pytest.mark.unit
def test_catalogue_search_is_case_insensitive_and_bounded() -> None:
    assert normalize_catalogue_search("  Northstar  ") == "northstar"
    assert normalize_catalogue_search("   ") is None
    assert matches_catalogue_search("north", "Northstar Commerce")
    assert not matches_catalogue_search("bank", "orders_to_payments")
    with pytest.raises(ValueError, match="at most 200"):
        normalize_catalogue_search("x" * 201)


@pytest.mark.unit
def test_ingestion_source_listing_stays_inside_root(tmp_path: Path) -> None:
    allowed = tmp_path / "batch-a" / "raw"
    allowed.mkdir(parents=True)
    (allowed / "orders.csv").write_text("header\n", encoding="utf-8")
    hidden = tmp_path / ".secret"
    hidden.mkdir()
    (hidden / "notes.txt").write_text("nope\n", encoding="utf-8")
    outside = tmp_path.parent / f"{tmp_path.name}-outside"
    outside.mkdir()
    (outside / "escape.csv").write_text("nope\n", encoding="utf-8")
    link = tmp_path / "linked"
    link.symlink_to(outside, target_is_directory=True)

    sources = list_ingestion_source_directories(tmp_path)
    paths = {item.relative_path for item in sources}
    assert "batch-a/raw" in paths
    assert ".secret" not in paths
    assert "linked" not in paths
    assert all(not item.relative_path.startswith("/") for item in sources)
    assert all(".." not in Path(item.relative_path).parts for item in sources)


@pytest.mark.unit
def test_ingestion_source_listing_rejects_missing_root(tmp_path: Path) -> None:
    missing = tmp_path / "missing"
    with pytest.raises(IngestionSourceQueryError, match="not a directory"):
        list_ingestion_source_directories(missing)
