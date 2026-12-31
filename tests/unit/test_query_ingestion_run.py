"""Unit tests for read-only ingestion and canonicalization query validation."""

from __future__ import annotations

import pytest

from mizan.application.use_cases.query_ingestion_run import (
    GetCanonicalizationRunRequest,
    GetCanonicalizationRunUseCase,
    GetIngestionRunRequest,
    GetIngestionRunUseCase,
    IngestionQueryError,
    ListIngestionRunsForSnapshotRequest,
    ListIngestionRunsForSnapshotUseCase,
)


@pytest.mark.unit
def test_ingestion_query_rejects_invalid_request_types() -> None:
    with pytest.raises(IngestionQueryError) as ingestion:
        GetIngestionRunUseCase().execute("not-a-request")  # type: ignore[arg-type]
    assert ingestion.value.stage == "request_validation"

    with pytest.raises(IngestionQueryError) as listing:
        ListIngestionRunsForSnapshotUseCase().execute("not-a-request")  # type: ignore[arg-type]
    assert listing.value.stage == "request_validation"

    with pytest.raises(IngestionQueryError) as canonical:
        GetCanonicalizationRunUseCase().execute("not-a-request")  # type: ignore[arg-type]
    assert canonical.value.stage == "request_validation"


@pytest.mark.unit
def test_ingestion_query_rejects_non_uuid_identifiers() -> None:
    with pytest.raises(IngestionQueryError) as ingestion:
        GetIngestionRunUseCase().execute(GetIngestionRunRequest(run_id="bad"))  # type: ignore[arg-type]
    assert ingestion.value.stage == "request_validation"

    with pytest.raises(IngestionQueryError) as listing:
        ListIngestionRunsForSnapshotUseCase().execute(
            ListIngestionRunsForSnapshotRequest(snapshot_id="bad")  # type: ignore[arg-type]
        )
    assert listing.value.stage == "request_validation"

    with pytest.raises(IngestionQueryError) as canonical:
        GetCanonicalizationRunUseCase().execute(
            GetCanonicalizationRunRequest(canonicalization_run_id="bad")  # type: ignore[arg-type]
        )
    assert canonical.value.stage == "request_validation"
