"""Repository operations for canonicalization run lifecycle and outcomes.

The repository owns run creation, eligibility reads, failure-outcome insertion,
and bounded run finalization. Successful canonical records remain persisted by
the existing atomic ``CanonicalRecordRepository.insert_successful_record``
helper; failure outcomes are inserted in their own single transaction. Run
finalization runs in a separate transaction and verifies complete coverage and
lineage before setting a terminal status.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import and_, func, select
from sqlalchemy.orm import Session, sessionmaker

from mizan.infrastructure.database.engine import session_scope
from mizan.infrastructure.database.models.canonical import (
    CANONICAL_RECORD_TYPES,
    TRANSFORMATION_FAILURE_STAGES,
    CanonicalBankTransaction,
    CanonicalizationRun,
    CanonicalOrder,
    CanonicalPaymentEvent,
    CanonicalRecord,
    CanonicalSettlementBatch,
    CanonicalSettlementLine,
    MappingConfigurationVersion,
    TransformationOutcome,
)
from mizan.infrastructure.database.models.ingestion import (
    InputSnapshot,
    ProcessingRun,
    RawSourceRecord,
    SourceFile,
    ValidationResult,
)
from mizan.infrastructure.database.repositories.mapping_configuration import (
    verify_mapping_configuration_row,
)


class CanonicalizationPersistenceError(RuntimeError):
    """Base error for canonicalization run persistence operations."""


class CanonicalizationRunCreationError(CanonicalizationPersistenceError):
    """Raised when a new canonicalization run cannot be created."""


class EligibilityQueryError(CanonicalizationPersistenceError):
    """Raised when eligible records cannot be selected for an ingestion run."""


class TransformationOutcomeIntegrityError(CanonicalizationPersistenceError):
    """Raised when a transformation outcome violates approved completeness rules."""


class CanonicalizationFinalizationError(CanonicalizationPersistenceError):
    """Raised when a run does not satisfy finalization consistency conditions."""


@dataclass(frozen=True)
class CanonicalizationRunRecord:
    """Read view of one canonicalization run."""

    canonicalization_run_id: uuid.UUID
    ingestion_run_id: uuid.UUID
    mapping_version_id: uuid.UUID
    started_at: datetime
    run_status: str
    finalized_at: datetime | None


@dataclass(frozen=True)
class EligibleRecord:
    """One valid record-level result selected for canonicalization."""

    raw_record_id: uuid.UUID
    validation_result_id: uuid.UUID
    snapshot_id: uuid.UUID
    snapshot_reference: str | None
    file_id: uuid.UUID
    file_ordinal: int
    file_name: str
    source_category: str | None
    extracted_header: tuple[str, ...] | None
    record_ordinal: int
    source_row_number: int
    cells: tuple[str, ...]


@dataclass(frozen=True)
class CanonicalizationRunCounts:
    """Stored outcome counts for one canonicalization run."""

    eligible_records: int | None
    successful_records: int
    failed_records: int
    canonical_records: int


@dataclass(frozen=True)
class CanonicalizationFinalization:
    """Authoritative counts and terminal state produced by run finalization."""

    canonicalization_run_id: uuid.UUID
    ingestion_run_id: uuid.UUID
    mapping_version_id: uuid.UUID
    run_status: str
    finalized_at: datetime
    eligible_records: int
    successful_records: int
    failed_records: int
    canonical_records: int


_DETAIL_TYPE_BY_CANONICAL_TYPE: dict[str, type[object]] = {
    "CanonicalOrder": CanonicalOrder,
    "CanonicalPaymentEvent": CanonicalPaymentEvent,
    "CanonicalSettlementBatch": CanonicalSettlementBatch,
    "CanonicalSettlementLine": CanonicalSettlementLine,
    "CanonicalBankTransaction": CanonicalBankTransaction,
}


def _to_run_record(row: CanonicalizationRun) -> CanonicalizationRunRecord:
    return CanonicalizationRunRecord(
        canonicalization_run_id=row.canonicalization_run_id,
        ingestion_run_id=row.ingestion_run_id,
        mapping_version_id=row.mapping_version_id,
        started_at=row.started_at,
        run_status=row.run_status,
        finalized_at=row.finalized_at,
    )


def _select_eligible_records(
    session: Session,
    ingestion_run_id: uuid.UUID,
) -> tuple[EligibleRecord, ...]:
    statement = (
        select(
            ValidationResult.result_id,
            RawSourceRecord.record_id,
            RawSourceRecord.snapshot_id,
            RawSourceRecord.file_id,
            RawSourceRecord.record_ordinal,
            RawSourceRecord.source_row_number,
            RawSourceRecord.cells,
            SourceFile.file_ordinal,
            SourceFile.supplied_file_name,
            SourceFile.source_category,
            SourceFile.extracted_header,
            InputSnapshot.supplied_reference,
        )
        .select_from(ValidationResult)
        .join(
            ProcessingRun,
            and_(
                ValidationResult.run_id == ProcessingRun.run_id,
                ValidationResult.snapshot_id == ProcessingRun.snapshot_id,
            ),
        )
        .join(
            RawSourceRecord,
            and_(
                ValidationResult.snapshot_id == RawSourceRecord.snapshot_id,
                ValidationResult.raw_record_id == RawSourceRecord.record_id,
            ),
        )
        .join(
            SourceFile,
            and_(
                RawSourceRecord.snapshot_id == SourceFile.snapshot_id,
                RawSourceRecord.file_id == SourceFile.file_id,
            ),
        )
        .join(InputSnapshot, InputSnapshot.snapshot_id == ProcessingRun.snapshot_id)
        .where(
            ValidationResult.run_id == ingestion_run_id,
            ValidationResult.subject_kind == "record",
            ValidationResult.outcome == "valid",
            ValidationResult.raw_record_id.is_not(None),
            ProcessingRun.run_status == "finalized",
            ProcessingRun.finalized_at.is_not(None),
        )
        .order_by(
            SourceFile.file_ordinal,
            RawSourceRecord.record_ordinal,
            RawSourceRecord.record_id,
        )
    )
    rows = session.execute(statement).all()
    return tuple(
        EligibleRecord(
            validation_result_id=result_id,
            raw_record_id=record_id,
            snapshot_id=snapshot_id,
            file_id=file_id,
            record_ordinal=record_ordinal,
            source_row_number=source_row_number,
            cells=tuple(cells),
            file_ordinal=file_ordinal,
            file_name=file_name,
            source_category=source_category,
            extracted_header=(tuple(extracted_header) if extracted_header is not None else None),
            snapshot_reference=snapshot_reference,
        )
        for (
            result_id,
            record_id,
            snapshot_id,
            file_id,
            record_ordinal,
            source_row_number,
            cells,
            file_ordinal,
            file_name,
            source_category,
            extracted_header,
            snapshot_reference,
        ) in rows
    )


def _validate_failed_outcome(outcome: TransformationOutcome) -> None:
    if not isinstance(outcome, TransformationOutcome):
        raise TransformationOutcomeIntegrityError("outcome must be a TransformationOutcome")
    if outcome.outcome != "TRANSFORMATION_FAILED":
        raise TransformationOutcomeIntegrityError(
            "failed outcome repository accepts only TRANSFORMATION_FAILED outcomes"
        )
    if outcome.canonical_record_id is not None:
        raise TransformationOutcomeIntegrityError(
            "a TRANSFORMATION_FAILED outcome must not reference a canonical record"
        )
    if outcome.failure_stage not in TRANSFORMATION_FAILURE_STAGES:
        raise TransformationOutcomeIntegrityError(
            "a TRANSFORMATION_FAILED outcome requires an approved failure stage"
        )
    if not outcome.failure_code:
        raise TransformationOutcomeIntegrityError(
            "a TRANSFORMATION_FAILED outcome requires a non-empty failure code"
        )
    if not outcome.failure_message:
        raise TransformationOutcomeIntegrityError(
            "a TRANSFORMATION_FAILED outcome requires a non-empty failure message"
        )


def _validate_success_outcome(outcome: TransformationOutcome) -> None:
    if outcome.canonical_record_id is None:
        raise CanonicalizationFinalizationError(
            f"successful outcome {outcome.outcome_id} has no canonical record"
        )
    if any(
        value is not None
        for value in (
            outcome.failure_stage,
            outcome.failure_code,
            outcome.failure_message,
            outcome.failure_field_name,
            outcome.failure_original_value,
        )
    ):
        raise CanonicalizationFinalizationError(
            f"successful outcome {outcome.outcome_id} carries failure details"
        )


def _validate_failed_outcome_for_finalization(outcome: TransformationOutcome) -> None:
    if outcome.canonical_record_id is not None:
        raise CanonicalizationFinalizationError(
            f"failed outcome {outcome.outcome_id} references a canonical record"
        )
    if outcome.failure_stage not in TRANSFORMATION_FAILURE_STAGES:
        raise CanonicalizationFinalizationError(
            f"failed outcome {outcome.outcome_id} has an invalid failure stage"
        )
    if not outcome.failure_code or not outcome.failure_message:
        raise CanonicalizationFinalizationError(
            f"failed outcome {outcome.outcome_id} is missing failure detail"
        )


class CanonicalizationRepository:
    """Persist canonicalization runs, failure outcomes, and bounded finalization."""

    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory

    def create_run(
        self,
        *,
        ingestion_run_id: uuid.UUID,
        mapping_version_id: uuid.UUID,
        started_at: datetime,
    ) -> CanonicalizationRunRecord:
        """Verify bindings and insert one new RUNNING canonicalization run."""
        with session_scope(self._session_factory) as session:
            ingestion_run = session.get(ProcessingRun, ingestion_run_id)
            if ingestion_run is None:
                raise CanonicalizationRunCreationError(
                    f"ingestion run not found: {ingestion_run_id}"
                )
            if ingestion_run.run_status != "finalized" or ingestion_run.finalized_at is None:
                raise CanonicalizationRunCreationError(
                    f"ingestion run {ingestion_run_id} is not finalized"
                )

            mapping_row = session.get(MappingConfigurationVersion, mapping_version_id)
            if mapping_row is None:
                raise CanonicalizationRunCreationError(
                    f"mapping configuration version not found: {mapping_version_id}"
                )
            verify_mapping_configuration_row(mapping_row)

            row = CanonicalizationRun(
                canonicalization_run_id=uuid.uuid4(),
                ingestion_run_id=ingestion_run_id,
                mapping_version_id=mapping_version_id,
                started_at=started_at,
                run_status="RUNNING",
                finalized_at=None,
            )
            session.add(row)
            session.flush()
            return _to_run_record(row)

    def get_run(
        self,
        canonicalization_run_id: uuid.UUID,
    ) -> CanonicalizationRunRecord | None:
        """Read one canonicalization run by exact identity."""
        with self._session_factory() as session:
            row = session.get(CanonicalizationRun, canonicalization_run_id)
            return _to_run_record(row) if row is not None else None

    def list_runs(self) -> tuple[CanonicalizationRunRecord, ...]:
        """Return every stored canonicalization run, newest first."""
        with self._session_factory() as session:
            rows = session.scalars(
                select(CanonicalizationRun).order_by(
                    CanonicalizationRun.started_at.desc(),
                    CanonicalizationRun.canonicalization_run_id.desc(),
                )
            ).all()
            return tuple(_to_run_record(row) for row in rows)

    def list_runs_for_ingestion_run(
        self,
        ingestion_run_id: uuid.UUID,
    ) -> tuple[CanonicalizationRunRecord, ...]:
        """Return retained canonicalization runs for one ingestion run in start order."""
        with self._session_factory() as session:
            rows = session.scalars(
                select(CanonicalizationRun)
                .where(CanonicalizationRun.ingestion_run_id == ingestion_run_id)
                .order_by(
                    CanonicalizationRun.started_at,
                    CanonicalizationRun.canonicalization_run_id,
                )
            ).all()
            return tuple(_to_run_record(row) for row in rows)

    def summarize_run_counts(self, run: CanonicalizationRunRecord) -> CanonicalizationRunCounts:
        """Count stored transformation outcomes and canonical records for one run.

        Counts come from persisted records. Eligible-record counts are included
        only when the bound ingestion run is finalized. This method does not
        infer a complete or partial success beyond those stored counts.
        """
        with self._session_factory() as session:
            successful = (
                session.scalar(
                    select(func.count())
                    .select_from(TransformationOutcome)
                    .where(
                        TransformationOutcome.canonicalization_run_id
                        == run.canonicalization_run_id,
                        TransformationOutcome.outcome == "CANONICALIZED",
                    )
                )
                or 0
            )
            failed = (
                session.scalar(
                    select(func.count())
                    .select_from(TransformationOutcome)
                    .where(
                        TransformationOutcome.canonicalization_run_id
                        == run.canonicalization_run_id,
                        TransformationOutcome.outcome == "TRANSFORMATION_FAILED",
                    )
                )
                or 0
            )
            canonical = (
                session.scalar(
                    select(func.count())
                    .select_from(CanonicalRecord)
                    .where(CanonicalRecord.canonicalization_run_id == run.canonicalization_run_id)
                )
                or 0
            )
        eligible: int | None
        try:
            eligible = len(self.list_eligible_records(run.ingestion_run_id))
        except EligibilityQueryError:
            eligible = None
        return CanonicalizationRunCounts(
            eligible_records=eligible,
            successful_records=int(successful),
            failed_records=int(failed),
            canonical_records=int(canonical),
        )

    def list_eligible_records(
        self,
        ingestion_run_id: uuid.UUID,
    ) -> tuple[EligibleRecord, ...]:
        """Select exactly the valid record-level results of a finalized ingestion run."""
        with self._session_factory() as session:
            ingestion_run = session.get(ProcessingRun, ingestion_run_id)
            if ingestion_run is None:
                raise EligibilityQueryError(f"ingestion run not found: {ingestion_run_id}")
            if ingestion_run.run_status != "finalized" or ingestion_run.finalized_at is None:
                raise EligibilityQueryError(f"ingestion run {ingestion_run_id} is not finalized")
            return _select_eligible_records(session, ingestion_run_id)

    def insert_failed_outcome(self, *, outcome: TransformationOutcome) -> None:
        """Insert one failed transformation outcome in its own transaction."""
        _validate_failed_outcome(outcome)

        with session_scope(self._session_factory) as session:
            run = session.get(CanonicalizationRun, outcome.canonicalization_run_id)
            if run is None:
                raise CanonicalizationPersistenceError(
                    f"canonicalization run not found: {outcome.canonicalization_run_id}"
                )
            if run.run_status != "RUNNING" or run.finalized_at is not None:
                raise CanonicalizationPersistenceError(
                    f"canonicalization run {run.canonicalization_run_id} is not RUNNING"
                )

            ingestion_run = session.get(ProcessingRun, run.ingestion_run_id)
            if ingestion_run is None:
                raise CanonicalizationPersistenceError(
                    f"ingestion run not found for canonicalization run "
                    f"{run.canonicalization_run_id}"
                )

            validation = session.get(ValidationResult, outcome.ingestion_validation_result_id)
            if validation is None:
                raise TransformationOutcomeIntegrityError(
                    "ingestion validation result not found for failed outcome"
                )
            if (
                validation.run_id != ingestion_run.run_id
                or validation.snapshot_id != ingestion_run.snapshot_id
                or validation.subject_kind != "record"
                or validation.outcome != "valid"
                or validation.raw_record_id != outcome.source_record_id
            ):
                raise TransformationOutcomeIntegrityError(
                    "failed outcome does not reference a valid record-level ingestion "
                    "validation result for the bound ingestion run"
                )

            raw_record = session.get(RawSourceRecord, outcome.source_record_id)
            if raw_record is None or raw_record.snapshot_id != ingestion_run.snapshot_id:
                raise TransformationOutcomeIntegrityError(
                    "failed outcome source record does not belong to the bound snapshot"
                )

            session.add(outcome)
            session.flush()

    def finalize_run(
        self,
        *,
        canonicalization_run_id: uuid.UUID,
        finalized_at: datetime,
    ) -> CanonicalizationFinalization:
        """Verify complete consistent coverage and set one terminal run status."""
        if finalized_at is None:
            raise CanonicalizationFinalizationError("finalized_at must be provided")

        with session_scope(self._session_factory) as session:
            run = session.get(CanonicalizationRun, canonicalization_run_id)
            if run is None:
                raise CanonicalizationFinalizationError(
                    f"canonicalization run not found: {canonicalization_run_id}"
                )
            if run.run_status != "RUNNING" or run.finalized_at is not None:
                raise CanonicalizationFinalizationError(
                    f"canonicalization run {canonicalization_run_id} is not RUNNING"
                )

            ingestion_run = session.get(ProcessingRun, run.ingestion_run_id)
            if ingestion_run is None:
                raise CanonicalizationFinalizationError(
                    f"ingestion run not found for canonicalization run "
                    f"{canonicalization_run_id}"
                )
            if ingestion_run.run_status != "finalized" or ingestion_run.finalized_at is None:
                raise CanonicalizationFinalizationError(
                    f"ingestion run {ingestion_run.run_id} is not finalized"
                )

            eligible_records = _select_eligible_records(session, run.ingestion_run_id)
            eligible_by_source = {
                record.raw_record_id: record.validation_result_id for record in eligible_records
            }
            if len(eligible_by_source) != len(eligible_records):
                raise CanonicalizationFinalizationError(
                    "eligible record set contains duplicate raw source records"
                )

            outcomes = session.scalars(
                select(TransformationOutcome).where(
                    TransformationOutcome.canonicalization_run_id == run.canonicalization_run_id
                )
            ).all()
            outcomes_by_source: dict[uuid.UUID, TransformationOutcome] = {}
            successful_outcomes: list[TransformationOutcome] = []
            failed_outcomes: list[TransformationOutcome] = []
            for outcome in outcomes:
                source_record_id = outcome.source_record_id
                if source_record_id in outcomes_by_source:
                    raise CanonicalizationFinalizationError(
                        f"multiple outcomes exist for source record {source_record_id}"
                    )
                if source_record_id not in eligible_by_source:
                    raise CanonicalizationFinalizationError(
                        f"outcome exists for non-eligible source record {source_record_id}"
                    )
                if outcome.ingestion_validation_result_id != eligible_by_source[source_record_id]:
                    raise CanonicalizationFinalizationError(
                        f"outcome for source record {source_record_id} does not reference "
                        "its eligible validation result"
                    )
                outcomes_by_source[source_record_id] = outcome
                if outcome.outcome == "CANONICALIZED":
                    _validate_success_outcome(outcome)
                    successful_outcomes.append(outcome)
                elif outcome.outcome == "TRANSFORMATION_FAILED":
                    _validate_failed_outcome_for_finalization(outcome)
                    failed_outcomes.append(outcome)
                else:
                    raise CanonicalizationFinalizationError(
                        f"outcome {outcome.outcome_id} has unsupported outcome value "
                        f"{outcome.outcome!r}"
                    )

            expected_sources = set(eligible_by_source)
            actual_sources = set(outcomes_by_source)
            if actual_sources != expected_sources:
                missing = sorted(str(value) for value in expected_sources - actual_sources)
                extra = sorted(str(value) for value in actual_sources - expected_sources)
                raise CanonicalizationFinalizationError(
                    "canonicalization run outcomes do not cover the eligible record set "
                    f"exactly (missing={missing}, extra={extra})"
                )

            roots = session.scalars(
                select(CanonicalRecord).where(
                    CanonicalRecord.canonicalization_run_id == run.canonicalization_run_id
                )
            ).all()
            roots_by_id = {root.canonical_record_id: root for root in roots}
            if len(roots_by_id) != len(roots):
                raise CanonicalizationFinalizationError(
                    "canonicalization run contains duplicate canonical record identities"
                )

            successful_record_ids = {outcome.canonical_record_id for outcome in successful_outcomes}
            if set(roots_by_id) != successful_record_ids:
                raise CanonicalizationFinalizationError(
                    "canonical records do not match successful outcomes exactly"
                )

            for outcome in successful_outcomes:
                canonical_record_id = outcome.canonical_record_id
                assert canonical_record_id is not None
                root = roots_by_id.get(canonical_record_id)
                if root is None:
                    raise CanonicalizationFinalizationError(
                        f"successful outcome {outcome.outcome_id} has no canonical record"
                    )
                if (
                    root.source_record_id != outcome.source_record_id
                    or root.ingestion_validation_result_id != outcome.ingestion_validation_result_id
                ):
                    raise CanonicalizationFinalizationError(
                        f"canonical record {canonical_record_id} lineage does not match "
                        f"outcome {outcome.outcome_id}"
                    )
                if root.canonical_record_type not in CANONICAL_RECORD_TYPES:
                    raise CanonicalizationFinalizationError(
                        f"canonical record {canonical_record_id} has unsupported type"
                    )
                detail_type = _DETAIL_TYPE_BY_CANONICAL_TYPE[root.canonical_record_type]
                detail = session.get(detail_type, canonical_record_id)
                if detail is None:
                    raise CanonicalizationFinalizationError(
                        f"canonical record {canonical_record_id} has no matching typed detail"
                    )
                detail_record_type = getattr(detail, "canonical_record_type", None)
                if detail_record_type != root.canonical_record_type:
                    raise CanonicalizationFinalizationError(
                        f"canonical record {canonical_record_id} typed detail does not "
                        "match its root type"
                    )

            eligible_count = len(eligible_records)
            success_count = len(successful_outcomes)
            failure_count = len(failed_outcomes)
            canonical_record_count = len(roots)
            if success_count + failure_count != eligible_count:
                raise CanonicalizationFinalizationError(
                    "outcome counts do not equal the eligible record count"
                )
            if canonical_record_count != success_count:
                raise CanonicalizationFinalizationError(
                    "canonical record count does not equal successful outcome count"
                )

            if eligible_count == 0 or failure_count == 0:
                final_status = "COMPLETED"
            elif success_count > 0:
                final_status = "PARTIALLY_COMPLETED"
            else:
                final_status = "FAILED"

            run.run_status = final_status
            run.finalized_at = finalized_at
            session.flush()

            return CanonicalizationFinalization(
                canonicalization_run_id=run.canonicalization_run_id,
                ingestion_run_id=run.ingestion_run_id,
                mapping_version_id=run.mapping_version_id,
                run_status=final_status,
                finalized_at=finalized_at,
                eligible_records=eligible_count,
                successful_records=success_count,
                failed_records=failure_count,
                canonical_records=canonical_record_count,
            )


__all__ = [
    "CanonicalizationFinalization",
    "CanonicalizationFinalizationError",
    "CanonicalizationPersistenceError",
    "CanonicalizationRepository",
    "CanonicalizationRunCreationError",
    "CanonicalizationRunCounts",
    "CanonicalizationRunRecord",
    "EligibilityQueryError",
    "EligibleRecord",
    "TransformationOutcomeIntegrityError",
]
