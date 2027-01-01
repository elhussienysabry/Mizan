"""PostgreSQL end-to-end integration tests for the complete MIZAN workflow.

These tests use the real ingestion, canonicalization, matching, discrepancy
analysis, exception, technical processing, and run-comparison use cases over
real persisted synthetic CSV inputs in the isolated test database. They never
touch the configured development database.
"""

from __future__ import annotations

import csv
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import func, select
from sqlalchemy.orm import Session, sessionmaker

from mizan.application.use_cases import (
    AnalyzeFinancialDiscrepanciesRequest,
    AnalyzeFinancialDiscrepanciesUseCase,
    CanonicalizationExecutionResult,
    CanonicalizeIngestionRunRequest,
    CanonicalizeIngestionRunUseCase,
    CreateFinancialExceptionRequest,
    CreateFinancialExceptionUseCase,
    FinalizeMatchingRunRequest,
    FinalizeMatchingRunUseCase,
    GetFinancialExceptionRequest,
    GetFinancialExceptionUseCase,
    GetMatchingRunResultRequest,
    GetMatchingRunResultUseCase,
    GetRunComparisonRequest,
    GetRunComparisonUseCase,
    IngestDirectoryRequest,
    IngestDirectoryUseCase,
    IngestionExecutionResult,
    ListFinancialExceptionsRequest,
    ListFinancialExceptionsUseCase,
    ListStageOutcomesRequest,
    ListStageOutcomesUseCase,
    ListTechnicalConditionsRequest,
    ListTechnicalConditionsUseCase,
    MatchingRuleScope,
    MatchingRuleScopeSourceFile,
    MatchingRuleVersionRegistrationError,
    MatchingRunFinalizationError,
    MatchingRunResult,
    MatchingRunResultQueryError,
    RecordComparisonContextRequest,
    RecordComparisonContextUseCase,
    RecordStageOutcomeRequest,
    RecordStageOutcomeUseCase,
    RecordTechnicalConditionRequest,
    RecordTechnicalConditionUseCase,
    RegisterMatchingRuleVersionRequest,
    RegisterMatchingRuleVersionUseCase,
    RequestRunComparisonRequest,
    RequestRunComparisonUseCase,
    register_matching_rule_version,
)
from mizan.application.use_cases.execute_matching_run import (
    ExecuteMatchingRunRequest,
    ExecuteMatchingRunUseCase,
    MatchingRunExecutionError,
)
from mizan.application.use_cases.start_matching_run import (
    StartMatchingRunRequest,
    StartMatchingRunUseCase,
)
from mizan.domain.comparison.contracts import (
    AnchorReferenceCategory,
    BoundaryEvaluationStatus,
    BoundaryIdentityDeclaration,
    ComparabilityState,
    CompletionState,
    ConditionComparisonStatus,
    IdentityDefinition,
    InconsistencyStatus,
    OutcomeClassification,
)
from mizan.domain.discrepancy.contracts import (
    AmountAvailability,
    FinancialAmountRole,
    FinancialConditionCategory,
)
from mizan.domain.matching.contracts import (
    MemberSide,
    ProvenanceSource,
    ReconciliationBoundary,
)
from mizan.domain.matching.engine import (
    REASON_AMBIGUOUS,
    REASON_AMOUNT_OUTSIDE_TOLERANCE,
    REASON_CONFIRMED,
    REASON_NO_COUNTERPART,
)
from mizan.domain.technical_processing.contracts import (
    ProcessingOutcome,
    StageName,
    TechnicalScopeKind,
)
from mizan.infrastructure.database.engine import build_session_factory
from mizan.infrastructure.database.models.canonical import (
    CanonicalBankTransaction,
    CanonicalOrder,
    CanonicalPaymentEvent,
    CanonicalRecord,
    CanonicalSettlementBatch,
    CanonicalSettlementLine,
)
from mizan.infrastructure.database.models.ingestion import TechnicalCondition
from mizan.infrastructure.database.repositories.ingestion import (
    IngestionRepository,
    PreservedSnapshot,
    PreservedSourceFile,
    ValidationResultRecord,
)
from mizan.infrastructure.database.settings import DatabaseSettings
from mizan.infrastructure.ingestion.codes import CODE_AMOUNT_INVALID
from mizan.infrastructure.ingestion.schemas import (
    BANK_TRANSACTIONS,
    GATEWAY_SETTLEMENT_LINES,
    GATEWAY_SETTLEMENTS,
    ORDERS,
    PAYMENTS,
    SOURCE_SCHEMAS,
)

pytestmark = pytest.mark.integration

PROJECT_ROOT = Path(__file__).resolve().parents[2]
ALEMBIC_INI = PROJECT_ROOT / "alembic.ini"
NOW = datetime(2026, 3, 1, 12, 0, tzinfo=UTC)

ORDERS_BOUNDARY = ReconciliationBoundary.ORDERS_TO_PAYMENTS
PAYMENTS_BOUNDARY = ReconciliationBoundary.PAYMENTS_TO_GATEWAY_SETTLEMENTS
BOUNDARIES = (ORDERS_BOUNDARY, PAYMENTS_BOUNDARY)
RULE_LABEL = "matching-rules-e2e-v1"
PERIOD_CONTEXT = {"declared_period": "2026-01"}

TRUNCATE_TABLES = (
    "run_stage_outcome",
    "technical_processing_condition",
    "run_comparison_item",
    "run_comparison_uncompared_group",
    "run_comparison_condition",
    "run_comparison_technical_condition",
    "run_comparison",
    "matching_run_identity_boundary_declaration",
    "matching_run_identity_definition",
    "matching_run_boundary_evaluation",
    "financial_condition_amount",
    "financial_discrepancy_condition",
    "financial_exception_history_event",
    "financial_exception",
    "evidence_marker",
    "evidence_reference",
    "reference_target",
    "evidence_packet",
    "candidate_set_member",
    "candidate_set",
    "match_group_member",
    "match_group",
    "boundary_outcome",
    "comparison_unit_member",
    "comparison_unit",
    "matching_run",
    "transformation_outcome",
    "canonical_bank_transaction",
    "canonical_settlement_line",
    "canonical_settlement_batch",
    "canonical_payment_event",
    "canonical_order",
    "canonical_record",
    "canonicalization_run",
    "mapping_configuration_version",
    "technical_condition",
    "validation_result",
    "raw_source_record",
    "source_file",
    "processing_run",
    "rule_configuration_version",
    "input_snapshot",
)


class _Clock:
    """Deterministic increasing UTC clock for end-to-end timestamps."""

    def __init__(self, start: datetime = NOW) -> None:
        self._current = start

    def __call__(self) -> datetime:
        value = self._current
        self._current += timedelta(seconds=1)
        return value


@dataclass(frozen=True)
class _PipelineRun:
    rule_version_id: uuid.UUID
    snapshot_id: uuid.UUID
    ingestion_run_id: uuid.UUID
    canonicalization_run_id: uuid.UUID
    matching_run_id: uuid.UUID
    ingestion: IngestionExecutionResult
    canonicalization: CanonicalizationExecutionResult
    rule_reused: bool
    run_status: str


@dataclass(frozen=True)
class SemanticRecord:
    source_record_id: uuid.UUID
    ingestion_validation_result_id: uuid.UUID
    canonical_record_type: str


@dataclass(frozen=True)
class _Lineage:
    snapshot: PreservedSnapshot
    files: dict[str, PreservedSourceFile]
    raw_to_file: dict[uuid.UUID, uuid.UUID]
    validation_by_raw: dict[uuid.UUID, ValidationResultRecord]
    root_by_id: dict[uuid.UUID, SemanticRecord]
    labels: dict[uuid.UUID, str]


@pytest.fixture(scope="module")
def migrated_engine(engine, prepared_database: DatabaseSettings):
    config = Config(str(ALEMBIC_INI))
    config.attributes["database_url"] = prepared_database.sqlalchemy_url()
    command.upgrade(config, "head")
    return engine


@pytest.fixture
def session_factory(migrated_engine, truncate_test_tables) -> sessionmaker[Session]:
    with migrated_engine.begin() as connection:
        truncate_test_tables(connection, TRUNCATE_TABLES)
    return build_session_factory(migrated_engine)


def _order_row(
    order_id: str,
    reference: str,
    *,
    status: str = "confirmed",
    amount: str = "100.00",
    created_at: str = "2026-01-05T10:00:00Z",
) -> dict[str, str]:
    return {
        "order_id": order_id,
        "order_reference": reference,
        "order_created_at": created_at,
        "order_status": status,
        "order_amount": amount,
        "currency": "EGP",
    }


def _payment_row(
    payment_id: str,
    gateway_reference: str,
    merchant_order_reference: str,
    *,
    event_type: str = "capture",
    event_status: str = "captured",
    amount: str = "100.00",
    timestamp: str = "2026-01-05T10:05:00Z",
) -> dict[str, str]:
    return {
        "payment_id": payment_id,
        "event_type": event_type,
        "event_status": event_status,
        "event_amount": amount,
        "currency": "EGP",
        "gateway_reference": gateway_reference,
        "event_timestamp": timestamp,
        "merchant_order_reference": merchant_order_reference,
    }


def _batch_row(
    batch_id: str = "B1",
    *,
    gross: str = "300.00",
    net: str = "300.00",
    fee: str = "0.00",
    adjustment: str = "0.00",
    residual: str = "0.00",
    line_detail_available: str = "true",
) -> dict[str, str]:
    return {
        "settlement_batch_id": batch_id,
        "settlement_date": "2026-01-06",
        "gross_amount": gross,
        "documented_fee_amount": fee,
        "documented_adjustment_amount": adjustment,
        "unexplained_residual_amount": residual,
        "net_payout": net,
        "currency": "EGP",
        "line_detail_available": line_detail_available,
    }


def _line_row(
    line_id: str,
    gateway_reference: str,
    *,
    batch_id: str = "B1",
    amount: str = "100.00",
    line_type: str = "capture",
) -> dict[str, str]:
    return {
        "settlement_line_id": line_id,
        "settlement_batch_id": batch_id,
        "gateway_reference": gateway_reference,
        "line_type": line_type,
        "line_amount": amount,
        "currency": "EGP",
    }


def _bank_row(
    bank_id: str = "BNK-1",
    *,
    amount: str = "300.00",
) -> dict[str, str]:
    return {
        "bank_transaction_id": bank_id,
        "account_reference": "ACC-1",
        "posted_amount": amount,
        "currency": "EGP",
        "direction": "credit",
        "posting_date": "2026-01-07",
        "value_date": "2026-01-07",
        "bank_reference": "BNKREF-1",
        "narrative": "SETTLEMENT B1",
    }


def _write_directory(
    root: Path,
    rows_by_file: dict[str, list[dict[str, str]]],
) -> Path:
    root.mkdir(parents=True, exist_ok=True)
    for schema in SOURCE_SCHEMAS:
        rows = rows_by_file.get(schema.file_name, [])
        with (root / schema.file_name).open("w", encoding="utf-8", newline="") as handle:
            writer = csv.writer(handle, lineterminator="\n")
            writer.writerow(schema.column_names)
            for row in rows:
                writer.writerow([row.get(field.name, "") for field in schema.fields])
    return root


def _scope_declarations() -> tuple[MatchingRuleScope, ...]:
    return (
        MatchingRuleScope(
            scope_id="scope-a",
            gateway_id="gateway-a",
            bank_account_reference="bank-account-a",
            source_files=(
                MatchingRuleScopeSourceFile(
                    supplied_file_name=ORDERS.file_name,
                    source_category=ORDERS.source_category.value,
                ),
                MatchingRuleScopeSourceFile(
                    supplied_file_name=PAYMENTS.file_name,
                    source_category=PAYMENTS.source_category.value,
                ),
                MatchingRuleScopeSourceFile(
                    supplied_file_name=GATEWAY_SETTLEMENTS.file_name,
                    source_category=GATEWAY_SETTLEMENTS.source_category.value,
                ),
                MatchingRuleScopeSourceFile(
                    supplied_file_name=GATEWAY_SETTLEMENT_LINES.file_name,
                    source_category=GATEWAY_SETTLEMENT_LINES.source_category.value,
                ),
            ),
        ),
    )


def _run_pipeline(
    session_factory: sessionmaker[Session],
    clock: _Clock,
    source_directory: Path,
    *,
    snapshot_reference: str,
    period_context: dict[str, object] | None = PERIOD_CONTEXT,
) -> _PipelineRun:
    rule = register_matching_rule_version(
        RegisterMatchingRuleVersionRequest(
            version_label=RULE_LABEL,
            scopes=_scope_declarations(),
        ),
        session_factory=session_factory,
        clock=clock,
    )
    ingestion = IngestDirectoryUseCase(
        session_factory=session_factory,
        clock=clock,
    ).execute(
        IngestDirectoryRequest(
            source_directory=source_directory,
            snapshot_reference=snapshot_reference,
            period_context=period_context,
        )
    )
    canonicalization = CanonicalizeIngestionRunUseCase(
        session_factory=session_factory,
        clock=clock,
    ).execute(CanonicalizeIngestionRunRequest(ingestion_run_id=ingestion.run_id))
    started = StartMatchingRunUseCase(
        session_factory=session_factory,
        clock=clock,
    ).execute(
        StartMatchingRunRequest(
            snapshot_id=ingestion.snapshot_id,
            ingestion_run_id=ingestion.run_id,
            canonicalization_run_id=canonicalization.canonicalization_run_id,
            rule_version_id=rule.rule_version_id,
            boundaries=BOUNDARIES,
        )
    )
    execution = ExecuteMatchingRunUseCase(
        session_factory=session_factory,
        clock=clock,
    ).execute(ExecuteMatchingRunRequest(matching_run_id=started.matching_run_id))
    return _PipelineRun(
        rule_version_id=rule.rule_version_id,
        snapshot_id=ingestion.snapshot_id,
        ingestion_run_id=ingestion.run_id,
        canonicalization_run_id=canonicalization.canonicalization_run_id,
        matching_run_id=started.matching_run_id,
        ingestion=ingestion,
        canonicalization=canonicalization,
        rule_reused=rule.reused_existing,
        run_status=execution.run_status,
    )


def _run_result(
    session_factory: sessionmaker[Session],
    matching_run_id: uuid.UUID,
) -> MatchingRunResult:
    return GetMatchingRunResultUseCase(session_factory=session_factory).execute(
        GetMatchingRunResultRequest(matching_run_id=matching_run_id)
    )


def _lineage(session_factory: sessionmaker[Session], pipeline: _PipelineRun) -> _Lineage:
    repository = IngestionRepository(session_factory)
    snapshot = repository.get_snapshot(pipeline.snapshot_id)
    assert snapshot is not None
    files = {source_file.supplied_file_name: source_file for source_file in snapshot.files}
    raw_to_file = {
        record.record_id: source_file.file_id
        for source_file in snapshot.files
        for record in source_file.records
    }
    validation_by_raw = {
        validation.raw_record_id: validation
        for validation in repository.list_validation_results(pipeline.ingestion_run_id)
        if validation.raw_record_id is not None
    }
    with session_factory() as session:
        roots = list(
            session.scalars(
                select(CanonicalRecord).where(
                    CanonicalRecord.canonicalization_run_id == pipeline.canonicalization_run_id
                )
            ).all()
        )
        record_ids = tuple(root.canonical_record_id for root in roots)
        root_by_id = {
            root.canonical_record_id: SemanticRecord(
                source_record_id=root.source_record_id,
                ingestion_validation_result_id=root.ingestion_validation_result_id,
                canonical_record_type=root.canonical_record_type,
            )
            for root in roots
        }
        labels: dict[uuid.UUID, str] = {}
        for row in session.scalars(
            select(CanonicalOrder).where(CanonicalOrder.canonical_record_id.in_(record_ids))
        ).all():
            labels[row.canonical_record_id] = f"O:{row.order_id}"
        for row in session.scalars(
            select(CanonicalPaymentEvent).where(
                CanonicalPaymentEvent.canonical_record_id.in_(record_ids)
            )
        ).all():
            labels[row.canonical_record_id] = f"P:{row.payment_id}"
        for row in session.scalars(
            select(CanonicalSettlementBatch).where(
                CanonicalSettlementBatch.canonical_record_id.in_(record_ids)
            )
        ).all():
            labels[row.canonical_record_id] = f"B:{row.settlement_batch_id}"
        for row in session.scalars(
            select(CanonicalSettlementLine).where(
                CanonicalSettlementLine.canonical_record_id.in_(record_ids)
            )
        ).all():
            labels[row.canonical_record_id] = f"L:{row.settlement_line_id}"
        for row in session.scalars(
            select(CanonicalBankTransaction).where(
                CanonicalBankTransaction.canonical_record_id.in_(record_ids)
            )
        ).all():
            labels[row.canonical_record_id] = f"K:{row.bank_transaction_id}"
    return _Lineage(
        snapshot=snapshot,
        files=files,
        raw_to_file=raw_to_file,
        validation_by_raw=validation_by_raw,
        root_by_id=root_by_id,
        labels=labels,
    )


def _units_and_outcomes(
    result: MatchingRunResult,
    labels: dict[uuid.UUID, str],
) -> tuple[dict[tuple[str, frozenset[str], str], object], dict[uuid.UUID, object]]:
    units: dict[tuple[str, frozenset[str], str], object] = {}
    for unit in result.units:
        key = (
            unit.boundary.value,
            frozenset(labels[member.canonical_record_id] for member in unit.members),
            unit.eligibility.value,
        )
        units[key] = unit
    outcomes_by_unit = {outcome.comparison_unit_id: outcome for outcome in result.outcomes}
    return units, outcomes_by_unit


def test_full_successful_reconciliation_flow_is_coherent(
    tmp_path: Path,
    session_factory: sessionmaker[Session],
) -> None:
    orders = [
        _order_row("O1", "REF-1", amount="100.00"),
        _order_row("O2", "REF-2", status="fulfilled", amount="200.00"),
    ]
    payments = [
        _payment_row("P1", "GW-1", "REF-1", amount="100.00"),
        _payment_row("P2", "GW-2", "REF-2", amount="200.00"),
    ]
    lines = [
        _line_row("L1", "GW-1", amount="100.00"),
        _line_row("L2", "GW-2", amount="200.00"),
    ]
    source_dir = _write_directory(
        tmp_path / "success",
        {
            ORDERS.file_name: orders,
            PAYMENTS.file_name: payments,
            GATEWAY_SETTLEMENTS.file_name: [_batch_row(gross="300.00", net="300.00")],
            GATEWAY_SETTLEMENT_LINES.file_name: lines,
            BANK_TRANSACTIONS.file_name: [_bank_row(amount="300.00")],
        },
    )
    file_hashes_before = {
        path.name: path.read_bytes() for path in sorted(source_dir.iterdir()) if path.is_file()
    }
    clock = _Clock()
    pipeline = _run_pipeline(
        session_factory,
        clock,
        source_dir,
        snapshot_reference="e2e-success",
    )
    lineage = _lineage(session_factory, pipeline)

    assert pipeline.rule_reused is False
    assert pipeline.ingestion.finalized is True
    assert pipeline.ingestion.files_discovered == 5
    assert pipeline.ingestion.files_passed == 5
    assert pipeline.ingestion.raw_records_preserved == 8
    assert pipeline.ingestion.valid_records == 8
    assert pipeline.ingestion.invalid_records == 0
    assert pipeline.canonicalization.run_status == "COMPLETED"
    assert pipeline.canonicalization.eligible_records == 8
    assert pipeline.canonicalization.successful_records == 8
    assert pipeline.canonicalization.failed_records == 0
    assert pipeline.canonicalization.canonical_records == 8
    assert pipeline.run_status == "COMPLETED"

    result = _run_result(session_factory, pipeline.matching_run_id)
    assert result.run_status == "COMPLETED"
    assert result.declared_boundaries == BOUNDARIES
    assert len(result.units) == 4
    assert len(result.outcomes) == 4
    assert len(result.financial_conditions) == 0
    assert len(result.technical_conditions) == 0
    assert len(result.exceptions) == 0
    assert result.engine_evaluated_outcome_count == 4
    assert result.caller_declared_outcome_count == 0
    assert result.confirmed_match_count == 4
    assert all(
        outcome.disposition.value == "Confirmed Match"
        and outcome.disposition_provenance is ProvenanceSource.ENGINE_EVALUATED
        and outcome.reason_code == REASON_CONFIRMED
        and outcome.evidence_packet_id is not None
        for outcome in result.outcomes
    )
    assert result.unit_counts_by_boundary_eligibility() == {
        ORDERS_BOUNDARY.value: {"Eligible": 2},
        PAYMENTS_BOUNDARY.value: {"Eligible": 2},
    }
    assert result.disposition_counts_by_boundary_provenance() == {
        ORDERS_BOUNDARY.value: {"engine_evaluated": {"Confirmed Match": 2}},
        PAYMENTS_BOUNDARY.value: {"engine_evaluated": {"Confirmed Match": 2}},
    }

    # Lineage: every canonical record traces to one raw record and validation result.
    assert len(lineage.root_by_id) == 8
    for root in lineage.root_by_id.values():
        assert root.source_record_id in lineage.raw_to_file
        validation = lineage.validation_by_raw.get(root.source_record_id)
        assert validation is not None
        assert root.ingestion_validation_result_id == validation.result_id
    assert {root.source_record_id for root in lineage.root_by_id.values()} == set(
        lineage.validation_by_raw
    )

    # Discrepancy analysis returns no condition, stays idempotent, and writes nothing new.
    analysis = AnalyzeFinancialDiscrepanciesUseCase(
        session_factory=session_factory,
        clock=clock,
    ).execute(AnalyzeFinancialDiscrepanciesRequest(matching_run_id=pipeline.matching_run_id))
    assert analysis.conditions == ()
    assert analysis.reused_existing is False
    repeated_analysis = AnalyzeFinancialDiscrepanciesUseCase(
        session_factory=session_factory,
        clock=clock,
    ).execute(AnalyzeFinancialDiscrepanciesRequest(matching_run_id=pipeline.matching_run_id))
    assert repeated_analysis.conditions == ()

    # Record one processed stage outcome per workflow stage after the run exists.
    canonical_order = next(
        record_id
        for record_id, root in lineage.root_by_id.items()
        if root.canonical_record_type == "CanonicalOrder"
    )
    first_unit = result.units[0].comparison_unit_id
    stage_outcomes = (
        (
            StageName.INGESTION_AND_VALIDATION,
            TechnicalScopeKind.SOURCE_FILE,
            lineage.files[ORDERS.file_name].file_id,
        ),
        (
            StageName.CANONICAL_PROCESSING,
            TechnicalScopeKind.CANONICAL_RECORD,
            canonical_order,
        ),
        (
            StageName.COMPARISON_UNIT_PREPARATION,
            TechnicalScopeKind.COMPARISON_UNIT,
            first_unit,
        ),
        (
            StageName.MATCHING_EVALUATION,
            TechnicalScopeKind.COMPARISON_UNIT,
            first_unit,
        ),
        (
            StageName.RUN_COMPLETION,
            TechnicalScopeKind.RECONCILIATION_RUN,
            pipeline.matching_run_id,
        ),
    )
    for stage_name, scope_kind, subject_id in stage_outcomes:
        recorded = RecordStageOutcomeUseCase(
            session_factory=session_factory,
            clock=clock,
        ).execute(
            RecordStageOutcomeRequest(
                matching_run_id=pipeline.matching_run_id,
                stage_name=stage_name,
                subject_kind=scope_kind,
                subject_id=subject_id,
                processing_outcome=ProcessingOutcome.PROCESSED,
            )
        )
        assert recorded.reused_existing is False

    updated = _run_result(session_factory, pipeline.matching_run_id)
    assert len(updated.stage_outcomes) == 5
    assert {outcome.stage_name for outcome in updated.stage_outcomes} == {
        stage_name for stage_name, _scope, _subject in stage_outcomes
    }
    assert updated.technical_conditions == ()
    assert updated.financial_conditions == ()
    assert len(updated.outcomes) == 4
    assert len(updated.units) == 4

    # Missing run gives a clear not_found error without writing anything.
    with pytest.raises(MatchingRunResultQueryError) as missing:
        _run_result(session_factory, uuid.uuid4())
    assert missing.value.stage == "not_found"

    # Outputs are separate dimensions; source files remain unchanged.
    assert file_hashes_before == {
        path.name: path.read_bytes() for path in sorted(source_dir.iterdir()) if path.is_file()
    }


def _mixed_rows() -> dict[str, list[dict[str, str]]]:
    orders = [
        _order_row("O1", "REF-1", amount="100.00"),
        _order_row("O2", "REF-2", amount="200.00"),
        _order_row("O3", "REF-3", amount="300.00"),
        _order_row("O4", "REF-4", amount="400.00"),
        _order_row("O5", "REF-5", status="cancelled", amount="500.00"),
        {
            "order_id": "O-BAD",
            "order_reference": "REF-BAD",
            "order_created_at": "2026-01-05T10:00:00Z",
            "order_status": "confirmed",
            "order_amount": "12O.50",
            "currency": "EGP",
        },
    ]
    payments = [
        _payment_row("P1", "GW-1", "REF-1", amount="100.00"),
        _payment_row("P3a", "GW-3A", "REF-3", amount="300.00"),
        _payment_row("P3b", "GW-3B", "REF-3", amount="300.00"),
        _payment_row("P4", "GW-4", "REF-4", amount="350.00"),
        _payment_row("P-U", "GW-U", "[UNAVAILABLE]", amount="90.00"),
    ]
    lines = [
        _line_row("L1", "GW-1", amount="100.00"),
        _line_row("L3a", "GW-3A", amount="300.00"),
        _line_row("L3b", "GW-3B", amount="300.00"),
        _line_row("L4", "GW-4", amount="350.00"),
        _line_row("L-U", "GW-U", amount="90.00"),
        _line_row("L-EXTRA", "GW-EXTRA", amount="80.00"),
    ]
    return {
        ORDERS.file_name: orders,
        PAYMENTS.file_name: payments,
        GATEWAY_SETTLEMENTS.file_name: [
            _batch_row(gross="1220.00", net="1220.00"),
        ],
        GATEWAY_SETTLEMENT_LINES.file_name: lines,
        BANK_TRANSACTIONS.file_name: [_bank_row(amount="1220.00")],
    }


def _expected_mixed_units() -> dict[tuple[str, frozenset[str], str], tuple[str | None, str | None]]:
    op = ORDERS_BOUNDARY.value
    ps = PAYMENTS_BOUNDARY.value
    return {
        (op, frozenset({"O:O1", "P:P1"}), "Eligible"): (
            "Confirmed Match",
            REASON_CONFIRMED,
        ),
        (op, frozenset({"O:O2"}), "Eligible"): (
            "Unmatched / Exception",
            REASON_NO_COUNTERPART,
        ),
        (op, frozenset({"O:O3", "P:P3a", "P:P3b"}), "Eligible"): (
            "Ambiguous Candidate",
            REASON_AMBIGUOUS,
        ),
        (op, frozenset({"O:O4", "P:P4"}), "Eligible"): (
            "Unmatched / Exception",
            REASON_AMOUNT_OUTSIDE_TOLERANCE,
        ),
        (op, frozenset({"O:O5"}), "Ineligible"): (None, None),
        (op, frozenset({"P:P-U"}), "Undetermined"): (None, None),
        (ps, frozenset({"P:P1", "L:L1"}), "Eligible"): (
            "Confirmed Match",
            REASON_CONFIRMED,
        ),
        (ps, frozenset({"P:P3a", "L:L3a"}), "Eligible"): (
            "Confirmed Match",
            REASON_CONFIRMED,
        ),
        (ps, frozenset({"P:P3b", "L:L3b"}), "Eligible"): (
            "Confirmed Match",
            REASON_CONFIRMED,
        ),
        (ps, frozenset({"P:P4", "L:L4"}), "Eligible"): (
            "Confirmed Match",
            REASON_CONFIRMED,
        ),
        (ps, frozenset({"P:P-U", "L:L-U"}), "Eligible"): (
            "Confirmed Match",
            REASON_CONFIRMED,
        ),
        (ps, frozenset({"L:L-EXTRA"}), "Eligible"): (
            "Unmatched / Exception",
            REASON_NO_COUNTERPART,
        ),
    }


def test_mixed_scenario_covers_all_dispositions_conditions_and_exceptions(
    tmp_path: Path,
    session_factory: sessionmaker[Session],
) -> None:
    source_dir = _write_directory(tmp_path / "mixed", _mixed_rows())
    clock = _Clock()
    pipeline = _run_pipeline(
        session_factory,
        clock,
        source_dir,
        snapshot_reference="e2e-mixed",
    )
    lineage = _lineage(session_factory, pipeline)

    assert pipeline.ingestion.finalized is True
    assert pipeline.ingestion.valid_records == 18
    assert pipeline.ingestion.invalid_records == 1
    assert pipeline.ingestion.raw_records_preserved == 19
    assert pipeline.canonicalization.run_status == "COMPLETED"
    assert pipeline.canonicalization.eligible_records == 18
    assert pipeline.canonicalization.successful_records == 18
    assert pipeline.canonicalization.failed_records == 0
    assert pipeline.canonicalization.canonical_records == 18
    assert pipeline.run_status == "PARTIALLY_COMPLETED"

    result = _run_result(session_factory, pipeline.matching_run_id)
    units, outcomes_by_unit = _units_and_outcomes(result, lineage.labels)
    expected = _expected_mixed_units()
    assert set(units) == set(expected)
    for key, (disposition, reason) in expected.items():
        unit = units[key]
        outcome = outcomes_by_unit.get(unit.comparison_unit_id)
        if disposition is None:
            assert outcome is None
            continue
        assert outcome is not None
        assert outcome.disposition.value == disposition
        assert outcome.reason_code == reason
        assert outcome.disposition_provenance is ProvenanceSource.ENGINE_EVALUATED
    assert len(result.units) == 12
    assert len(result.outcomes) == 10
    assert result.unit_counts_by_boundary_eligibility() == {
        ORDERS_BOUNDARY.value: {"Eligible": 4, "Ineligible": 1, "Undetermined": 1},
        PAYMENTS_BOUNDARY.value: {"Eligible": 6},
    }
    assert result.disposition_counts_by_boundary_provenance() == {
        ORDERS_BOUNDARY.value: {
            "engine_evaluated": {
                "Ambiguous Candidate": 1,
                "Confirmed Match": 1,
                "Unmatched / Exception": 2,
            }
        },
        PAYMENTS_BOUNDARY.value: {
            "engine_evaluated": {
                "Confirmed Match": 5,
                "Unmatched / Exception": 1,
            }
        },
    }
    assert result.confirmed_match_count == 6
    assert len(result.boundary_outcomes) == 10
    assert len(result.units_for_boundary(ORDERS_BOUNDARY)) == 6
    assert len(result.outcomes_for_boundary(ORDERS_BOUNDARY)) == 4
    assert len(result.units_for_boundary(PAYMENTS_BOUNDARY)) == 6
    assert len(result.outcomes_for_boundary(PAYMENTS_BOUNDARY)) == 6
    assert result.member_side_by_boundary[ORDERS_BOUNDARY.value] == {
        MemberSide.FIRST_STAGE.value: "CanonicalOrder",
        MemberSide.SECOND_STAGE.value: "CanonicalPaymentEvent",
    }
    assert result.member_side_by_boundary[PAYMENTS_BOUNDARY.value] == {
        MemberSide.FIRST_STAGE.value: "CanonicalPaymentEvent",
        MemberSide.SECOND_STAGE.value: "CanonicalSettlementBatch, CanonicalSettlementLine",
    }

    # Invalid row is preserved but never canonicalized or given a boundary outcome.
    invalid_pairs = [
        raw_id
        for raw_id, validation in lineage.validation_by_raw.items()
        if validation.outcome == "invalid"
    ]
    assert len(invalid_pairs) == 1
    invalid_raw_id = invalid_pairs[0]
    assert invalid_raw_id in lineage.raw_to_file
    assert invalid_raw_id not in {root.source_record_id for root in lineage.root_by_id.values()}
    invalid_file = lineage.files[ORDERS.file_name]
    assert invalid_raw_id in {record.record_id for record in invalid_file.records}
    with session_factory() as session:
        assert (
            session.scalar(
                select(func.count())
                .select_from(CanonicalRecord)
                .where(CanonicalRecord.source_record_id == invalid_raw_id)
            )
            == 0
        )

    # Financial discrepancy analysis over engine-evaluated outcomes only.
    analysis = AnalyzeFinancialDiscrepanciesUseCase(
        session_factory=session_factory,
        clock=clock,
    ).execute(AnalyzeFinancialDiscrepanciesRequest(matching_run_id=pipeline.matching_run_id))
    assert analysis.reused_existing is False
    assert analysis.summary["conditions_total"] == 4
    assert analysis.summary["condition_categories"] == {
        "ambiguous_relationship_unresolved": 1,
        "amount_difference_observed": 1,
        "missing_counterpart_observed": 2,
    }
    conditions = {condition.category: [] for condition in analysis.conditions}
    for condition in analysis.conditions:
        conditions[condition.category].append(condition)
    amount_condition = conditions[FinancialConditionCategory.AMOUNT_DIFFERENCE][0]
    amount_by_role = {item.amount_role: item for item in amount_condition.amounts}
    assert amount_by_role[FinancialAmountRole.FIRST_STAGE_AMOUNT].amount_value == Decimal("400.00")
    assert amount_by_role[FinancialAmountRole.SECOND_STAGE_AMOUNT].amount_value == Decimal("350.00")
    assert amount_by_role[FinancialAmountRole.AMOUNT_DIFFERENCE].amount_value == Decimal("50.00")
    missing_present_amounts = sorted(
        next(
            item.amount_value
            for item in condition.amounts
            if item.amount_role is FinancialAmountRole.PRESENT_RECORD_AMOUNT
        )
        for condition in conditions[FinancialConditionCategory.MISSING_COUNTERPART]
    )
    assert missing_present_amounts == [Decimal("80.00"), Decimal("200.00")]
    for condition in conditions[FinancialConditionCategory.MISSING_COUNTERPART]:
        missing = next(
            item
            for item in condition.amounts
            if item.amount_role is FinancialAmountRole.MISSING_COUNTERPART_AMOUNT
        )
        assert missing.availability is AmountAvailability.MISSING
        assert missing.amount_value is None
    ambiguous_condition = conditions[FinancialConditionCategory.AMBIGUOUS_RELATIONSHIP][0]
    assert ambiguous_condition.amounts == ()
    assert ambiguous_condition.unresolved_marker is not None

    # Conditions link to real engine-evaluated outcomes and evidence packets.
    outcomes_by_id = {item.boundary_outcome_id: item for item in result.outcomes}
    for condition in analysis.conditions:
        linked = outcomes_by_id[condition.boundary_outcome_id]
        assert linked.disposition_provenance is ProvenanceSource.ENGINE_EVALUATED
        assert linked.evidence_packet_id is not None

    repeated = AnalyzeFinancialDiscrepanciesUseCase(
        session_factory=session_factory,
        clock=clock,
    ).execute(AnalyzeFinancialDiscrepanciesRequest(matching_run_id=pipeline.matching_run_id))
    assert repeated.reused_existing is True
    assert [item.condition_id for item in repeated.conditions] == [
        item.condition_id for item in analysis.conditions
    ]

    # Exception creation is idempotent and appends one immutable history event.
    missing_condition = conditions[FinancialConditionCategory.MISSING_COUNTERPART][0]
    first_exception = CreateFinancialExceptionUseCase(
        session_factory=session_factory,
        clock=clock,
    ).execute(
        CreateFinancialExceptionRequest(
            condition_id=amount_condition.condition_id,
            matching_run_id=pipeline.matching_run_id,
        )
    )
    assert first_exception.reused_existing is False
    assert first_exception.exception.condition_category is (
        FinancialConditionCategory.AMOUNT_DIFFERENCE
    )
    repeated_exception = CreateFinancialExceptionUseCase(
        session_factory=session_factory,
        clock=clock,
    ).execute(
        CreateFinancialExceptionRequest(
            condition_id=amount_condition.condition_id,
            matching_run_id=pipeline.matching_run_id,
        )
    )
    assert repeated_exception.reused_existing is True
    assert repeated_exception.exception == first_exception.exception
    second_exception = CreateFinancialExceptionUseCase(
        session_factory=session_factory,
        clock=clock,
    ).execute(
        CreateFinancialExceptionRequest(
            condition_id=missing_condition.condition_id,
            matching_run_id=pipeline.matching_run_id,
        )
    )
    assert second_exception.exception.exception_id != first_exception.exception.exception_id
    detail = GetFinancialExceptionUseCase(session_factory=session_factory).execute(
        GetFinancialExceptionRequest(exception_id=first_exception.exception.exception_id)
    )
    assert len(detail.history) == 1
    assert detail.history[0].event_kind.value == "created"
    assert detail.exception.boundary_outcome_id == amount_condition.boundary_outcome_id
    assert (
        detail.exception.evidence_packet_id
        == outcomes_by_id[amount_condition.boundary_outcome_id].evidence_packet_id
    )
    listed = ListFinancialExceptionsUseCase(session_factory=session_factory).execute(
        ListFinancialExceptionsRequest(matching_run_id=pipeline.matching_run_id)
    )
    assert len(listed.exceptions) == 2

    # Technical processing failure is explicit and separate from financial records.
    stage_rejected = RecordStageOutcomeUseCase(
        session_factory=session_factory,
        clock=clock,
    ).execute(
        RecordStageOutcomeRequest(
            matching_run_id=pipeline.matching_run_id,
            stage_name=StageName.INGESTION_AND_VALIDATION,
            subject_kind=TechnicalScopeKind.RAW_SOURCE_RECORD,
            subject_id=invalid_raw_id,
            processing_outcome=ProcessingOutcome.REJECTED,
            reason_code=CODE_AMOUNT_INVALID,
        )
    )
    assert stage_rejected.outcome.processing_outcome is ProcessingOutcome.REJECTED
    assert stage_rejected.reused_existing is False
    repeated_stage = RecordStageOutcomeUseCase(
        session_factory=session_factory,
        clock=clock,
    ).execute(
        RecordStageOutcomeRequest(
            matching_run_id=pipeline.matching_run_id,
            stage_name=StageName.INGESTION_AND_VALIDATION,
            subject_kind=TechnicalScopeKind.RAW_SOURCE_RECORD,
            subject_id=invalid_raw_id,
            processing_outcome=ProcessingOutcome.REJECTED,
            reason_code=CODE_AMOUNT_INVALID,
        )
    )
    assert repeated_stage.reused_existing is True
    technical_condition = RecordTechnicalConditionUseCase(
        session_factory=session_factory,
        clock=clock,
    ).execute(
        RecordTechnicalConditionRequest(
            matching_run_id=pipeline.matching_run_id,
            subject_kind=TechnicalScopeKind.RAW_SOURCE_RECORD,
            subject_id=invalid_raw_id,
            condition_code=CODE_AMOUNT_INVALID,
        )
    )
    assert technical_condition.reused_existing is False
    repeated_condition = RecordTechnicalConditionUseCase(
        session_factory=session_factory,
        clock=clock,
    ).execute(
        RecordTechnicalConditionRequest(
            matching_run_id=pipeline.matching_run_id,
            subject_kind=TechnicalScopeKind.RAW_SOURCE_RECORD,
            subject_id=invalid_raw_id,
            condition_code=CODE_AMOUNT_INVALID,
            condition_id=technical_condition.condition.condition_id,
        )
    )
    assert repeated_condition.reused_existing is True
    assert repeated_condition.condition == technical_condition.condition

    updated = _run_result(session_factory, pipeline.matching_run_id)
    assert updated.stage_outcomes == (stage_rejected.outcome,)
    assert updated.technical_conditions == (technical_condition.condition,)
    assert len(updated.financial_conditions) == 4
    assert {item.condition_id for item in updated.financial_conditions} == {
        item.condition_id for item in analysis.conditions
    }
    assert len(updated.outcomes) == 10
    assert len(updated.exceptions) == 2
    with session_factory() as session:
        ingestion_conditions = session.scalar(select(func.count()).select_from(TechnicalCondition))
    assert ingestion_conditions is not None and ingestion_conditions >= 1

    stored_stage = ListStageOutcomesUseCase(session_factory=session_factory).execute(
        ListStageOutcomesRequest(
            matching_run_id=pipeline.matching_run_id,
            stage_name=StageName.INGESTION_AND_VALIDATION,
        )
    )
    assert stored_stage.outcomes == (stage_rejected.outcome,)
    stored_conditions = ListTechnicalConditionsUseCase(session_factory=session_factory).execute(
        ListTechnicalConditionsRequest(
            matching_run_id=pipeline.matching_run_id,
            scope_kind=TechnicalScopeKind.RAW_SOURCE_RECORD,
        )
    )
    assert stored_conditions.conditions == (technical_condition.condition,)


def test_partial_processing_success_and_duplicate_execution_safety(
    tmp_path: Path,
    session_factory: sessionmaker[Session],
) -> None:
    rows = {
        ORDERS.file_name: [
            _order_row("O1", "REF-1", amount="100.00"),
            {
                "order_id": "O-BAD",
                "order_reference": "REF-BAD",
                "order_created_at": "2026-01-05T10:00:00Z",
                "order_status": "confirmed",
                "order_amount": "12O.50",
                "currency": "EGP",
            },
            _order_row("O2", "REF-2", amount="200.00"),
        ],
        PAYMENTS.file_name: [
            _payment_row("P1", "GW-1", "REF-1", amount="100.00"),
            _payment_row("P2", "GW-2", "REF-2", amount="200.00"),
        ],
        GATEWAY_SETTLEMENTS.file_name: [_batch_row(gross="300.00", net="300.00")],
        GATEWAY_SETTLEMENT_LINES.file_name: [
            _line_row("L1", "GW-1", amount="100.00"),
            _line_row("L2", "GW-2", amount="200.00"),
        ],
        BANK_TRANSACTIONS.file_name: [_bank_row(amount="300.00")],
    }
    source_dir = _write_directory(tmp_path / "partial", rows)
    file_hashes = {
        path.name: path.read_bytes() for path in sorted(source_dir.iterdir()) if path.is_file()
    }
    clock = _Clock()
    pipeline = _run_pipeline(
        session_factory,
        clock,
        source_dir,
        snapshot_reference="e2e-partial",
    )
    lineage = _lineage(session_factory, pipeline)

    assert pipeline.ingestion.invalid_records == 1
    assert pipeline.ingestion.valid_records == 8
    assert pipeline.canonicalization.run_status == "COMPLETED"
    assert pipeline.canonicalization.eligible_records == 8
    assert pipeline.canonicalization.failed_records == 0
    assert pipeline.run_status == "COMPLETED"
    result = _run_result(session_factory, pipeline.matching_run_id)
    assert len(result.units) == 4
    assert len(result.outcomes) == 4
    assert all(outcome.disposition.value == "Confirmed Match" for outcome in result.outcomes)
    assert result.confirmed_match_count == 4
    invalid_raw_id = next(
        raw_id
        for raw_id, validation in lineage.validation_by_raw.items()
        if validation.outcome == "invalid"
    )
    assert invalid_raw_id not in {root.source_record_id for root in lineage.root_by_id.values()}
    assert file_hashes == {
        path.name: path.read_bytes() for path in sorted(source_dir.iterdir()) if path.is_file()
    }

    # Re-executing or re-finalizing the same run fails clearly and keeps data intact.
    with pytest.raises(MatchingRunExecutionError) as duplicate_execution:
        ExecuteMatchingRunUseCase(
            session_factory=session_factory,
            clock=clock,
        ).execute(ExecuteMatchingRunRequest(matching_run_id=pipeline.matching_run_id))
    assert duplicate_execution.value.stage == "run_state"
    with pytest.raises(MatchingRunFinalizationError) as duplicate_finalization:
        FinalizeMatchingRunUseCase(
            session_factory=session_factory,
            clock=clock,
        ).execute(FinalizeMatchingRunRequest(matching_run_id=pipeline.matching_run_id))
    assert duplicate_finalization.value.stage == "run_state"
    assert _run_result(session_factory, pipeline.matching_run_id) == result

    # Re-running the workflow creates distinct runs and keeps the previous run intact.
    rerun = _run_pipeline(
        session_factory,
        clock,
        source_dir,
        snapshot_reference="e2e-partial-rerun",
    )
    assert rerun.rule_reused is True
    assert rerun.rule_version_id == pipeline.rule_version_id
    assert rerun.snapshot_id != pipeline.snapshot_id
    assert rerun.ingestion_run_id != pipeline.ingestion_run_id
    assert rerun.canonicalization_run_id != pipeline.canonicalization_run_id
    assert rerun.matching_run_id != pipeline.matching_run_id
    assert _run_result(session_factory, pipeline.matching_run_id) == result
    rerun_result = _run_result(session_factory, rerun.matching_run_id)
    assert len(rerun_result.outcomes) == 4
    assert {outcome.boundary_outcome_id for outcome in rerun_result.outcomes}.isdisjoint(
        {outcome.boundary_outcome_id for outcome in result.outcomes}
    )

    # Registering the same label with a different definition is rejected.
    conflicting_scope = (
        MatchingRuleScope(
            scope_id="scope-b",
            gateway_id="gateway-b",
            bank_account_reference="bank-account-b",
            source_files=_scope_declarations()[0].source_files,
        ),
    )
    with pytest.raises(MatchingRuleVersionRegistrationError) as conflict:
        RegisterMatchingRuleVersionUseCase(
            session_factory=session_factory,
            clock=clock,
        ).execute(
            RegisterMatchingRuleVersionRequest(
                version_label=RULE_LABEL,
                scopes=conflicting_scope,
            )
        )
    assert conflict.value.stage == "configuration"


def test_run_comparison_between_two_finalized_real_runs(
    tmp_path: Path,
    session_factory: sessionmaker[Session],
) -> None:
    baseline_dir = _write_directory(
        tmp_path / "baseline",
        {
            ORDERS.file_name: [
                _order_row("O1", "REF-1", amount="100.00"),
                _order_row("O2", "REF-2", amount="200.00"),
            ],
            PAYMENTS.file_name: [
                _payment_row("P1", "GW-1", "REF-1", amount="100.00"),
                _payment_row("P2", "GW-2", "REF-2", amount="200.00"),
            ],
            GATEWAY_SETTLEMENTS.file_name: [_batch_row(gross="300.00", net="300.00")],
            GATEWAY_SETTLEMENT_LINES.file_name: [
                _line_row("L1", "GW-1", amount="100.00"),
                _line_row("L2", "GW-2", amount="200.00"),
            ],
            BANK_TRANSACTIONS.file_name: [_bank_row(amount="300.00")],
        },
    )
    target_dir = _write_directory(
        tmp_path / "target",
        {
            ORDERS.file_name: [
                _order_row("O1", "REF-1", amount="100.00"),
                _order_row("O2", "REF-2", amount="200.00"),
            ],
            PAYMENTS.file_name: [
                _payment_row("P1", "GW-1", "REF-1", amount="100.00"),
                _payment_row("P2", "GW-2", "REF-2", amount="190.00"),
            ],
            GATEWAY_SETTLEMENTS.file_name: [_batch_row(gross="300.00", net="300.00")],
            GATEWAY_SETTLEMENT_LINES.file_name: [
                _line_row("L1", "GW-1", amount="100.00"),
                _line_row("L2", "GW-2", amount="200.00"),
            ],
            BANK_TRANSACTIONS.file_name: [_bank_row(amount="300.00")],
        },
    )
    clock = _Clock()
    baseline = _run_pipeline(
        session_factory,
        clock,
        baseline_dir,
        snapshot_reference="e2e-baseline",
    )
    target = _run_pipeline(
        session_factory,
        clock,
        target_dir,
        snapshot_reference="e2e-target",
    )
    assert baseline.run_status == "COMPLETED"
    assert target.run_status == "COMPLETED"
    assert baseline.rule_version_id == target.rule_version_id
    assert baseline.snapshot_id != target.snapshot_id
    assert target.rule_reused is True

    baseline_before = AnalyzeFinancialDiscrepanciesUseCase(
        session_factory=session_factory,
        clock=clock,
    ).execute(AnalyzeFinancialDiscrepanciesRequest(matching_run_id=baseline.matching_run_id))
    target_before = AnalyzeFinancialDiscrepanciesUseCase(
        session_factory=session_factory,
        clock=clock,
    ).execute(AnalyzeFinancialDiscrepanciesRequest(matching_run_id=target.matching_run_id))
    assert baseline_before.conditions == ()
    assert len(target_before.conditions) == 2
    assert all(
        condition.category is FinancialConditionCategory.AMOUNT_DIFFERENCE
        for condition in target_before.conditions
    )

    identity = IdentityDefinition(
        identity_definition_ref="e2e-identity-v1",
        boundaries=(
            BoundaryIdentityDeclaration(
                boundary=ORDERS_BOUNDARY,
                anchor_side=MemberSide.FIRST_STAGE,
                anchor_member_role="CanonicalOrder",
                anchor_reference_category=AnchorReferenceCategory.SUPPLIED_REFERENCE,
                anchor_reference_field="order_reference",
            ),
            BoundaryIdentityDeclaration(
                boundary=PAYMENTS_BOUNDARY,
                anchor_side=MemberSide.FIRST_STAGE,
                anchor_member_role="CanonicalPaymentEvent",
                anchor_reference_category=AnchorReferenceCategory.SUPPLIED_REFERENCE,
                anchor_reference_field="gateway_reference",
            ),
        ),
    )
    evaluations = (
        BoundaryEvaluationStatus(boundary=ORDERS_BOUNDARY, complete=True),
        BoundaryEvaluationStatus(boundary=PAYMENTS_BOUNDARY, complete=True),
    )
    recorder = RecordComparisonContextUseCase(
        session_factory=session_factory,
        clock=clock,
    )
    for run_id in (baseline.matching_run_id, target.matching_run_id):
        recorder.execute(
            RecordComparisonContextRequest(
                matching_run_id=run_id,
                identity_definition=identity,
                boundary_evaluations=evaluations,
            )
        )

    baseline_result_before = _run_result(session_factory, baseline.matching_run_id)
    target_result_before = _run_result(session_factory, target.matching_run_id)

    created = RequestRunComparisonUseCase(
        session_factory=session_factory,
        clock=clock,
    ).execute(
        RequestRunComparisonRequest(
            baseline_run_id=baseline.matching_run_id,
            target_run_id=target.matching_run_id,
            requested_boundaries=BOUNDARIES,
        )
    )
    assert created.reused_existing is False
    comparison = created.comparison
    assert comparison.completion_state is CompletionState.COMPLETED
    assert comparison.comparability_state is ComparabilityState.DIFFERENT_DECLARED_CONDITION
    assert comparison.inconsistency_status is InconsistencyStatus.UNDETERMINED
    assert comparison.refusal_condition is None
    items = {(item.boundary, item.anchor_reference): item for item in comparison.items}
    # Separate pipelines create distinct canonical record identities. The existing
    # comparator therefore classifies same-disposition outcomes across snapshots as
    # Regrouped Outcome because the stored composition member IDs differ. That is
    # the documented Q-2 regrouping limitation; this test asserts it explicitly.
    assert items[(ORDERS_BOUNDARY, "REF-1")].classification is OutcomeClassification.REGROUPED
    assert items[(PAYMENTS_BOUNDARY, "GW-1")].classification is OutcomeClassification.REGROUPED
    assert items[(ORDERS_BOUNDARY, "REF-1")].baseline_disposition.value == "Confirmed Match"
    assert items[(ORDERS_BOUNDARY, "REF-1")].target_disposition.value == "Confirmed Match"
    assert items[(PAYMENTS_BOUNDARY, "GW-1")].baseline_disposition.value == "Confirmed Match"
    assert items[(PAYMENTS_BOUNDARY, "GW-1")].target_disposition.value == "Confirmed Match"
    changed_order = items[(ORDERS_BOUNDARY, "REF-2")]
    assert changed_order.classification is OutcomeClassification.CHANGED
    assert changed_order.baseline_disposition.value == "Confirmed Match"
    assert changed_order.target_disposition.value == "Unmatched / Exception"
    changed_payment = items[(PAYMENTS_BOUNDARY, "GW-2")]
    assert changed_payment.classification is OutcomeClassification.CHANGED
    assert changed_payment.baseline_disposition.value == "Confirmed Match"
    assert changed_payment.target_disposition.value == "Unmatched / Exception"
    condition_statuses = {
        (row.boundary, row.anchor_reference, row.category.value): row.status
        for row in comparison.condition_comparisons
    }
    assert condition_statuses == {
        (
            ORDERS_BOUNDARY,
            "REF-2",
            FinancialConditionCategory.AMOUNT_DIFFERENCE.value,
        ): ConditionComparisonStatus.NEWLY_OBSERVED,
        (
            PAYMENTS_BOUNDARY,
            "GW-2",
            FinancialConditionCategory.AMOUNT_DIFFERENCE.value,
        ): ConditionComparisonStatus.NEWLY_OBSERVED,
    }

    # Comparison never mutates either source run and keeps outcome dimensions intact.
    assert _run_result(session_factory, baseline.matching_run_id) == baseline_result_before
    assert _run_result(session_factory, target.matching_run_id) == target_result_before
    assert baseline_result_before.technical_conditions == ()
    assert target_result_before.technical_conditions == ()
    assert target_result_before.stage_outcomes == ()
    assert comparison.technical_conditions == ()

    stored = GetRunComparisonUseCase(session_factory=session_factory).execute(
        GetRunComparisonRequest(comparison_id=comparison.comparison_id)
    )
    assert stored == comparison
    repeated = RequestRunComparisonUseCase(
        session_factory=session_factory,
        clock=clock,
    ).execute(
        RequestRunComparisonRequest(
            baseline_run_id=baseline.matching_run_id,
            target_run_id=target.matching_run_id,
            requested_boundaries=BOUNDARIES,
        )
    )
    assert repeated.reused_existing is True
    assert repeated.comparison.comparison_id == comparison.comparison_id
