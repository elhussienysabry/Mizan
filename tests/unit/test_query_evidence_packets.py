"""Unit tests for read-only evidence packet query validation."""

from __future__ import annotations

import pytest

from mizan.application.use_cases.query_evidence_packets import (
    EvidencePacketQueryError,
    GetEvidencePacketRequest,
    GetEvidencePacketUseCase,
    ListEvidencePacketsRequest,
    ListEvidencePacketsUseCase,
)


@pytest.mark.unit
def test_evidence_packet_queries_reject_invalid_request_types() -> None:
    with pytest.raises(EvidencePacketQueryError) as listing:
        ListEvidencePacketsUseCase().execute("not-a-request")  # type: ignore[arg-type]
    assert listing.value.stage == "request_validation"

    with pytest.raises(EvidencePacketQueryError) as detail:
        GetEvidencePacketUseCase().execute("not-a-request")  # type: ignore[arg-type]
    assert detail.value.stage == "request_validation"


@pytest.mark.unit
def test_evidence_packet_queries_reject_non_uuid_identifiers() -> None:
    with pytest.raises(EvidencePacketQueryError) as listing:
        ListEvidencePacketsUseCase().execute(
            ListEvidencePacketsRequest(matching_run_id="bad")  # type: ignore[arg-type]
        )
    assert listing.value.stage == "request_validation"

    with pytest.raises(EvidencePacketQueryError) as detail:
        GetEvidencePacketUseCase().execute(
            GetEvidencePacketRequest(
                matching_run_id="bad",  # type: ignore[arg-type]
                evidence_packet_id="also-bad",  # type: ignore[arg-type]
            )
        )
    assert detail.value.stage == "request_validation"
