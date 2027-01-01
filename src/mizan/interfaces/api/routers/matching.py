"""Matching-run API endpoints."""

# ruff: noqa: B008

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, Query

from mizan.application.lifecycle import matching_run_is_terminal, open_run_notice
from mizan.application.use_cases.execute_matching_run import (
    ExecuteMatchingRunRequest,
    ExecuteMatchingRunUseCase,
)
from mizan.application.use_cases.finalize_matching_run import (
    FinalizeMatchingRunRequest,
    FinalizeMatchingRunUseCase,
)
from mizan.application.use_cases.query_evidence_packets import (
    GetEvidencePacketRequest,
    GetEvidencePacketUseCase,
    ListEvidencePacketsRequest,
    ListEvidencePacketsUseCase,
)
from mizan.application.use_cases.query_matching_run_result import (
    GetMatchingRunResultRequest,
    GetMatchingRunResultUseCase,
)
from mizan.application.use_cases.query_operator_catalogues import (
    GetMatchingRuleVersionRequest,
    GetMatchingRuleVersionUseCase,
    ListMatchingRuleVersionsRequest,
    ListMatchingRuleVersionsUseCase,
    ListMatchingRunsRequest,
    ListMatchingRunsUseCase,
)
from mizan.application.use_cases.record_comparison_units import (
    DeclaredComparisonUnit,
    DeclaredComparisonUnitMember,
    RecordComparisonUnitsRequest,
    RecordComparisonUnitsUseCase,
)
from mizan.application.use_cases.record_evidence_packet import (
    EvidencePacketMarkerInput,
    EvidencePacketReferenceInput,
    RecordEvidencePacketRequest,
    RecordEvidencePacketUseCase,
)
from mizan.application.use_cases.register_matching_rule_version import (
    MatchingRuleScope,
    MatchingRuleScopeSourceFile,
    RegisterMatchingRuleVersionRequest,
    RegisterMatchingRuleVersionUseCase,
)
from mizan.application.use_cases.start_matching_run import (
    StartMatchingRunRequest,
    StartMatchingRunUseCase,
)
from mizan.domain.matching.contracts import (
    MemberSide,
    ReconciliationBoundary,
    RelationshipComposition,
    UnitEligibility,
)
from mizan.interfaces.api.deps import get_session_factory, require_session_factory
from mizan.interfaces.api.errors import ApiError
from mizan.interfaces.api.pagination import paginate
from mizan.interfaces.api.schemas import (
    ComparisonUnitsCreate,
    EvidencePacketCreate,
    MatchingRuleVersionCreate,
    MatchingRunCreate,
    MatchingRunExecute,
    MatchingRunFinalize,
)
from mizan.interfaces.api.serialize import datetime_to_text, enum_to_text, json_safe, uuid_to_text

router = APIRouter(tags=["matching"])


def _parse_enum(enum_type, value: str, field_name: str):
    try:
        return enum_type(value)
    except ValueError as exc:
        raise ApiError(
            status_code=400,
            code="invalid_request",
            message=f"{field_name} is not a supported value.",
            details={"field": field_name, "value": value},
        ) from exc


def _unit_payload(unit: object) -> dict[str, object]:
    return {
        "comparison_unit_id": uuid_to_text(unit.comparison_unit_id),
        "matching_run_id": uuid_to_text(unit.matching_run_id),
        "boundary": enum_to_text(unit.boundary),
        "composition": enum_to_text(unit.composition),
        "eligibility": enum_to_text(unit.eligibility),
        "eligibility_basis": unit.eligibility_basis,
        "recorded_at": datetime_to_text(unit.recorded_at),
        "members": [
            {
                "canonical_record_id": uuid_to_text(member.canonical_record_id),
                "canonical_record_type": member.canonical_record_type,
                "side": enum_to_text(member.side),
            }
            for member in unit.members
        ],
    }


def _outcome_payload(outcome: object) -> dict[str, object]:
    return {
        "boundary_outcome_id": uuid_to_text(outcome.boundary_outcome_id),
        "matching_run_id": uuid_to_text(outcome.matching_run_id),
        "comparison_unit_id": uuid_to_text(outcome.comparison_unit_id),
        "boundary": enum_to_text(outcome.boundary),
        "disposition": enum_to_text(outcome.disposition),
        "disposition_provenance": enum_to_text(outcome.disposition_provenance),
        "reason_code": outcome.reason_code,
        "unresolved_marker": outcome.unresolved_marker,
        "recorded_at": datetime_to_text(outcome.recorded_at),
        "evidence_packet_id": uuid_to_text(outcome.evidence_packet_id),
    }


def _evidence_packet_payload(packet: object) -> dict[str, object]:
    return {
        "evidence_packet_id": uuid_to_text(packet.evidence_packet_id),
        "matching_run_id": uuid_to_text(packet.matching_run_id),
        "boundary_outcome_id": uuid_to_text(packet.boundary_outcome_id),
        "assembled_at": datetime_to_text(packet.assembled_at),
        "references": [
            {
                "evidence_reference_id": uuid_to_text(item.evidence_reference_id),
                "target_kind": item.target_kind,
                "target_id": uuid_to_text(item.target_id),
                "cited_location": item.cited_location,
                "cited_value_context": item.cited_value_context,
            }
            for item in packet.references
        ],
        "markers": [
            {
                "evidence_marker_id": uuid_to_text(item.evidence_marker_id),
                "marker_kind": item.marker_kind,
                "marker_context": item.marker_context,
                "related_reference_id": uuid_to_text(item.related_reference_id),
            }
            for item in packet.markers
        ],
    }


@router.post("/matching-rule-versions")
def register_rule_version(
    payload: MatchingRuleVersionCreate,
    session_factory=Depends(get_session_factory),
) -> dict[str, object]:
    session_factory = require_session_factory(session_factory)
    result = RegisterMatchingRuleVersionUseCase(session_factory=session_factory).execute(
        RegisterMatchingRuleVersionRequest(
            version_label=payload.version_label,
            provisional_label=payload.provisional_label,
            scopes=tuple(
                MatchingRuleScope(
                    scope_id=scope.scope_id,
                    gateway_id=scope.gateway_id,
                    bank_account_reference=scope.bank_account_reference,
                    source_files=tuple(
                        MatchingRuleScopeSourceFile(
                            supplied_file_name=item.supplied_file_name,
                            source_category=item.source_category,
                        )
                        for item in scope.source_files
                    ),
                )
                for scope in payload.scopes
            ),
        )
    )
    return {
        "rule_version_id": uuid_to_text(result.rule_version_id),
        "version_label": result.version_label,
        "configuration_format_version": result.configuration_format_version,
        "provisional_label": result.provisional_label,
        "declared_at": datetime_to_text(result.declared_at),
        "reused_existing": result.reused_existing,
    }


def _rule_version_payload(view: object) -> dict[str, object]:
    return {
        "rule_version_id": uuid_to_text(view.rule_version_id),
        "version_label": view.version_label,
        "configuration_format_version": view.configuration_format_version,
        "provisional_label": view.provisional_label,
        "declared_at": datetime_to_text(view.declared_at),
        "scopes": [
            {
                "scope_id": scope.scope_id,
                "gateway_id": scope.gateway_id,
                "bank_account_reference": scope.bank_account_reference,
                "source_files": list(scope.source_files),
            }
            for scope in view.scopes
        ],
    }


@router.get("/matching-rule-versions")
def list_matching_rule_versions(
    q: str | None = Query(default=None, max_length=200),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    session_factory=Depends(get_session_factory),
) -> dict[str, object]:
    session_factory = require_session_factory(session_factory)
    records = ListMatchingRuleVersionsUseCase(session_factory=session_factory).execute(
        ListMatchingRuleVersionsRequest(q=q)
    )
    page, meta = paginate(records, limit=limit, offset=offset)
    return {
        "items": [_rule_version_payload(item) for item in page],
        "pagination": meta.model_dump(),
    }


@router.get("/matching-rule-versions/{rule_version_id}")
def get_matching_rule_version(
    rule_version_id: UUID,
    session_factory=Depends(get_session_factory),
) -> dict[str, object]:
    session_factory = require_session_factory(session_factory)
    view = GetMatchingRuleVersionUseCase(session_factory=session_factory).execute(
        GetMatchingRuleVersionRequest(rule_version_id=rule_version_id)
    )
    return _rule_version_payload(view)


@router.post("/matching-runs")
def create_matching_run(
    payload: MatchingRunCreate,
    session_factory=Depends(get_session_factory),
) -> dict[str, object]:
    session_factory = require_session_factory(session_factory)
    result = StartMatchingRunUseCase(session_factory=session_factory).execute(
        StartMatchingRunRequest(
            snapshot_id=payload.snapshot_id,
            ingestion_run_id=payload.ingestion_run_id,
            canonicalization_run_id=payload.canonicalization_run_id,
            rule_version_id=payload.rule_version_id,
            boundaries=tuple(
                _parse_enum(ReconciliationBoundary, value, "boundaries")
                for value in payload.boundaries
            ),
        )
    )
    return {
        "matching_run_id": uuid_to_text(result.matching_run_id),
        "snapshot_id": uuid_to_text(result.snapshot_id),
        "ingestion_run_id": uuid_to_text(result.ingestion_run_id),
        "canonicalization_run_id": uuid_to_text(result.canonicalization_run_id),
        "rule_version_id": uuid_to_text(result.rule_version_id),
        "rule_version_label": result.rule_version_label,
        "boundaries": [enum_to_text(boundary) for boundary in result.boundaries],
        "run_status": result.run_status,
        "started_at": datetime_to_text(result.started_at),
        "finalized_at": datetime_to_text(result.finalized_at),
    }


def _run_summary(result: object) -> dict[str, object]:
    return {
        "matching_run_id": uuid_to_text(result.matching_run_id),
        "snapshot_id": uuid_to_text(result.snapshot_id),
        "ingestion_run_id": uuid_to_text(result.ingestion_run_id),
        "canonicalization_run_id": uuid_to_text(result.canonicalization_run_id),
        "rule_version_id": uuid_to_text(result.rule_version_id),
        "rule_version_label": result.rule_version_label,
        "declared_boundaries": [enum_to_text(item) for item in result.declared_boundaries],
        "run_status": result.run_status,
        "started_at": datetime_to_text(result.started_at),
        "finalized_at": datetime_to_text(result.finalized_at),
        "terminal": matching_run_is_terminal(result.run_status, result.finalized_at),
        "open_run_notice": open_run_notice(
            terminal=matching_run_is_terminal(result.run_status, result.finalized_at)
        ),
        "limitation_context": json_safe(result.limitation_context),
        "engine_evaluated_outcome_count": result.engine_evaluated_outcome_count,
        "caller_declared_outcome_count": result.caller_declared_outcome_count,
        "confirmed_match_count": result.confirmed_match_count,
    }


def _matching_list_payload(record: object) -> dict[str, object]:
    return {
        "matching_run_id": uuid_to_text(record.matching_run_id),
        "snapshot_id": uuid_to_text(record.snapshot_id),
        "snapshot_reference": record.snapshot_reference,
        "ingestion_run_id": uuid_to_text(record.ingestion_run_id),
        "canonicalization_run_id": uuid_to_text(record.canonicalization_run_id),
        "rule_version_id": uuid_to_text(record.rule_version_id),
        "rule_version_label": record.rule_version_label,
        "rule_version_provisional_label": record.rule_version_provisional_label,
        "declared_boundaries": list(record.declared_boundaries),
        "run_status": record.run_status,
        "started_at": datetime_to_text(record.started_at),
        "finalized_at": datetime_to_text(record.finalized_at),
    }


@router.get("/matching-runs")
def list_matching_runs(
    q: str | None = Query(default=None, max_length=200),
    run_status: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    session_factory=Depends(get_session_factory),
) -> dict[str, object]:
    session_factory = require_session_factory(session_factory)
    records = ListMatchingRunsUseCase(session_factory=session_factory).execute(
        ListMatchingRunsRequest(q=q, run_status=run_status)
    )
    page, meta = paginate(records, limit=limit, offset=offset)
    return {
        "items": [_matching_list_payload(item) for item in page],
        "pagination": meta.model_dump(),
    }


@router.get("/matching-runs/{matching_run_id}")
def get_matching_run(
    matching_run_id: UUID,
    session_factory=Depends(get_session_factory),
) -> dict[str, object]:
    session_factory = require_session_factory(session_factory)
    result = GetMatchingRunResultUseCase(session_factory=session_factory).execute(
        GetMatchingRunResultRequest(matching_run_id=matching_run_id)
    )
    return _run_summary(result)


@router.get("/matching-runs/{matching_run_id}/result")
def get_matching_run_result(
    matching_run_id: UUID,
    session_factory=Depends(get_session_factory),
) -> dict[str, object]:
    session_factory = require_session_factory(session_factory)
    result = GetMatchingRunResultUseCase(session_factory=session_factory).execute(
        GetMatchingRunResultRequest(matching_run_id=matching_run_id)
    )
    return {
        "run": _run_summary(result),
        "units": [_unit_payload(unit) for unit in result.units],
        "outcomes": [_outcome_payload(outcome) for outcome in result.outcomes],
        "financial_conditions": [json_safe(item) for item in result.financial_conditions],
        "technical_conditions": [json_safe(item) for item in result.technical_conditions],
        "stage_outcomes": [json_safe(item) for item in result.stage_outcomes],
        "exceptions": [json_safe(item) for item in result.exceptions],
        "eligibility_counts": result.unit_counts_by_boundary_eligibility(),
    }


@router.get("/matching-runs/{matching_run_id}/outcomes")
def list_matching_outcomes(
    matching_run_id: UUID,
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    session_factory=Depends(get_session_factory),
) -> dict[str, object]:
    session_factory = require_session_factory(session_factory)
    result = GetMatchingRunResultUseCase(session_factory=session_factory).execute(
        GetMatchingRunResultRequest(matching_run_id=matching_run_id)
    )
    page, meta = paginate(result.outcomes, limit=limit, offset=offset)
    return {
        "matching_run_id": uuid_to_text(matching_run_id),
        "items": [_outcome_payload(outcome) for outcome in page],
        "pagination": meta.model_dump(),
        "engine_evaluated_outcome_count": result.engine_evaluated_outcome_count,
        "caller_declared_outcome_count": result.caller_declared_outcome_count,
        "confirmed_match_count": result.confirmed_match_count,
    }


@router.get("/matching-runs/{matching_run_id}/units")
def list_matching_units(
    matching_run_id: UUID,
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    session_factory=Depends(get_session_factory),
) -> dict[str, object]:
    session_factory = require_session_factory(session_factory)
    result = GetMatchingRunResultUseCase(session_factory=session_factory).execute(
        GetMatchingRunResultRequest(matching_run_id=matching_run_id)
    )
    page, meta = paginate(result.units, limit=limit, offset=offset)
    return {
        "matching_run_id": uuid_to_text(matching_run_id),
        "items": [_unit_payload(unit) for unit in page],
        "pagination": meta.model_dump(),
    }


@router.post("/matching-runs/{matching_run_id}/execute")
def execute_matching_run(
    matching_run_id: UUID,
    payload: MatchingRunExecute,
    session_factory=Depends(get_session_factory),
) -> dict[str, object]:
    session_factory = require_session_factory(session_factory)
    result = ExecuteMatchingRunUseCase(session_factory=session_factory).execute(
        ExecuteMatchingRunRequest(matching_run_id=matching_run_id, finalize=payload.finalize)
    )
    return {
        "matching_run_id": uuid_to_text(result.matching_run_id),
        "rule_version_id": uuid_to_text(result.rule_version_id),
        "run_status": result.run_status,
        "summary": json_safe(result.summary),
    }


@router.post("/matching-runs/{matching_run_id}/finalize")
def finalize_matching_run(
    matching_run_id: UUID,
    payload: MatchingRunFinalize,
    session_factory=Depends(get_session_factory),
) -> dict[str, object]:
    session_factory = require_session_factory(session_factory)
    result = FinalizeMatchingRunUseCase(session_factory=session_factory).execute(
        FinalizeMatchingRunRequest(
            matching_run_id=matching_run_id,
            execution_failure=payload.execution_failure,
        )
    )
    return {
        "matching_run_id": uuid_to_text(result.matching_run_id),
        "run_status": result.run_status,
        "finalized_at": datetime_to_text(result.finalized_at),
        "limitation_context": json_safe(result.limitation_context),
        "outcome_ids": [uuid_to_text(item) for item in result.outcome_ids],
        "total_units": result.total_units,
        "eligible_units": result.eligible_units,
        "undetermined_units": result.undetermined_units,
        "engine_evaluated_eligible_units": result.engine_evaluated_eligible_units,
        "caller_declared_outcomes": result.caller_declared_outcomes,
        "evaluated_coverage_complete": result.evaluated_coverage_complete,
    }


@router.get("/matching-runs/{matching_run_id}/evidence-packets")
def list_evidence_packets(
    matching_run_id: UUID,
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    session_factory=Depends(get_session_factory),
) -> dict[str, object]:
    session_factory = require_session_factory(session_factory)
    packets = ListEvidencePacketsUseCase(session_factory=session_factory).execute(
        ListEvidencePacketsRequest(matching_run_id=matching_run_id)
    )
    page, meta = paginate(packets, limit=limit, offset=offset)
    return {
        "matching_run_id": uuid_to_text(matching_run_id),
        "items": [_evidence_packet_payload(packet) for packet in page],
        "pagination": meta.model_dump(),
    }


@router.get("/matching-runs/{matching_run_id}/evidence-packets/{evidence_packet_id}")
def get_evidence_packet(
    matching_run_id: UUID,
    evidence_packet_id: UUID,
    session_factory=Depends(get_session_factory),
) -> dict[str, object]:
    session_factory = require_session_factory(session_factory)
    packet = GetEvidencePacketUseCase(session_factory=session_factory).execute(
        GetEvidencePacketRequest(
            matching_run_id=matching_run_id,
            evidence_packet_id=evidence_packet_id,
        )
    )
    return _evidence_packet_payload(packet)


@router.post("/matching-runs/{matching_run_id}/evidence-packets")
def record_evidence_packet(
    matching_run_id: UUID,
    payload: EvidencePacketCreate,
    session_factory=Depends(get_session_factory),
) -> dict[str, object]:
    session_factory = require_session_factory(session_factory)
    result = RecordEvidencePacketUseCase(session_factory=session_factory).execute(
        RecordEvidencePacketRequest(
            matching_run_id=matching_run_id,
            boundary_outcome_id=payload.boundary_outcome_id,
            references=tuple(
                EvidencePacketReferenceInput(
                    target_kind=item.target_kind,
                    target_id=item.target_id,
                    cited_location=item.cited_location,
                    cited_value_context=item.cited_value_context,
                )
                for item in payload.references
            ),
            markers=tuple(
                EvidencePacketMarkerInput(
                    marker_kind=item.marker_kind,
                    marker_context=item.marker_context,
                    related_reference_index=item.related_reference_index,
                )
                for item in payload.markers
            ),
        )
    )
    return {
        "evidence_packet_id": uuid_to_text(result.evidence_packet_id),
        "matching_run_id": uuid_to_text(result.matching_run_id),
        "boundary_outcome_id": uuid_to_text(result.boundary_outcome_id),
        "assembled_at": datetime_to_text(result.assembled_at),
    }


@router.post("/matching-runs/{matching_run_id}/comparison-units")
def record_comparison_units(
    matching_run_id: UUID,
    payload: ComparisonUnitsCreate,
    session_factory=Depends(get_session_factory),
) -> dict[str, object]:
    session_factory = require_session_factory(session_factory)
    result = RecordComparisonUnitsUseCase(session_factory=session_factory).execute(
        RecordComparisonUnitsRequest(
            matching_run_id=matching_run_id,
            units=tuple(
                DeclaredComparisonUnit(
                    boundary=_parse_enum(ReconciliationBoundary, unit.boundary, "boundary"),
                    composition=_parse_enum(
                        RelationshipComposition, unit.composition, "composition"
                    ),
                    eligibility=_parse_enum(UnitEligibility, unit.eligibility, "eligibility"),
                    eligibility_basis=unit.eligibility_basis,
                    members=tuple(
                        DeclaredComparisonUnitMember(
                            canonical_record_id=member.canonical_record_id,
                            canonical_record_type=member.canonical_record_type,
                            side=_parse_enum(MemberSide, member.side, "side"),
                        )
                        for member in unit.members
                    ),
                )
                for unit in payload.units
            ),
        )
    )
    return {
        "matching_run_id": uuid_to_text(result.matching_run_id),
        "canonicalization_run_id": uuid_to_text(result.canonicalization_run_id),
        "recorded_at": datetime_to_text(result.recorded_at),
        "units": [
            {
                "comparison_unit_id": uuid_to_text(unit.comparison_unit_id),
                "boundary": enum_to_text(unit.boundary),
                "composition": enum_to_text(unit.composition),
                "eligibility": enum_to_text(unit.eligibility),
                "eligibility_basis": unit.eligibility_basis,
            }
            for unit in result.units
        ],
    }
