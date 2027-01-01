"""Transactional persistence for Phase 8.11 run comparison.

The repository reads preserved terminal/general matching runs and writes only
comparison declarations or comparison records. It never modifies a matching
run, comparison unit, boundary outcome, composition, financial condition,
exception, or evidence packet. Repeat requests reuse an existing attempt or
return a refusal, and both runs are locked in deterministic order so concurrent
requests serialize. PostgreSQL constraints and triggers back up every exact
reference, insert-once, immutability, and foreign-key invariant.
"""

from __future__ import annotations

import uuid
from collections import defaultdict
from collections.abc import Callable
from dataclasses import dataclass, replace
from datetime import datetime
from decimal import Decimal

from sqlalchemy import and_, select
from sqlalchemy.orm import Session, sessionmaker

from mizan.domain.comparison.comparator import (
    build_failed_result,
    build_refusal_result,
    compute_input_identity,
    compute_run_content_fingerprint,
)
from mizan.domain.comparison.comparator import (
    compare_runs as compare_recorded_runs,
)
from mizan.domain.comparison.contracts import (
    AnchorReferenceCategory,
    BoundaryEvaluationStatus,
    BoundaryIdentityDeclaration,
    BoundarySummary,
    ComparabilityState,
    ComparableOutcome,
    ComparisonContractError,
    ComparisonInput,
    ComparisonItem,
    ComparisonItemKind,
    ComparisonLimitation,
    ComparisonMember,
    ComparisonRunSnapshot,
    ComparisonTechnicalCondition,
    CompletionState,
    ConditionComparisonStatus,
    ConditionSnapshot,
    EvidenceAvailability,
    ExcludedBoundary,
    FinancialConditionComparison,
    IdentityDefinition,
    IdentityState,
    InconsistencyStatus,
    InitiationOrigin,
    LimitationCode,
    OutcomeClassification,
    PairingResult,
    PeriodContextState,
    PeriodContextSummary,
    RefusalCondition,
    RunComparisonResult,
    UncomparedGroup,
    UncomparedGroupKind,
    boundary_sort_key,
    condition_payload,
)
from mizan.domain.discrepancy.contracts import (
    AmountAvailability,
    FinancialAmountRole,
    FinancialConditionAmount,
    FinancialConditionCategory,
)
from mizan.domain.matching.contracts import (
    BoundaryDisposition,
    MemberSide,
    ProvenanceSource,
    ReconciliationBoundary,
    RelationshipComposition,
    UnitEligibility,
)
from mizan.infrastructure.database.engine import session_scope
from mizan.infrastructure.database.models.canonical import (
    CanonicalBankTransaction,
    CanonicalOrder,
    CanonicalPaymentEvent,
    CanonicalRecord,
    CanonicalSettlementBatch,
    CanonicalSettlementLine,
)
from mizan.infrastructure.database.models.comparison import (
    MatchingRunBoundaryEvaluation,
    MatchingRunIdentityBoundaryDeclaration,
    MatchingRunIdentityDefinition,
    RunComparison,
    RunComparisonCondition,
    RunComparisonItem,
    RunComparisonTechnicalCondition,
    RunComparisonUncomparedGroup,
)
from mizan.infrastructure.database.models.discrepancy import (
    FinancialConditionAmount as FinancialConditionAmountModel,
)
from mizan.infrastructure.database.models.discrepancy import (
    FinancialDiscrepancyCondition as FinancialDiscrepancyConditionModel,
)
from mizan.infrastructure.database.models.ingestion import (
    InputSnapshot,
    RawSourceRecord,
    SourceFile,
)
from mizan.infrastructure.database.models.matching import (
    BoundaryOutcome,
    ComparisonUnit,
    ComparisonUnitMember,
    EvidencePacket,
    MatchingRun,
)


class RunComparisonPersistenceError(RuntimeError):
    """Base error for comparison persistence and reads."""


class RunComparisonIntegrityError(RunComparisonPersistenceError):
    """Raised when comparison declarations or records violate an invariant."""


class RunComparisonStateError(RunComparisonPersistenceError):
    """Raised when a required run or comparison record is unavailable."""


@dataclass(frozen=True)
class ComparisonCreationOutcome:
    """Persisted comparison plus whether a stored attempt was reused."""

    result: RunComparisonResult
    reused_existing: bool


@dataclass(frozen=True)
class RunComparisonHeaderRecord:
    """Operator catalogue view of one comparison attempt without item payloads."""

    comparison_id: uuid.UUID
    input_identity: str
    attempt_number: int
    baseline_run_id: uuid.UUID
    target_run_id: uuid.UUID
    requested_boundary_scope: tuple[str, ...]
    comparability_state: str
    completion_state: str
    inconsistency_status: str
    created_at: datetime
    failure_message: str | None


@dataclass(frozen=True)
class RecordedComparisonContext:
    """Explicit identity definition and boundary evaluations for one run."""

    identity_definition: IdentityDefinition
    boundary_evaluations: tuple[BoundaryEvaluationStatus, ...]
    reused_existing: bool


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise RunComparisonIntegrityError(message)


def _require_uuid(value: uuid.UUID, field_name: str) -> None:
    _require(isinstance(value, uuid.UUID), f"{field_name} must be a UUID")


def _require_timezone(value: datetime, field_name: str) -> None:
    _require(
        isinstance(value, datetime) and value.tzinfo is not None,
        f"{field_name} must carry a time zone",
    )


def _member_side(boundary: ReconciliationBoundary, record_type: str) -> MemberSide:
    if record_type in boundary.first_stage_record_types:
        return MemberSide.FIRST_STAGE
    if record_type in boundary.second_stage_record_types:
        return MemberSide.SECOND_STAGE
    raise RunComparisonIntegrityError(
        f"canonical record type {record_type!r} does not belong to boundary " f"{boundary.value!r}"
    )


def _load_member_metadata(
    session: Session,
    record_ids: set[uuid.UUID],
) -> dict[uuid.UUID, tuple[str, tuple[tuple[str, str | None], ...], str]]:
    """Load record type, declared reference values, and positional discriminator."""
    if not record_ids:
        return {}
    records = {
        row.canonical_record_id: row
        for row in session.scalars(
            select(CanonicalRecord).where(CanonicalRecord.canonical_record_id.in_(record_ids))
        ).all()
    }
    if set(records) != record_ids:
        missing = sorted(str(record_id) for record_id in record_ids - set(records))
        raise RunComparisonIntegrityError(
            f"comparison unit members reference missing canonical records: {missing}"
        )

    references: dict[uuid.UUID, tuple[tuple[str, str | None], ...]] = {}
    for row in session.scalars(
        select(CanonicalOrder).where(CanonicalOrder.canonical_record_id.in_(record_ids))
    ).all():
        references[row.canonical_record_id] = (
            ("order_id", row.order_id),
            ("order_reference", row.order_reference),
        )
    for row in session.scalars(
        select(CanonicalPaymentEvent).where(
            CanonicalPaymentEvent.canonical_record_id.in_(record_ids)
        )
    ).all():
        references[row.canonical_record_id] = (
            ("payment_id", row.payment_id),
            ("gateway_reference", row.gateway_reference),
            ("merchant_order_reference", row.merchant_order_reference),
        )
    for row in session.scalars(
        select(CanonicalSettlementBatch).where(
            CanonicalSettlementBatch.canonical_record_id.in_(record_ids)
        )
    ).all():
        references[row.canonical_record_id] = (("settlement_batch_id", row.settlement_batch_id),)
    for row in session.scalars(
        select(CanonicalSettlementLine).where(
            CanonicalSettlementLine.canonical_record_id.in_(record_ids)
        )
    ).all():
        references[row.canonical_record_id] = (
            ("settlement_line_id", row.settlement_line_id),
            ("settlement_batch_id", row.settlement_batch_id),
            ("gateway_reference", row.gateway_reference),
        )
    for row in session.scalars(
        select(CanonicalBankTransaction).where(
            CanonicalBankTransaction.canonical_record_id.in_(record_ids)
        )
    ).all():
        references[row.canonical_record_id] = (
            ("bank_transaction_id", row.bank_transaction_id),
            ("account_reference", row.account_reference),
            (
                "bank_reference",
                row.bank_reference if row.bank_reference_available else None,
            ),
        )
    missing_details = sorted(str(record_id) for record_id in record_ids - set(references))
    if missing_details:
        raise RunComparisonIntegrityError(
            f"canonical records are missing typed details: {missing_details}"
        )

    source_record_ids = {record.source_record_id for record in records.values()}
    positional_rows = session.execute(
        select(
            RawSourceRecord.record_id,
            SourceFile.file_ordinal,
            RawSourceRecord.record_ordinal,
        )
        .join(
            SourceFile,
            and_(
                RawSourceRecord.snapshot_id == SourceFile.snapshot_id,
                RawSourceRecord.file_id == SourceFile.file_id,
            ),
        )
        .where(RawSourceRecord.record_id.in_(source_record_ids))
    ).all()
    positional_by_source = {
        record_id: f"file:{file_ordinal}:record:{record_ordinal}"
        for record_id, file_ordinal, record_ordinal in positional_rows
    }
    result: dict[uuid.UUID, tuple[str, tuple[tuple[str, str | None], ...], str]] = {}
    for record_id, record in records.items():
        positional = positional_by_source.get(record.source_record_id)
        if positional is None:
            raise RunComparisonIntegrityError(
                f"canonical record {record_id} has no reproducible positional reference"
            )
        result[record_id] = (
            record.canonical_record_type,
            references[record_id],
            positional,
        )
    return result


def _condition_payload_to_snapshot(payload: object) -> ConditionSnapshot:
    if not isinstance(payload, dict):
        raise RunComparisonIntegrityError("stored condition payload must be an object")
    try:
        condition_id = uuid.UUID(str(payload["condition_id"]))
        category = FinancialConditionCategory(str(payload["category"]))
        marker = payload.get("unresolved_marker")
        raw_amounts = payload.get("amounts", [])
        if not isinstance(raw_amounts, list):
            raise ValueError("amounts must be a list")
        amounts: list[FinancialConditionAmount] = []
        for raw in raw_amounts:
            if not isinstance(raw, dict):
                raise ValueError("amount entry must be an object")
            value = raw.get("amount_value")
            amounts.append(
                FinancialConditionAmount(
                    amount_id=uuid.UUID(str(raw["amount_id"])),
                    condition_id=condition_id,
                    amount_role=FinancialAmountRole(str(raw["amount_role"])),
                    component_kind=raw.get("component_kind"),
                    amount_value=Decimal(str(value)) if value is not None else None,
                    currency=str(raw["currency"]),
                    availability=AmountAvailability(str(raw["availability"])),
                )
            )
        return ConditionSnapshot(
            condition_id=condition_id,
            category=category,
            unresolved_marker=str(marker) if marker is not None else None,
            amounts=tuple(amounts),
        )
    except (KeyError, TypeError, ValueError) as exc:
        raise RunComparisonIntegrityError(f"stored condition payload is invalid: {exc}") from exc


def _load_run_snapshot(session: Session, run: MatchingRun) -> ComparisonRunSnapshot:
    run_id = run.matching_run_id
    snapshot = session.get(InputSnapshot, run.snapshot_id)
    period_context = snapshot.period_context if snapshot is not None else None

    definition_row = session.get(MatchingRunIdentityDefinition, run_id)
    identity_definition: IdentityDefinition | None = None
    if definition_row is not None:
        declaration_rows = list(
            session.scalars(
                select(MatchingRunIdentityBoundaryDeclaration)
                .where(MatchingRunIdentityBoundaryDeclaration.matching_run_id == run_id)
                .order_by(MatchingRunIdentityBoundaryDeclaration.boundary)
            ).all()
        )
        try:
            declarations = tuple(
                BoundaryIdentityDeclaration(
                    boundary=ReconciliationBoundary(row.boundary),
                    anchor_side=MemberSide(row.anchor_side),
                    anchor_member_role=row.anchor_member_role,
                    anchor_reference_category=AnchorReferenceCategory(
                        row.anchor_reference_category
                    ),
                    anchor_reference_field=row.anchor_reference_field,
                )
                for row in declaration_rows
            )
            identity_definition = IdentityDefinition(
                identity_definition_ref=definition_row.identity_definition_ref,
                boundaries=declarations,
            )
        except ComparisonContractError as exc:
            raise RunComparisonIntegrityError(
                f"stored identity definition for run {run_id} is invalid: {exc}"
            ) from exc

    evaluation_rows = list(
        session.scalars(
            select(MatchingRunBoundaryEvaluation)
            .where(MatchingRunBoundaryEvaluation.matching_run_id == run_id)
            .order_by(MatchingRunBoundaryEvaluation.boundary)
        ).all()
    )
    boundary_evaluations = tuple(
        BoundaryEvaluationStatus(
            boundary=ReconciliationBoundary(row.boundary),
            complete=row.complete,
            reason=row.reason,
        )
        for row in evaluation_rows
    )

    unit_members: dict[uuid.UUID, list[uuid.UUID]] = defaultdict(list)
    all_record_ids: set[uuid.UUID] = set()
    for member in session.scalars(
        select(ComparisonUnitMember).where(ComparisonUnitMember.matching_run_id == run_id)
    ).all():
        unit_members[member.comparison_unit_id].append(member.canonical_record_id)
        all_record_ids.add(member.canonical_record_id)
    member_metadata = _load_member_metadata(session, all_record_ids)

    conditions_by_outcome: dict[uuid.UUID, list[ConditionSnapshot]] = defaultdict(list)
    condition_rows = list(
        session.scalars(
            select(FinancialDiscrepancyConditionModel)
            .where(FinancialDiscrepancyConditionModel.matching_run_id == run_id)
            .order_by(FinancialDiscrepancyConditionModel.condition_id)
        ).all()
    )
    amount_rows = list(
        session.scalars(
            select(FinancialConditionAmountModel).where(
                FinancialConditionAmountModel.matching_run_id == run_id
            )
        ).all()
    )
    amounts_by_condition: dict[uuid.UUID, list[FinancialConditionAmount]] = defaultdict(list)
    for amount in amount_rows:
        amounts_by_condition[amount.condition_id].append(
            FinancialConditionAmount(
                amount_id=amount.amount_id,
                condition_id=amount.condition_id,
                amount_role=FinancialAmountRole(amount.amount_role),
                component_kind=amount.component_kind,
                amount_value=amount.amount_value,
                currency=amount.currency,
                availability=AmountAvailability(amount.availability),
            )
        )
    for condition in condition_rows:
        snapshot_condition = ConditionSnapshot(
            condition_id=condition.condition_id,
            category=FinancialConditionCategory(condition.category_code),
            unresolved_marker=condition.unresolved_marker,
            amounts=tuple(
                sorted(
                    amounts_by_condition.get(condition.condition_id, []),
                    key=lambda item: item.amount_role.value,
                )
            ),
        )
        conditions_by_outcome[condition.boundary_outcome_id].append(snapshot_condition)

    packets_by_outcome = {
        packet.boundary_outcome_id: packet.evidence_packet_id
        for packet in session.scalars(
            select(EvidencePacket).where(EvidencePacket.matching_run_id == run_id)
        ).all()
    }

    outcome_rows = session.execute(
        select(BoundaryOutcome, ComparisonUnit)
        .join(
            ComparisonUnit,
            and_(
                ComparisonUnit.matching_run_id == BoundaryOutcome.matching_run_id,
                ComparisonUnit.comparison_unit_id == BoundaryOutcome.comparison_unit_id,
            ),
        )
        .where(BoundaryOutcome.matching_run_id == run_id)
        .order_by(BoundaryOutcome.boundary_outcome_id)
    ).all()
    outcomes: list[ComparableOutcome] = []
    for outcome, unit in outcome_rows:
        try:
            boundary = ReconciliationBoundary(outcome.boundary)
            members = []
            for record_id in sorted(unit_members.get(unit.comparison_unit_id, []), key=str):
                record_type, references, positional = member_metadata[record_id]
                members.append(
                    ComparisonMember(
                        canonical_record_id=record_id,
                        canonical_record_type=record_type,
                        side=_member_side(boundary, record_type),
                        references=references,
                        positional_reference=positional,
                    )
                )
            packet_id = packets_by_outcome.get(outcome.boundary_outcome_id)
            outcomes.append(
                ComparableOutcome(
                    boundary_outcome_id=outcome.boundary_outcome_id,
                    comparison_unit_id=outcome.comparison_unit_id,
                    boundary=boundary,
                    composition=RelationshipComposition(unit.composition),
                    eligibility=UnitEligibility(unit.eligibility_state),
                    disposition=BoundaryDisposition(outcome.disposition),
                    disposition_provenance=ProvenanceSource(outcome.disposition_provenance),
                    reason_code=outcome.reason_code,
                    unresolved_marker=outcome.unresolved_marker,
                    members=tuple(members),
                    evidence_packet_id=packet_id,
                    evidence_available=packet_id is not None,
                    conditions=tuple(
                        sorted(
                            conditions_by_outcome.get(outcome.boundary_outcome_id, []),
                            key=lambda item: str(item.condition_id),
                        )
                    ),
                )
            )
        except ComparisonContractError as exc:
            raise RunComparisonIntegrityError(
                f"stored boundary outcome {outcome.boundary_outcome_id} is invalid: {exc}"
            ) from exc

    return ComparisonRunSnapshot(
        run_id=run_id,
        snapshot_id=run.snapshot_id,
        rule_version_id=run.rule_version_id,
        run_status=run.run_status,
        finalized_at=run.finalized_at,
        declared_boundaries=tuple(
            ReconciliationBoundary(value) for value in run.declared_boundaries
        ),
        period_context=period_context,
        identity_definition=identity_definition,
        boundary_evaluations=boundary_evaluations,
        outcomes=tuple(outcomes),
    )


def _excluded_to_payload(item: ExcludedBoundary) -> dict[str, object]:
    return {
        "boundary": item.boundary.value,
        "reason": item.reason,
        "detail": dict(item.detail),
    }


def _limitation_to_payload(item: ComparisonLimitation) -> dict[str, object]:
    return {
        "code": item.code.value,
        "message": item.message,
        "details": dict(item.details),
    }


def _summary_to_payload(item: BoundarySummary) -> dict[str, object]:
    return {
        "boundary": item.boundary.value,
        "evaluated": item.evaluated,
        "exclusion_reason": item.exclusion_reason,
        "classification_counts": dict(item.classification_counts),
        "unidentifiable_baseline": item.unidentifiable_baseline,
        "unidentifiable_target": item.unidentifiable_target,
        "collision_baseline": item.collision_baseline,
        "collision_target": item.collision_target,
        "anchor_side_mismatch": item.anchor_side_mismatch,
        "provenance_mismatch": item.provenance_mismatch,
        "condition_counts": dict(item.condition_counts),
    }


def _period_to_payload(item: PeriodContextSummary) -> dict[str, object]:
    return {
        "state": item.state.value,
        "baseline": item.baseline,
        "target": item.target,
    }


def _period_from_payload(payload: dict[str, object]) -> PeriodContextSummary:
    return PeriodContextSummary(
        state=PeriodContextState(str(payload["state"])),
        baseline=payload.get("baseline"),  # type: ignore[arg-type]
        target=payload.get("target"),  # type: ignore[arg-type]
    )


class RunComparisonRepository:
    """Record declarations, create comparison attempts, and read stored results."""

    def __init__(
        self,
        session_factory: sessionmaker[Session],
        *,
        id_factory: Callable[[], uuid.UUID] = uuid.uuid4,
    ) -> None:
        self._session_factory = session_factory
        self._id_factory = id_factory

    def record_context(
        self,
        *,
        matching_run_id: uuid.UUID,
        identity_definition: IdentityDefinition,
        boundary_evaluations: tuple[BoundaryEvaluationStatus, ...],
        recorded_at: datetime,
    ) -> RecordedComparisonContext:
        """Record one run's explicit identity definition and boundary evaluations.

        Repeated identical declarations are idempotent. Any conflicting change is
        rejected because declarations are insert-once and never inferred.
        """
        _require_uuid(matching_run_id, "matching_run_id")
        _require_timezone(recorded_at, "recorded_at")
        _require(
            isinstance(identity_definition, IdentityDefinition),
            "identity_definition must be an IdentityDefinition",
        )
        evaluations = tuple(boundary_evaluations)
        eval_boundaries = [item.boundary for item in evaluations]
        _require(
            len(eval_boundaries) == len(set(eval_boundaries)),
            "boundary evaluations must not repeat a boundary",
        )
        for item in evaluations:
            _require(
                isinstance(item, BoundaryEvaluationStatus),
                "boundary_evaluations must contain BoundaryEvaluationStatus items",
            )

        with session_scope(self._session_factory) as session:
            run = session.scalars(
                select(MatchingRun)
                .where(MatchingRun.matching_run_id == matching_run_id)
                .with_for_update()
            ).one_or_none()
            if run is None:
                raise RunComparisonStateError(f"matching run not found: {matching_run_id}")
            declared = set(run.declared_boundaries)
            for declaration in identity_definition.boundaries:
                _require(
                    declaration.boundary.value in declared,
                    f"identity declaration boundary {declaration.boundary.value!r} is not "
                    "declared by the matching run",
                )
            for evaluation in evaluations:
                _require(
                    evaluation.boundary.value in declared,
                    f"boundary evaluation {evaluation.boundary.value!r} is not declared "
                    "by the matching run",
                )

            existing_definition = session.get(MatchingRunIdentityDefinition, matching_run_id)
            reused = True
            if existing_definition is not None:
                existing_declarations = list(
                    session.scalars(
                        select(MatchingRunIdentityBoundaryDeclaration)
                        .where(
                            MatchingRunIdentityBoundaryDeclaration.matching_run_id
                            == matching_run_id
                        )
                        .order_by(MatchingRunIdentityBoundaryDeclaration.boundary)
                    ).all()
                )
                existing_identity = IdentityDefinition(
                    identity_definition_ref=existing_definition.identity_definition_ref,
                    boundaries=tuple(
                        BoundaryIdentityDeclaration(
                            boundary=ReconciliationBoundary(row.boundary),
                            anchor_side=MemberSide(row.anchor_side),
                            anchor_member_role=row.anchor_member_role,
                            anchor_reference_category=AnchorReferenceCategory(
                                row.anchor_reference_category
                            ),
                            anchor_reference_field=row.anchor_reference_field,
                        )
                        for row in existing_declarations
                    ),
                )
                _require(
                    existing_identity.to_payload() == identity_definition.to_payload(),
                    "matching run already has a different identity definition",
                )
            else:
                reused = False
                session.add(
                    MatchingRunIdentityDefinition(
                        matching_run_id=matching_run_id,
                        identity_definition_ref=identity_definition.identity_definition_ref,
                        declared_at=recorded_at,
                    )
                )
                session.flush()
                for declaration in identity_definition.boundaries:
                    session.add(
                        MatchingRunIdentityBoundaryDeclaration(
                            matching_run_id=matching_run_id,
                            boundary=declaration.boundary.value,
                            anchor_side=declaration.anchor_side.value,
                            anchor_member_role=declaration.anchor_member_role,
                            anchor_reference_category=declaration.anchor_reference_category.value,
                            anchor_reference_field=declaration.anchor_reference_field,
                            declared_at=recorded_at,
                        )
                    )
                session.flush()

            existing_evaluations = {
                row.boundary: row
                for row in session.scalars(
                    select(MatchingRunBoundaryEvaluation).where(
                        MatchingRunBoundaryEvaluation.matching_run_id == matching_run_id
                    )
                ).all()
            }
            for evaluation in evaluations:
                existing = existing_evaluations.get(evaluation.boundary.value)
                if existing is not None:
                    _require(
                        existing.complete == evaluation.complete
                        and existing.reason == evaluation.reason,
                        f"matching run already has a different evaluation status for "
                        f"boundary {evaluation.boundary.value!r}",
                    )
                else:
                    reused = False
                    session.add(
                        MatchingRunBoundaryEvaluation(
                            matching_run_id=matching_run_id,
                            boundary=evaluation.boundary.value,
                            complete=evaluation.complete,
                            reason=evaluation.reason,
                            recorded_at=recorded_at,
                        )
                    )
            session.flush()

        return RecordedComparisonContext(
            identity_definition=identity_definition,
            boundary_evaluations=evaluations,
            reused_existing=reused,
        )

    def get_context(self, matching_run_id: uuid.UUID) -> RecordedComparisonContext | None:
        """Read one run's stored identity definition and boundary evaluations.

        Missing declarations return ``None``. The method never infers an identity
        definition or evaluation status.
        """
        _require_uuid(matching_run_id, "matching_run_id")
        with self._session_factory() as session:
            run = session.get(MatchingRun, matching_run_id)
            if run is None:
                raise RunComparisonStateError(f"matching run not found: {matching_run_id}")
            definition_row = session.get(MatchingRunIdentityDefinition, matching_run_id)
            if definition_row is None:
                return None
            declaration_rows = list(
                session.scalars(
                    select(MatchingRunIdentityBoundaryDeclaration)
                    .where(
                        MatchingRunIdentityBoundaryDeclaration.matching_run_id == matching_run_id
                    )
                    .order_by(MatchingRunIdentityBoundaryDeclaration.boundary)
                ).all()
            )
            evaluation_rows = list(
                session.scalars(
                    select(MatchingRunBoundaryEvaluation)
                    .where(MatchingRunBoundaryEvaluation.matching_run_id == matching_run_id)
                    .order_by(MatchingRunBoundaryEvaluation.boundary)
                ).all()
            )
            try:
                identity_definition = IdentityDefinition(
                    identity_definition_ref=definition_row.identity_definition_ref,
                    boundaries=tuple(
                        BoundaryIdentityDeclaration(
                            boundary=ReconciliationBoundary(row.boundary),
                            anchor_side=MemberSide(row.anchor_side),
                            anchor_member_role=row.anchor_member_role,
                            anchor_reference_category=AnchorReferenceCategory(
                                row.anchor_reference_category
                            ),
                            anchor_reference_field=row.anchor_reference_field,
                        )
                        for row in declaration_rows
                    ),
                )
                evaluations = tuple(
                    BoundaryEvaluationStatus(
                        boundary=ReconciliationBoundary(row.boundary),
                        complete=row.complete,
                        reason=row.reason,
                    )
                    for row in evaluation_rows
                )
            except (ComparisonContractError, ValueError) as exc:
                raise RunComparisonIntegrityError(
                    f"stored comparison context for run {matching_run_id} is invalid: {exc}"
                ) from exc
        return RecordedComparisonContext(
            identity_definition=identity_definition,
            boundary_evaluations=evaluations,
            reused_existing=True,
        )

    def request_comparison(
        self,
        *,
        baseline_run_id: uuid.UUID,
        target_run_id: uuid.UUID,
        requested_boundaries: tuple[ReconciliationBoundary, ...],
        created_at: datetime,
        comparison_id: uuid.UUID | None = None,
        initiation_origin: InitiationOrigin = InitiationOrigin.REQUESTED,
        evaluator: Callable[[ComparisonInput], RunComparisonResult] = compare_recorded_runs,
    ) -> ComparisonCreationOutcome:
        """Create, reuse, or refuse one explicit comparison attempt."""
        _require_uuid(baseline_run_id, "baseline_run_id")
        _require_uuid(target_run_id, "target_run_id")
        _require_timezone(created_at, "created_at")
        _require(
            baseline_run_id != target_run_id,
            "baseline and target must be distinct runs",
        )
        for boundary in requested_boundaries:
            _require(
                isinstance(boundary, ReconciliationBoundary),
                "requested_boundaries must contain ReconciliationBoundary values",
            )
        _require(
            initiation_origin is InitiationOrigin.REQUESTED,
            "automatic comparison initiation is pending Q-3 and is not implemented",
        )
        if comparison_id is not None:
            _require_uuid(comparison_id, "comparison_id")
        comparison_id = comparison_id if comparison_id is not None else self._id_factory()

        with session_scope(self._session_factory) as session:
            ordered_ids = sorted((baseline_run_id, target_run_id), key=str)
            locked_runs = list(
                session.scalars(
                    select(MatchingRun)
                    .where(MatchingRun.matching_run_id.in_(ordered_ids))
                    .order_by(MatchingRun.matching_run_id)
                    .with_for_update()
                ).all()
            )
            runs_by_id = {run.matching_run_id: run for run in locked_runs}
            if baseline_run_id not in runs_by_id:
                raise RunComparisonStateError(f"baseline matching run not found: {baseline_run_id}")
            if target_run_id not in runs_by_id:
                raise RunComparisonStateError(f"target matching run not found: {target_run_id}")

            baseline_snapshot = _load_run_snapshot(session, runs_by_id[baseline_run_id])
            target_snapshot = _load_run_snapshot(session, runs_by_id[target_run_id])
            requested = tuple(sorted(set(requested_boundaries), key=boundary_sort_key))
            comparison_input = ComparisonInput(
                baseline_run_id=baseline_run_id,
                target_run_id=target_run_id,
                requested_boundaries=requested,
                baseline_run=baseline_snapshot,
                target_run=target_snapshot,
                initiation_origin=InitiationOrigin.REQUESTED,
            )
            input_identity = compute_input_identity(
                baseline_run_id=baseline_run_id,
                target_run_id=target_run_id,
                requested_boundaries=requested,
                baseline_identity_definition_ref=baseline_snapshot.identity_definition_ref,
                target_identity_definition_ref=target_snapshot.identity_definition_ref,
                baseline_snapshot_id=baseline_snapshot.snapshot_id,
                target_snapshot_id=target_snapshot.snapshot_id,
                baseline_rule_version_id=baseline_snapshot.rule_version_id,
                target_rule_version_id=target_snapshot.rule_version_id,
            )
            baseline_fingerprint = compute_run_content_fingerprint(baseline_snapshot)
            target_fingerprint = compute_run_content_fingerprint(target_snapshot)

            attempts = list(
                session.scalars(
                    select(RunComparison)
                    .where(RunComparison.input_identity == input_identity)
                    .order_by(RunComparison.attempt_number)
                ).all()
            )
            latest = attempts[-1] if attempts else None
            non_refused = [
                attempt
                for attempt in attempts
                if attempt.completion_state != CompletionState.REFUSED.value
            ]
            last_non_refused = non_refused[-1] if non_refused else None

            completed_matching = next(
                (
                    attempt
                    for attempt in reversed(attempts)
                    if attempt.completion_state == CompletionState.COMPLETED.value
                    and attempt.baseline_content_fingerprint == baseline_fingerprint
                    and attempt.target_content_fingerprint == target_fingerprint
                ),
                None,
            )
            if completed_matching is not None:
                return ComparisonCreationOutcome(
                    result=self._load_comparison(session, completed_matching),
                    reused_existing=True,
                )

            if last_non_refused is not None and (
                last_non_refused.baseline_content_fingerprint != baseline_fingerprint
                or last_non_refused.target_content_fingerprint != target_fingerprint
            ):
                if (
                    latest is not None
                    and latest.completion_state == CompletionState.REFUSED.value
                    and latest.refusal_condition
                    == RefusalCondition.COMPARISON_CONTEXT_CHANGED.value
                    and latest.baseline_content_fingerprint == baseline_fingerprint
                    and latest.target_content_fingerprint == target_fingerprint
                ):
                    return ComparisonCreationOutcome(
                        result=self._load_comparison(session, latest),
                        reused_existing=True,
                    )
                refusal = build_refusal_result(
                    comparison_input,
                    RefusalCondition.COMPARISON_CONTEXT_CHANGED,
                    {
                        "previous_attempt_number": last_non_refused.attempt_number,
                        "previous_baseline_content_fingerprint": (
                            last_non_refused.baseline_content_fingerprint
                        ),
                        "previous_target_content_fingerprint": (
                            last_non_refused.target_content_fingerprint
                        ),
                        "current_baseline_content_fingerprint": baseline_fingerprint,
                        "current_target_content_fingerprint": target_fingerprint,
                    },
                )
                persisted = self._persist_result(
                    session,
                    refusal,
                    comparison_id=comparison_id,
                    attempt_number=(latest.attempt_number + 1 if latest is not None else 1),
                    created_at=created_at,
                )
                return ComparisonCreationOutcome(result=persisted, reused_existing=False)

            if latest is not None and latest.completion_state in (
                CompletionState.COMPLETED.value,
                CompletionState.REFUSED.value,
            ):
                if (
                    latest.baseline_content_fingerprint == baseline_fingerprint
                    and latest.target_content_fingerprint == target_fingerprint
                ):
                    return ComparisonCreationOutcome(
                        result=self._load_comparison(session, latest),
                        reused_existing=True,
                    )

            attempt_number = latest.attempt_number + 1 if latest is not None else 1
            try:
                result = evaluator(comparison_input)
                if not isinstance(result, RunComparisonResult):
                    raise RunComparisonIntegrityError(
                        "comparison evaluator did not return a RunComparisonResult"
                    )
            except Exception as exc:
                partial_items = tuple(getattr(exc, "partial_items", ()) or ())
                result = build_failed_result(
                    comparison_input,
                    error_message=str(exc),
                    partial_items=partial_items,
                )
            _require(
                result.baseline_run_id == baseline_run_id and result.target_run_id == target_run_id,
                "comparison result run identities do not match the request",
            )
            _require(
                result.input_identity == input_identity,
                "comparison result input identity does not match the request",
            )
            persisted = self._persist_result(
                session,
                result,
                comparison_id=comparison_id,
                attempt_number=attempt_number,
                created_at=created_at,
            )
            return ComparisonCreationOutcome(
                result=persisted,
                reused_existing=False,
            )

    def _persist_result(
        self,
        session: Session,
        result: RunComparisonResult,
        *,
        comparison_id: uuid.UUID,
        attempt_number: int,
        created_at: datetime,
    ) -> RunComparisonResult:
        failure_message = None
        if result.is_failed:
            raw_error = result.outcome_coverage.get("error")
            if raw_error is not None:
                failure_message = str(raw_error)
        header = RunComparison(
            comparison_id=comparison_id,
            input_identity=result.input_identity,
            attempt_number=attempt_number,
            initiation_origin=result.initiation_origin.value,
            baseline_run_id=result.baseline_run_id,
            target_run_id=result.target_run_id,
            baseline_snapshot_id=result.baseline_snapshot_id,
            target_snapshot_id=result.target_snapshot_id,
            baseline_rule_version_id=result.baseline_rule_version_id,
            target_rule_version_id=result.target_rule_version_id,
            baseline_identity_definition_ref=result.baseline_identity_definition_ref,
            target_identity_definition_ref=result.target_identity_definition_ref,
            requested_boundary_scope=[
                boundary.value for boundary in result.requested_boundary_scope
            ],
            evaluated_boundary_scope=[
                boundary.value for boundary in result.evaluated_boundary_scope
            ],
            excluded_boundaries=[_excluded_to_payload(item) for item in result.excluded_boundaries],
            period_context=_period_to_payload(result.period_context),
            comparability_state=result.comparability_state.value,
            completion_state=result.completion_state.value,
            inconsistency_status=result.inconsistency_status.value,
            refusal_condition=(
                result.refusal_condition.value if result.refusal_condition is not None else None
            ),
            refusal_detail=dict(result.refusal_detail),
            limitations=[_limitation_to_payload(item) for item in result.limitations],
            boundary_summaries=[_summary_to_payload(item) for item in result.boundary_summaries],
            outcome_coverage=dict(result.outcome_coverage),
            evidence_coverage=dict(result.evidence_coverage),
            baseline_content_fingerprint=result.baseline_content_fingerprint,
            target_content_fingerprint=result.target_content_fingerprint,
            failure_message=failure_message,
            created_at=created_at,
        )
        session.add(header)
        session.flush()

        persisted_items: tuple[ComparisonItem, ...] = ()
        persisted_diagnostics: tuple[ComparisonItem, ...] = ()
        persisted_groups: tuple[UncomparedGroup, ...] = ()
        persisted_conditions: tuple[FinancialConditionComparison, ...] = ()
        persisted_technical_conditions: tuple[ComparisonTechnicalCondition, ...] = ()

        if result.completion_state in (
            CompletionState.COMPLETED,
            CompletionState.COMPLETED_WITH_LIMITATIONS,
        ):
            new_items: list[ComparisonItem] = []
            for item in result.items:
                item_id = self._id_factory()
                self._insert_item(
                    session,
                    comparison_id=comparison_id,
                    header=result,
                    item=item,
                    item_id=item_id,
                )
                new_items.append(replace(item, item_id=item_id))
            persisted_items = tuple(new_items)

            new_groups: list[UncomparedGroup] = []
            for group in result.uncompared_groups:
                group_id = self._id_factory()
                session.add(
                    RunComparisonUncomparedGroup(
                        uncompared_id=group_id,
                        comparison_id=comparison_id,
                        group_kind=group.group_kind.value,
                        boundary=group.boundary.value,
                        anchor_side=(
                            group.anchor_side.value if group.anchor_side is not None else None
                        ),
                        anchor_reference=group.anchor_reference,
                        identity_key=group.identity_key,
                        identity_state=(
                            group.identity_state.value if group.identity_state is not None else None
                        ),
                        reason_code=group.reason_code,
                        baseline_run_id=(
                            result.baseline_run_id
                            if group.baseline_outcome_id is not None
                            else None
                        ),
                        baseline_outcome_id=group.baseline_outcome_id,
                        target_run_id=(
                            result.target_run_id if group.target_outcome_id is not None else None
                        ),
                        target_outcome_id=group.target_outcome_id,
                        baseline_provenance=(
                            group.baseline_provenance.value
                            if group.baseline_provenance is not None
                            else None
                        ),
                        target_provenance=(
                            group.target_provenance.value
                            if group.target_provenance is not None
                            else None
                        ),
                        baseline_composition=group.baseline_composition,
                        target_composition=group.target_composition,
                        detail=dict(group.detail),
                    )
                )
                new_groups.append(replace(group, uncompared_id=group_id))
            session.flush()
            persisted_groups = tuple(new_groups)

            new_conditions: list[FinancialConditionComparison] = []
            for condition in result.condition_comparisons:
                condition_id = self._id_factory()
                session.add(
                    RunComparisonCondition(
                        condition_comparison_id=condition_id,
                        comparison_id=comparison_id,
                        boundary=condition.boundary.value,
                        identity_key=condition.identity_key,
                        anchor_side=condition.anchor_side.value,
                        anchor_reference=condition.anchor_reference,
                        category=condition.category.value,
                        status=condition.status.value,
                        reason_code=condition.reason_code,
                        baseline_run_id=(
                            result.baseline_run_id
                            if condition.baseline_outcome_id is not None
                            else None
                        ),
                        baseline_outcome_id=condition.baseline_outcome_id,
                        target_run_id=(
                            result.target_run_id
                            if condition.target_outcome_id is not None
                            else None
                        ),
                        target_outcome_id=condition.target_outcome_id,
                        baseline_conditions=[
                            condition_payload(item) for item in condition.baseline_conditions
                        ],
                        target_conditions=[
                            condition_payload(item) for item in condition.target_conditions
                        ],
                        difference_detail=[dict(item) for item in condition.difference_detail],
                    )
                )
                new_conditions.append(replace(condition, condition_comparison_id=condition_id))
            session.flush()
            persisted_conditions = tuple(new_conditions)

            persisted_technical: list[ComparisonTechnicalCondition] = []
            for technical in result.technical_conditions:
                technical_id = self._id_factory()
                session.add(
                    RunComparisonTechnicalCondition(
                        technical_condition_id=technical_id,
                        comparison_id=comparison_id,
                        code=technical.code,
                        condition_key=technical.condition_key,
                        message=technical.message,
                        details=dict(technical.details),
                        recorded_at=created_at,
                    )
                )
                persisted_technical.append(
                    replace(
                        technical,
                        technical_condition_id=technical_id,
                        recorded_at=created_at,
                    )
                )
            session.flush()
            persisted_technical_conditions = tuple(persisted_technical)

        if result.completion_state is CompletionState.FAILED:
            diagnostics: list[ComparisonItem] = []
            for item in result.diagnostic_partial_items:
                item_id = self._id_factory()
                self._insert_item(
                    session,
                    comparison_id=comparison_id,
                    header=result,
                    item=replace(
                        item,
                        item_kind=ComparisonItemKind.DIAGNOSTIC,
                        is_incomplete=True,
                        classification=None,
                    ),
                    item_id=item_id,
                )
                diagnostics.append(replace(item, item_id=item_id))
            session.flush()
            persisted_diagnostics = tuple(diagnostics)

        return replace(
            result,
            comparison_id=comparison_id,
            attempt_number=attempt_number,
            created_at=created_at,
            items=persisted_items,
            uncompared_groups=persisted_groups,
            condition_comparisons=persisted_conditions,
            diagnostic_partial_items=persisted_diagnostics,
            technical_conditions=persisted_technical_conditions,
        )

    def _insert_item(
        self,
        session: Session,
        *,
        comparison_id: uuid.UUID,
        header: RunComparisonResult,
        item: ComparisonItem,
        item_id: uuid.UUID,
    ) -> None:
        session.add(
            RunComparisonItem(
                comparison_item_id=item_id,
                comparison_id=comparison_id,
                item_kind=item.item_kind.value,
                is_incomplete=item.is_incomplete,
                boundary=item.boundary.value,
                identity_key=item.identity_key,
                anchor_side=item.anchor_side.value,
                anchor_reference=item.anchor_reference,
                identity_state=item.identity_state.value,
                pairing_result=item.pairing_result.value,
                classification=(
                    item.classification.value if item.classification is not None else None
                ),
                baseline_run_id=(
                    header.baseline_run_id if item.baseline_outcome_id is not None else None
                ),
                baseline_outcome_id=item.baseline_outcome_id,
                target_run_id=(
                    header.target_run_id if item.target_outcome_id is not None else None
                ),
                target_outcome_id=item.target_outcome_id,
                baseline_disposition=(
                    item.baseline_disposition.value
                    if item.baseline_disposition is not None
                    else None
                ),
                target_disposition=(
                    item.target_disposition.value if item.target_disposition is not None else None
                ),
                baseline_provenance=(
                    item.baseline_provenance.value if item.baseline_provenance is not None else None
                ),
                target_provenance=(
                    item.target_provenance.value if item.target_provenance is not None else None
                ),
                baseline_composition=item.baseline_composition,
                target_composition=item.target_composition,
                difference_detail=[dict(detail) for detail in item.difference_detail],
                baseline_evidence_packet_id=item.baseline_evidence_packet_id,
                target_evidence_packet_id=item.target_evidence_packet_id,
                baseline_evidence_availability=item.baseline_evidence_availability.value,
                target_evidence_availability=item.target_evidence_availability.value,
                baseline_reason_code=item.baseline_reason_code,
                baseline_unresolved_marker=item.baseline_unresolved_marker,
                target_reason_code=item.target_reason_code,
                target_unresolved_marker=item.target_unresolved_marker,
            )
        )

    def get_comparison(self, comparison_id: uuid.UUID) -> RunComparisonResult | None:
        """Read one stored comparison by its physical identifier."""
        if not isinstance(comparison_id, uuid.UUID):
            raise RunComparisonIntegrityError("comparison_id must be a UUID")
        with session_scope(self._session_factory) as session:
            header = session.get(RunComparison, comparison_id)
            if header is None:
                return None
            return self._load_comparison(session, header)

    def list_headers(self) -> tuple[RunComparisonHeaderRecord, ...]:
        """Return comparison attempt headers, newest first, without loading items."""
        with session_scope(self._session_factory) as session:
            rows = session.scalars(
                select(RunComparison).order_by(
                    RunComparison.created_at.desc(),
                    RunComparison.comparison_id.desc(),
                )
            ).all()
            return tuple(
                RunComparisonHeaderRecord(
                    comparison_id=row.comparison_id,
                    input_identity=row.input_identity,
                    attempt_number=row.attempt_number,
                    baseline_run_id=row.baseline_run_id,
                    target_run_id=row.target_run_id,
                    requested_boundary_scope=tuple(row.requested_boundary_scope),
                    comparability_state=row.comparability_state,
                    completion_state=row.completion_state,
                    inconsistency_status=row.inconsistency_status,
                    created_at=row.created_at,
                    failure_message=row.failure_message,
                )
                for row in rows
            )

    def list_attempts_for_input_identity(
        self, input_identity: str
    ) -> tuple[RunComparisonResult, ...]:
        """Read every stored attempt for one comparison input identity."""
        with session_scope(self._session_factory) as session:
            headers = list(
                session.scalars(
                    select(RunComparison)
                    .where(RunComparison.input_identity == input_identity)
                    .order_by(RunComparison.attempt_number)
                ).all()
            )
            return tuple(self._load_comparison(session, header) for header in headers)

    def _load_comparison(self, session: Session, header: RunComparison) -> RunComparisonResult:
        item_rows = list(
            session.scalars(
                select(RunComparisonItem)
                .where(RunComparisonItem.comparison_id == header.comparison_id)
                .order_by(RunComparisonItem.comparison_item_id)
            ).all()
        )
        items: list[ComparisonItem] = []
        diagnostics: list[ComparisonItem] = []
        for row in item_rows:
            item = ComparisonItem(
                boundary=ReconciliationBoundary(row.boundary),
                identity_key=row.identity_key,
                anchor_side=MemberSide(row.anchor_side),
                anchor_reference=row.anchor_reference,
                identity_state=IdentityState(row.identity_state),
                pairing_result=PairingResult(row.pairing_result),
                classification=(
                    OutcomeClassification(row.classification)
                    if row.classification is not None
                    else None
                ),
                baseline_outcome_id=row.baseline_outcome_id,
                target_outcome_id=row.target_outcome_id,
                baseline_disposition=(
                    BoundaryDisposition(row.baseline_disposition)
                    if row.baseline_disposition is not None
                    else None
                ),
                target_disposition=(
                    BoundaryDisposition(row.target_disposition)
                    if row.target_disposition is not None
                    else None
                ),
                baseline_provenance=(
                    ProvenanceSource(row.baseline_provenance)
                    if row.baseline_provenance is not None
                    else None
                ),
                target_provenance=(
                    ProvenanceSource(row.target_provenance)
                    if row.target_provenance is not None
                    else None
                ),
                baseline_composition=row.baseline_composition,
                target_composition=row.target_composition,
                difference_detail=tuple(dict(detail) for detail in row.difference_detail),
                baseline_evidence_packet_id=row.baseline_evidence_packet_id,
                target_evidence_packet_id=row.target_evidence_packet_id,
                baseline_evidence_availability=EvidenceAvailability(
                    row.baseline_evidence_availability
                ),
                target_evidence_availability=EvidenceAvailability(row.target_evidence_availability),
                baseline_reason_code=row.baseline_reason_code,
                baseline_unresolved_marker=row.baseline_unresolved_marker,
                target_reason_code=row.target_reason_code,
                target_unresolved_marker=row.target_unresolved_marker,
                item_kind=ComparisonItemKind(row.item_kind),
                is_incomplete=row.is_incomplete,
                item_id=row.comparison_item_id,
            )
            if item.item_kind is ComparisonItemKind.DIAGNOSTIC:
                diagnostics.append(item)
            else:
                items.append(item)
        items.sort(key=lambda item: (boundary_sort_key(item.boundary), item.identity_key))
        diagnostics.sort(
            key=lambda item: (
                boundary_sort_key(item.boundary),
                item.identity_key,
                str(item.item_id or ""),
            )
        )

        group_rows = list(
            session.scalars(
                select(RunComparisonUncomparedGroup).where(
                    RunComparisonUncomparedGroup.comparison_id == header.comparison_id
                )
            ).all()
        )
        groups = [
            UncomparedGroup(
                group_kind=UncomparedGroupKind(row.group_kind),
                boundary=ReconciliationBoundary(row.boundary),
                anchor_side=MemberSide(row.anchor_side) if row.anchor_side is not None else None,
                anchor_reference=row.anchor_reference,
                identity_key=row.identity_key,
                identity_state=(
                    IdentityState(row.identity_state) if row.identity_state is not None else None
                ),
                reason_code=row.reason_code,
                baseline_outcome_id=row.baseline_outcome_id,
                target_outcome_id=row.target_outcome_id,
                baseline_provenance=(
                    ProvenanceSource(row.baseline_provenance)
                    if row.baseline_provenance is not None
                    else None
                ),
                target_provenance=(
                    ProvenanceSource(row.target_provenance)
                    if row.target_provenance is not None
                    else None
                ),
                baseline_composition=row.baseline_composition,
                target_composition=row.target_composition,
                detail=dict(row.detail),
                uncompared_id=row.uncompared_id,
            )
            for row in group_rows
        ]
        groups.sort(
            key=lambda group: (
                boundary_sort_key(group.boundary),
                group.group_kind.value,
                group.identity_key or "",
                group.anchor_reference or "",
                str(group.baseline_outcome_id or ""),
                str(group.target_outcome_id or ""),
            )
        )

        condition_rows = list(
            session.scalars(
                select(RunComparisonCondition).where(
                    RunComparisonCondition.comparison_id == header.comparison_id
                )
            ).all()
        )
        condition_comparisons = [
            FinancialConditionComparison(
                boundary=ReconciliationBoundary(row.boundary),
                identity_key=row.identity_key,
                anchor_side=MemberSide(row.anchor_side),
                anchor_reference=row.anchor_reference,
                category=FinancialConditionCategory(row.category),
                status=ConditionComparisonStatus(row.status),
                reason_code=row.reason_code,
                baseline_outcome_id=row.baseline_outcome_id,
                target_outcome_id=row.target_outcome_id,
                baseline_conditions=tuple(
                    _condition_payload_to_snapshot(payload) for payload in row.baseline_conditions
                ),
                target_conditions=tuple(
                    _condition_payload_to_snapshot(payload) for payload in row.target_conditions
                ),
                difference_detail=tuple(dict(detail) for detail in row.difference_detail),
                condition_comparison_id=row.condition_comparison_id,
            )
            for row in condition_rows
        ]
        condition_comparisons.sort(
            key=lambda row: (
                boundary_sort_key(row.boundary),
                row.identity_key,
                row.category.value,
            )
        )

        excluded = [
            ExcludedBoundary(
                boundary=ReconciliationBoundary(str(item["boundary"])),
                reason=str(item["reason"]),
                detail=dict(item.get("detail", {})),  # type: ignore[arg-type]
            )
            for item in header.excluded_boundaries
        ]
        limitations = [
            ComparisonLimitation(
                code=LimitationCode(str(item["code"])),
                message=str(item["message"]),
                details=dict(item.get("details", {})),  # type: ignore[arg-type]
            )
            for item in header.limitations
        ]
        summaries = [
            BoundarySummary(
                boundary=ReconciliationBoundary(str(item["boundary"])),
                evaluated=bool(item["evaluated"]),
                exclusion_reason=(
                    str(item["exclusion_reason"])
                    if item.get("exclusion_reason") is not None
                    else None
                ),
                classification_counts=dict(item["classification_counts"]),  # type: ignore[arg-type]
                unidentifiable_baseline=int(item["unidentifiable_baseline"]),
                unidentifiable_target=int(item["unidentifiable_target"]),
                collision_baseline=int(item["collision_baseline"]),
                collision_target=int(item["collision_target"]),
                anchor_side_mismatch=int(item["anchor_side_mismatch"]),
                provenance_mismatch=int(item["provenance_mismatch"]),
                condition_counts=dict(item["condition_counts"]),  # type: ignore[arg-type]
            )
            for item in header.boundary_summaries
        ]
        summaries.sort(key=lambda summary: boundary_sort_key(summary.boundary))

        technical_rows = list(
            session.scalars(
                select(RunComparisonTechnicalCondition).where(
                    RunComparisonTechnicalCondition.comparison_id == header.comparison_id
                )
            ).all()
        )
        technical_rows.sort(key=lambda row: (row.code, row.condition_key))
        technical_conditions = tuple(
            ComparisonTechnicalCondition(
                code=row.code,
                condition_key=row.condition_key,
                message=row.message,
                details=dict(row.details),
                technical_condition_id=row.technical_condition_id,
                recorded_at=row.recorded_at,
            )
            for row in technical_rows
        )

        return RunComparisonResult(
            comparison_id=header.comparison_id,
            attempt_number=header.attempt_number,
            initiation_origin=InitiationOrigin(header.initiation_origin),
            created_at=header.created_at,
            input_identity=header.input_identity,
            baseline_run_id=header.baseline_run_id,
            target_run_id=header.target_run_id,
            baseline_snapshot_id=header.baseline_snapshot_id,
            target_snapshot_id=header.target_snapshot_id,
            baseline_rule_version_id=header.baseline_rule_version_id,
            target_rule_version_id=header.target_rule_version_id,
            baseline_identity_definition_ref=header.baseline_identity_definition_ref,
            target_identity_definition_ref=header.target_identity_definition_ref,
            requested_boundary_scope=tuple(
                ReconciliationBoundary(value) for value in header.requested_boundary_scope
            ),
            evaluated_boundary_scope=tuple(
                ReconciliationBoundary(value) for value in header.evaluated_boundary_scope
            ),
            excluded_boundaries=tuple(excluded),
            period_context=_period_from_payload(header.period_context),
            comparability_state=ComparabilityState(header.comparability_state),
            completion_state=CompletionState(header.completion_state),
            inconsistency_status=InconsistencyStatus(header.inconsistency_status),
            refusal_condition=(
                RefusalCondition(header.refusal_condition)
                if header.refusal_condition is not None
                else None
            ),
            refusal_detail=dict(header.refusal_detail),
            limitations=tuple(limitations),
            items=tuple(items),
            uncompared_groups=tuple(groups),
            condition_comparisons=tuple(condition_comparisons),
            boundary_summaries=tuple(summaries),
            outcome_coverage=dict(header.outcome_coverage),
            evidence_coverage=dict(header.evidence_coverage),
            diagnostic_partial_items=tuple(diagnostics),
            baseline_content_fingerprint=header.baseline_content_fingerprint,
            target_content_fingerprint=header.target_content_fingerprint,
            technical_conditions=technical_conditions,
        )
