"""Focused unit checks for remaining Phase 8.16 verification gaps."""

from __future__ import annotations

import importlib
import uuid
from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest

from mizan.application.use_cases import __all__ as APPLICATION_USE_CASES
from mizan.application.use_cases.create_matching_run import (
    CreateMatchingRunRequest,
    CreateMatchingRunUseCase,
    MatchingRunCreationError,
)
from mizan.application.use_cases.query_matching_run_result import MatchingRunResult
from mizan.domain.matching.contracts import (
    BoundaryDisposition,
    ProvenanceSource,
    ReconciliationBoundary,
    RelationshipComposition,
    UnitEligibility,
)
from mizan.domain.matching.engine import (
    CanonicalRecordFacts,
    OrderFact,
    PaymentFact,
    evaluate_matching_run,
)
from mizan.infrastructure.database.repositories.matching import (
    BoundaryOutcomeRead,
    ComparisonUnitRead,
    MatchingRunRecord,
    MatchingRunStateError,
)
from mizan.infrastructure.processing.matching_rules import (
    build_matching_rule_payload,
    validate_matching_rule_payload,
)
from mizan.interfaces.cli.main import build_app

pytestmark = pytest.mark.unit
create_matching_run_module = importlib.import_module(
    "mizan.application.use_cases.create_matching_run"
)

NOW = datetime(2026, 1, 5, 10, 0, tzinfo=UTC)
FORBIDDEN_CAPABILITY_TOKENS = (
    "refund",
    "adjust",
    "journal",
    "approve",
    "closure",
    "close_exception",
    "write_off",
)


def _scopes() -> list[dict[str, object]]:
    return [
        {
            "scope_id": "scope-a",
            "gateway_id": "gateway-a",
            "bank_account_reference": "account-a",
            "source_files": [
                {"supplied_file_name": "a-orders.csv", "source_category": "Orders"},
                {
                    "supplied_file_name": "a-payments.csv",
                    "source_category": "Payment Transactions",
                },
                {
                    "supplied_file_name": "a-lines.csv",
                    "source_category": "Gateway Settlements",
                },
            ],
        }
    ]


def _rule_set():
    payload = build_matching_rule_payload(scopes=_scopes())
    return validate_matching_rule_payload(payload, configuration_format_version="1")


def _base(record_id: uuid.UUID, file_id: uuid.UUID, file_name: str, category: str):
    return {
        "canonical_record_id": record_id,
        "canonicalization_run_id": uuid.UUID(int=999),
        "raw_record_id": uuid.uuid4(),
        "validation_result_id": uuid.uuid4(),
        "source_file_id": file_id,
        "source_file_name": file_name,
        "source_category": category,
        "source_row_number": 2,
    }


def _order(record_id, file_id, ref, *, amount="100.00", created_at=NOW):
    return OrderFact(
        **_base(record_id, file_id, "a-orders.csv", "Orders"),
        order_id=f"order-{record_id}",
        order_reference=ref,
        order_status="confirmed",
        order_amount=Decimal(amount),
        currency="EGP",
        order_created_at=created_at,
    )


def _payment(
    record_id,
    file_id,
    gateway_ref,
    merchant_ref,
    *,
    amount="100.00",
    timestamp=NOW,
    event_type="capture",
    event_status="captured",
):
    return PaymentFact(
        **_base(record_id, file_id, "a-payments.csv", "Payment Transactions"),
        payment_id=f"payment-{record_id}",
        event_type=event_type,
        event_status=event_status,
        event_amount=Decimal(amount),
        currency="EGP",
        gateway_reference=gateway_ref,
        event_timestamp=timestamp,
        merchant_order_reference=merchant_ref,
        merchant_order_reference_available=merchant_ref is not None,
    )


def _evaluate(orders, payments):
    file_orders = orders[0].source_file_id
    file_payments = payments[0].source_file_id
    return evaluate_matching_run(
        run_id=uuid.uuid4(),
        rule_set=_rule_set(),
        facts=CanonicalRecordFacts(
            orders=orders,
            payments=payments,
            settlement_batches=(),
            settlement_lines=(),
        ),
        scope_by_file_id={file_orders: "scope-a", file_payments: "scope-a"},
        declared_boundaries=(ReconciliationBoundary.ORDERS_TO_PAYMENTS,),
    )


def test_equal_amount_and_near_dates_without_shared_reference_never_confirm() -> None:
    file_orders, file_payments = uuid.uuid4(), uuid.uuid4()
    order_id, payment_id = uuid.uuid4(), uuid.uuid4()
    result = _evaluate(
        (_order(order_id, file_orders, "ORDER-ONLY"),),
        (
            _payment(
                payment_id,
                file_payments,
                "GW-1",
                "PAYMENT-ONLY",
                timestamp=NOW + timedelta(hours=2),
            ),
        ),
    )

    assert all(
        outcome.disposition is not BoundaryDisposition.CONFIRMED_MATCH
        for outcome in result.outcomes
    )
    order_unit = next(
        item
        for item in result.unit_results
        if order_id in {member.canonical_record_id for member in item.unit.members}
    )
    assert order_unit.outcome is not None
    assert order_unit.outcome.disposition is BoundaryDisposition.UNMATCHED_EXCEPTION
    assert order_unit.outcome.reason_code == "no_exact_key_counterpart"


def test_authorization_without_capture_is_excluded_and_does_not_assert_payment_state() -> None:
    file_orders, file_payments = uuid.uuid4(), uuid.uuid4()
    order_id, payment_id = uuid.uuid4(), uuid.uuid4()
    result = _evaluate(
        (_order(order_id, file_orders, "AUTH-REF"),),
        (
            _payment(
                payment_id,
                file_payments,
                "GW-AUTH",
                "AUTH-REF",
                event_type="authorization",
                event_status="authorized",
            ),
        ),
    )

    excluded = {item.canonical_record_id: item.reason.value for item in result.excluded_records}
    assert excluded[payment_id] == "non_capture_payment"
    statements = " ".join(
        [outcome.reason_code for outcome in result.outcomes]
        + [
            marker.marker_context
            for outcome in result.outcomes
            for marker in outcome.evidence_markers
        ]
    ).lower()
    assert "unpaid" not in statements
    assert "received" not in statements
    assert all(
        outcome.disposition is not BoundaryDisposition.CONFIRMED_MATCH
        for outcome in result.outcomes
    )


def test_reachable_application_and_cli_capabilities_expose_no_financial_action() -> None:
    capability_names = " ".join(APPLICATION_USE_CASES).lower()
    for token in FORBIDDEN_CAPABILITY_TOKENS:
        assert token not in capability_names

    app = build_app()
    command_names = {command.name for command in app.registered_commands}
    group_names = {group.name for group in app.registered_groups}
    assert command_names == {
        "analyze",
        "canonicalize",
        "db-backup",
        "db-health",
        "db-restore",
        "health",
        "ingest",
    }
    assert group_names == {
        "canonicalization",
        "compare",
        "demo",
        "evidence",
        "exceptions",
        "ingestion",
        "matching",
    }
    for token in FORBIDDEN_CAPABILITY_TOKENS:
        assert all(token not in name for name in command_names | group_names)


def test_missing_rule_version_is_reported_as_creation_failure(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls: list[object] = []

    class _Repository:
        def create_run(self, **kwargs: object) -> MatchingRunRecord:
            calls.append(kwargs)
            raise MatchingRunStateError("rule configuration version not found: None")

    monkeypatch.setattr(
        create_matching_run_module,
        "MatchingRepository",
        lambda _factory: _Repository(),
    )
    request = CreateMatchingRunRequest(
        snapshot_id=uuid.uuid4(),
        ingestion_run_id=uuid.uuid4(),
        canonicalization_run_id=uuid.uuid4(),
        rule_version_id=None,  # type: ignore[arg-type]
        boundaries=(ReconciliationBoundary.ORDERS_TO_PAYMENTS,),
    )

    with pytest.raises(MatchingRunCreationError) as excinfo:
        CreateMatchingRunUseCase(session_factory=object()).execute(request)  # type: ignore[arg-type]

    assert "rule configuration version not found" in str(excinfo.value)
    assert calls
    assert calls[0]["rule_version_id"] is None  # type: ignore[index]


def _unit(
    run_id: uuid.UUID,
    recorded_at: datetime,
    *,
    eligibility_basis: str,
) -> ComparisonUnitRead:
    return ComparisonUnitRead(
        comparison_unit_id=uuid.uuid4(),
        matching_run_id=run_id,
        boundary=ReconciliationBoundary.ORDERS_TO_PAYMENTS,
        composition=RelationshipComposition.ONE_TO_ONE,
        eligibility=UnitEligibility.ELIGIBLE,
        eligibility_basis=eligibility_basis,
        recorded_at=recorded_at,
        members=(),
    )


def _outcome(
    run_id: uuid.UUID,
    unit_id: uuid.UUID,
    recorded_at: datetime,
    *,
    disposition: BoundaryDisposition,
    provenance: ProvenanceSource,
) -> BoundaryOutcomeRead:
    return BoundaryOutcomeRead(
        boundary_outcome_id=uuid.uuid4(),
        matching_run_id=run_id,
        comparison_unit_id=unit_id,
        boundary=ReconciliationBoundary.ORDERS_TO_PAYMENTS,
        disposition=disposition,
        disposition_provenance=provenance,
        reason_code=(
            "exact_key_and_amount_confirmed"
            if provenance is ProvenanceSource.ENGINE_EVALUATED
            else "caller_declared"
        ),
        unresolved_marker=None,
        recorded_at=recorded_at,
    )


def _run_result(
    *,
    units: tuple[ComparisonUnitRead, ...],
    outcomes: tuple[BoundaryOutcomeRead, ...],
    run_status: str = "PARTIALLY_COMPLETED",
) -> MatchingRunResult:
    recorded_at = units[0].recorded_at if units else datetime(2026, 4, 1, tzinfo=UTC)
    run_id = units[0].matching_run_id if units else uuid.uuid4()
    return MatchingRunResult(
        matching_run_id=run_id,
        snapshot_id=uuid.uuid4(),
        ingestion_run_id=uuid.uuid4(),
        canonicalization_run_id=uuid.uuid4(),
        rule_version_id=uuid.uuid4(),
        rule_version_label="matching-rules-1",
        declared_boundaries=(ReconciliationBoundary.ORDERS_TO_PAYMENTS,),
        run_status=run_status,
        started_at=recorded_at,
        finalized_at=recorded_at,
        limitation_context=None,
        units=units,
        outcomes=outcomes,
        financial_conditions=(),
        technical_conditions=(),
        stage_outcomes=(),
        exceptions=(),
    )


def test_engine_evaluated_confirmed_matches_are_counted() -> None:
    recorded_at = datetime(2026, 4, 1, tzinfo=UTC)
    run_id = uuid.uuid4()
    first = _unit(run_id, recorded_at, eligibility_basis="exact_key_present")
    second = _unit(run_id, recorded_at, eligibility_basis="exact_key_present")
    result = _run_result(
        units=(first, second),
        outcomes=(
            _outcome(
                run_id,
                first.comparison_unit_id,
                recorded_at,
                disposition=BoundaryDisposition.CONFIRMED_MATCH,
                provenance=ProvenanceSource.ENGINE_EVALUATED,
            ),
            _outcome(
                run_id,
                second.comparison_unit_id,
                recorded_at,
                disposition=BoundaryDisposition.CONFIRMED_MATCH,
                provenance=ProvenanceSource.ENGINE_EVALUATED,
            ),
        ),
        run_status="COMPLETED",
    )

    assert result.engine_evaluated_outcome_count == 2
    assert result.caller_declared_outcome_count == 0
    assert result.confirmed_match_count == 2
    assert result.disposition_counts_by_boundary_provenance() == {
        ReconciliationBoundary.ORDERS_TO_PAYMENTS.value: {
            ProvenanceSource.ENGINE_EVALUATED.value: {"Confirmed Match": 2}
        }
    }


def test_caller_declared_confirmed_matches_are_excluded_from_confirmed_match_count() -> None:
    recorded_at = datetime(2026, 4, 1, tzinfo=UTC)
    run_id = uuid.uuid4()
    declared = _unit(run_id, recorded_at, eligibility_basis="caller_declared")
    result = _run_result(
        units=(declared,),
        outcomes=(
            _outcome(
                run_id,
                declared.comparison_unit_id,
                recorded_at,
                disposition=BoundaryDisposition.CONFIRMED_MATCH,
                provenance=ProvenanceSource.CALLER_DECLARED,
            ),
        ),
    )

    assert result.engine_evaluated_outcome_count == 0
    assert result.caller_declared_outcome_count == 1
    assert result.confirmed_match_count == 0
    assert result.disposition_counts_by_boundary_provenance() == {
        ReconciliationBoundary.ORDERS_TO_PAYMENTS.value: {
            ProvenanceSource.CALLER_DECLARED.value: {"Confirmed Match": 1}
        }
    }


def test_caller_declared_confirmed_match_is_excluded_from_confirmed_match_count() -> None:
    recorded_at = datetime(2026, 4, 1, tzinfo=UTC)
    run_id = uuid.uuid4()
    engine_unit = _unit(run_id, recorded_at, eligibility_basis="exact_key_present")
    declared_unit = _unit(run_id, recorded_at, eligibility_basis="caller_declared")
    result = _run_result(
        units=(engine_unit, declared_unit),
        outcomes=(
            _outcome(
                run_id,
                engine_unit.comparison_unit_id,
                recorded_at,
                disposition=BoundaryDisposition.CONFIRMED_MATCH,
                provenance=ProvenanceSource.ENGINE_EVALUATED,
            ),
            _outcome(
                run_id,
                declared_unit.comparison_unit_id,
                recorded_at,
                disposition=BoundaryDisposition.CONFIRMED_MATCH,
                provenance=ProvenanceSource.CALLER_DECLARED,
            ),
        ),
    )

    assert result.engine_evaluated_outcome_count == 1
    assert result.caller_declared_outcome_count == 1
    provenance_counts = result.disposition_counts_by_boundary_provenance()
    engine_counts = provenance_counts[ReconciliationBoundary.ORDERS_TO_PAYMENTS.value][
        ProvenanceSource.ENGINE_EVALUATED.value
    ]
    declared_counts = provenance_counts[ReconciliationBoundary.ORDERS_TO_PAYMENTS.value][
        ProvenanceSource.CALLER_DECLARED.value
    ]
    assert engine_counts["Confirmed Match"] == 1
    assert declared_counts["Confirmed Match"] == 1
    assert result.confirmed_match_count == 1
    assert len(result.outcomes) == 2
    assert result.run_status == "PARTIALLY_COMPLETED"


def test_zero_engine_evaluated_confirmed_matches_remain_zero_with_other_outcomes() -> None:
    recorded_at = datetime(2026, 4, 1, tzinfo=UTC)
    run_id = uuid.uuid4()
    unmatched = _unit(run_id, recorded_at, eligibility_basis="exact_key_present")
    declared = _unit(run_id, recorded_at, eligibility_basis="caller_declared")
    result = _run_result(
        units=(unmatched, declared),
        outcomes=(
            _outcome(
                run_id,
                unmatched.comparison_unit_id,
                recorded_at,
                disposition=BoundaryDisposition.UNMATCHED_EXCEPTION,
                provenance=ProvenanceSource.ENGINE_EVALUATED,
            ),
            _outcome(
                run_id,
                declared.comparison_unit_id,
                recorded_at,
                disposition=BoundaryDisposition.CONFIRMED_MATCH,
                provenance=ProvenanceSource.CALLER_DECLARED,
            ),
        ),
    )

    assert result.engine_evaluated_outcome_count == 1
    assert result.caller_declared_outcome_count == 1
    assert result.confirmed_match_count == 0
    provenance_counts = result.disposition_counts_by_boundary_provenance()
    engine_counts = provenance_counts[ReconciliationBoundary.ORDERS_TO_PAYMENTS.value][
        ProvenanceSource.ENGINE_EVALUATED.value
    ]
    declared_counts = provenance_counts[ReconciliationBoundary.ORDERS_TO_PAYMENTS.value][
        ProvenanceSource.CALLER_DECLARED.value
    ]
    assert engine_counts["Unmatched / Exception"] == 1
    assert declared_counts["Confirmed Match"] == 1
