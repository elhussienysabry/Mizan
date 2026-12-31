"""Atomic persistence for technical stage outcomes and technical conditions.

The repository validates that every referenced subject belongs to the matching
run context, resolves or reuses one shared `reference_target` row, and writes
one append-only record inside one transaction under the matching-run parent
lock. It never modifies matching outcomes, financial conditions, exceptions,
evidence packets, canonical records, or source records.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from mizan.domain.technical_processing.contracts import (
    STAGE_SCOPE_KINDS,
    ProcessingOutcome,
    StageName,
    StageProcessingOutcome,
    TechnicalProcessingCondition,
    TechnicalProcessingContractError,
    TechnicalScopeKind,
)
from mizan.infrastructure.database.engine import session_scope
from mizan.infrastructure.database.models.canonical import CanonicalRecord
from mizan.infrastructure.database.models.ingestion import (
    RawSourceRecord,
    SourceFile,
    ValidationResult,
)
from mizan.infrastructure.database.models.matching import (
    ComparisonUnit,
    MatchingRun,
    ReferenceTarget,
)
from mizan.infrastructure.database.models.technical_processing import (
    RunStageOutcome as RunStageOutcomeModel,
)
from mizan.infrastructure.database.models.technical_processing import (
    TechnicalProcessingCondition as TechnicalProcessingConditionModel,
)


class TechnicalProcessingPersistenceError(RuntimeError):
    """Base error for technical processing persistence and reads."""


class TechnicalProcessingIntegrityError(TechnicalProcessingPersistenceError):
    """Raised when technical data violates a supported integrity invariant."""


class TechnicalProcessingStateError(TechnicalProcessingPersistenceError):
    """Raised when the matching run or referenced subject is missing."""


@dataclass(frozen=True)
class RecordedStageOutcome:
    """Result of one idempotent stage-outcome recording request."""

    outcome: StageProcessingOutcome
    reused_existing: bool


@dataclass(frozen=True)
class RecordedTechnicalCondition:
    """Result of one idempotent technical-condition recording request."""

    condition: TechnicalProcessingCondition
    reused_existing: bool


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise TechnicalProcessingIntegrityError(message)


def _require_uuid(value: uuid.UUID, field_name: str) -> None:
    _require(isinstance(value, uuid.UUID), f"{field_name} must be a UUID")


def _require_timezone(value: datetime, field_name: str) -> None:
    _require(
        isinstance(value, datetime) and value.tzinfo is not None,
        f"{field_name} must carry a time zone",
    )


def _coerce_stage(value: StageName | str) -> StageName:
    if isinstance(value, StageName):
        return value
    try:
        return StageName(value)
    except ValueError as exc:
        raise TechnicalProcessingIntegrityError(f"unsupported stage name: {value!r}") from exc


def _coerce_scope(value: TechnicalScopeKind | str) -> TechnicalScopeKind:
    if isinstance(value, TechnicalScopeKind):
        return value
    try:
        return TechnicalScopeKind(value)
    except ValueError as exc:
        raise TechnicalProcessingIntegrityError(
            f"unsupported technical scope kind: {value!r}"
        ) from exc


def _coerce_outcome(value: ProcessingOutcome | str) -> ProcessingOutcome:
    if isinstance(value, ProcessingOutcome):
        return value
    try:
        return ProcessingOutcome(value)
    except ValueError as exc:
        raise TechnicalProcessingIntegrityError(
            f"unsupported processing outcome: {value!r}"
        ) from exc


def _resolve_subject_target(
    session: Session,
    *,
    run: MatchingRun,
    subject_kind: TechnicalScopeKind,
    subject_id: uuid.UUID,
) -> uuid.UUID:
    """Validate subject ownership and return one existing or new target identity."""
    if subject_kind is TechnicalScopeKind.SOURCE_FILE:
        source_file = session.get(SourceFile, subject_id)
        _require(source_file is not None, f"source file not found: {subject_id}")
        assert source_file is not None
        _require(
            source_file.snapshot_id == run.snapshot_id,
            "source file does not belong to the matching run snapshot",
        )
        target = session.scalars(
            select(ReferenceTarget).where(
                ReferenceTarget.target_kind == subject_kind.value,
                ReferenceTarget.source_file_id == subject_id,
            )
        ).first()
        if target is not None:
            return target.target_id
        target = ReferenceTarget(
            target_id=uuid.uuid4(),
            target_kind=subject_kind.value,
            source_file_id=subject_id,
        )
    elif subject_kind is TechnicalScopeKind.RAW_SOURCE_RECORD:
        raw_record = session.get(RawSourceRecord, subject_id)
        _require(raw_record is not None, f"raw source record not found: {subject_id}")
        assert raw_record is not None
        _require(
            raw_record.snapshot_id == run.snapshot_id,
            "raw source record does not belong to the matching run snapshot",
        )
        target = session.scalars(
            select(ReferenceTarget).where(
                ReferenceTarget.target_kind == subject_kind.value,
                ReferenceTarget.raw_source_record_id == subject_id,
            )
        ).first()
        if target is not None:
            return target.target_id
        target = ReferenceTarget(
            target_id=uuid.uuid4(),
            target_kind=subject_kind.value,
            raw_source_record_id=subject_id,
        )
    elif subject_kind is TechnicalScopeKind.VALIDATION_RESULT:
        validation = session.get(ValidationResult, subject_id)
        _require(
            validation is not None,
            f"validation result not found: {subject_id}",
        )
        assert validation is not None
        _require(
            validation.run_id == run.ingestion_run_id and validation.snapshot_id == run.snapshot_id,
            "validation result does not belong to the matching run context",
        )
        target = session.scalars(
            select(ReferenceTarget).where(
                ReferenceTarget.target_kind == subject_kind.value,
                ReferenceTarget.validation_result_id == subject_id,
            )
        ).first()
        if target is not None:
            return target.target_id
        target = ReferenceTarget(
            target_id=uuid.uuid4(),
            target_kind=subject_kind.value,
            validation_result_id=subject_id,
        )
    elif subject_kind is TechnicalScopeKind.CANONICAL_RECORD:
        canonical = session.get(CanonicalRecord, subject_id)
        _require(
            canonical is not None,
            f"canonical record not found: {subject_id}",
        )
        assert canonical is not None
        _require(
            canonical.canonicalization_run_id == run.canonicalization_run_id,
            "canonical record does not belong to the matching run canonicalization context",
        )
        target = session.scalars(
            select(ReferenceTarget).where(
                ReferenceTarget.target_kind == subject_kind.value,
                ReferenceTarget.canonical_record_id == subject_id,
            )
        ).first()
        if target is not None:
            return target.target_id
        target = ReferenceTarget(
            target_id=uuid.uuid4(),
            target_kind=subject_kind.value,
            canonical_record_id=subject_id,
        )
    elif subject_kind is TechnicalScopeKind.COMPARISON_UNIT:
        unit = session.get(ComparisonUnit, subject_id)
        _require(unit is not None, f"comparison unit not found: {subject_id}")
        assert unit is not None
        _require(
            unit.matching_run_id == run.matching_run_id,
            "comparison unit does not belong to the matching run",
        )
        target = session.scalars(
            select(ReferenceTarget).where(
                ReferenceTarget.target_kind == subject_kind.value,
                ReferenceTarget.comparison_unit_id == subject_id,
            )
        ).first()
        if target is not None:
            return target.target_id
        target = ReferenceTarget(
            target_id=uuid.uuid4(),
            target_kind=subject_kind.value,
            comparison_unit_id=subject_id,
        )
    else:
        _require(
            subject_id == run.matching_run_id,
            "run subject target must equal the matching run identity",
        )
        target = session.scalars(
            select(ReferenceTarget).where(
                ReferenceTarget.target_kind == subject_kind.value,
                ReferenceTarget.matching_run_id == subject_id,
            )
        ).first()
        if target is not None:
            return target.target_id
        target = ReferenceTarget(
            target_id=uuid.uuid4(),
            target_kind=subject_kind.value,
            matching_run_id=subject_id,
        )
    session.add(target)
    session.flush()
    return target.target_id


def _stage_outcome_to_contract(row: RunStageOutcomeModel) -> StageProcessingOutcome:
    try:
        return StageProcessingOutcome(
            stage_outcome_id=row.stage_outcome_id,
            matching_run_id=row.matching_run_id,
            stage_name=StageName(row.stage_name),
            subject_target_id=row.subject_target_id,
            processing_outcome=ProcessingOutcome(row.processing_outcome),
            reason_code=row.reason_code,
            unresolved_marker=row.unresolved_marker,
            recorded_at=row.recorded_at,
        )
    except (ValueError, TechnicalProcessingContractError) as exc:
        raise TechnicalProcessingIntegrityError(
            f"stored stage outcome violates a technical contract: {exc}"
        ) from exc


def _technical_condition_to_contract(
    row: TechnicalProcessingConditionModel,
) -> TechnicalProcessingCondition:
    try:
        return TechnicalProcessingCondition(
            condition_id=row.condition_id,
            matching_run_id=row.matching_run_id,
            subject_target_id=row.subject_target_id,
            scope_kind=TechnicalScopeKind(row.scope_kind),
            condition_code=row.condition_code,
            unresolved_marker=row.unresolved_marker,
            recorded_at=row.recorded_at,
        )
    except (ValueError, TechnicalProcessingContractError) as exc:
        raise TechnicalProcessingIntegrityError(
            f"stored technical condition violates a technical contract: {exc}"
        ) from exc


class TechnicalProcessingRepository:
    """Record and read technical stage outcomes and technical conditions."""

    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory

    def record_stage_outcome(
        self,
        *,
        matching_run_id: uuid.UUID,
        stage_name: StageName | str,
        subject_kind: TechnicalScopeKind | str,
        subject_id: uuid.UUID,
        processing_outcome: ProcessingOutcome | str,
        recorded_at: datetime,
        stage_outcome_id: uuid.UUID | None = None,
        reason_code: str | None = None,
        unresolved_marker: str | None = None,
    ) -> RecordedStageOutcome:
        """Record one stage outcome idempotently per run, stage, and subject."""
        _require_uuid(matching_run_id, "matching_run_id")
        _require_uuid(subject_id, "subject_id")
        _require_timezone(recorded_at, "recorded_at")
        if stage_outcome_id is not None:
            _require_uuid(stage_outcome_id, "stage_outcome_id")
        stage = _coerce_stage(stage_name)
        scope = _coerce_scope(subject_kind)
        outcome = _coerce_outcome(processing_outcome)
        _require(
            scope in STAGE_SCOPE_KINDS[stage],
            f"subject scope {scope.value!r} is not valid for stage {stage.value!r}",
        )

        with session_scope(self._session_factory) as session:
            run = session.scalars(
                select(MatchingRun)
                .where(MatchingRun.matching_run_id == matching_run_id)
                .with_for_update()
            ).one_or_none()
            if run is None:
                raise TechnicalProcessingStateError(f"matching run not found: {matching_run_id}")
            target_id = _resolve_subject_target(
                session,
                run=run,
                subject_kind=scope,
                subject_id=subject_id,
            )
            existing = session.scalars(
                select(RunStageOutcomeModel).where(
                    RunStageOutcomeModel.matching_run_id == run.matching_run_id,
                    RunStageOutcomeModel.stage_name == stage.value,
                    RunStageOutcomeModel.subject_target_id == target_id,
                )
            ).one_or_none()
            if existing is not None:
                existing_contract = _stage_outcome_to_contract(existing)
                _require(
                    existing_contract.processing_outcome is outcome
                    and existing_contract.reason_code == reason_code
                    and existing_contract.unresolved_marker == unresolved_marker,
                    "a stage outcome already exists for this run, stage, and subject "
                    "with different values",
                )
                return RecordedStageOutcome(
                    outcome=existing_contract,
                    reused_existing=True,
                )

            resolved_id = stage_outcome_id or uuid.uuid4()
            if stage_outcome_id is not None:
                _require(
                    session.get(RunStageOutcomeModel, stage_outcome_id) is None,
                    f"stage outcome identity already exists: {stage_outcome_id}",
                )
            try:
                contract = StageProcessingOutcome(
                    stage_outcome_id=resolved_id,
                    matching_run_id=run.matching_run_id,
                    stage_name=stage,
                    subject_target_id=target_id,
                    processing_outcome=outcome,
                    reason_code=reason_code,
                    unresolved_marker=unresolved_marker,
                    recorded_at=recorded_at,
                )
            except TechnicalProcessingContractError as exc:
                raise TechnicalProcessingIntegrityError(str(exc)) from exc

            session.add(
                RunStageOutcomeModel(
                    stage_outcome_id=contract.stage_outcome_id,
                    matching_run_id=contract.matching_run_id,
                    stage_name=contract.stage_name.value,
                    subject_target_id=contract.subject_target_id,
                    processing_outcome=contract.processing_outcome.value,
                    reason_code=contract.reason_code,
                    unresolved_marker=contract.unresolved_marker,
                    recorded_at=contract.recorded_at,
                )
            )
            session.flush()
            return RecordedStageOutcome(outcome=contract, reused_existing=False)

    def record_technical_condition(
        self,
        *,
        matching_run_id: uuid.UUID,
        subject_kind: TechnicalScopeKind | str,
        subject_id: uuid.UUID,
        recorded_at: datetime,
        condition_id: uuid.UUID | None = None,
        condition_code: str | None = None,
        unresolved_marker: str | None = None,
    ) -> RecordedTechnicalCondition:
        """Record one technical condition; an explicit condition_id is idempotent."""
        _require_uuid(matching_run_id, "matching_run_id")
        _require_uuid(subject_id, "subject_id")
        _require_timezone(recorded_at, "recorded_at")
        if condition_id is not None:
            _require_uuid(condition_id, "condition_id")
        scope = _coerce_scope(subject_kind)

        with session_scope(self._session_factory) as session:
            run = session.scalars(
                select(MatchingRun)
                .where(MatchingRun.matching_run_id == matching_run_id)
                .with_for_update()
            ).one_or_none()
            if run is None:
                raise TechnicalProcessingStateError(f"matching run not found: {matching_run_id}")
            target_id = _resolve_subject_target(
                session,
                run=run,
                subject_kind=scope,
                subject_id=subject_id,
            )
            if condition_id is not None:
                existing = session.get(TechnicalProcessingConditionModel, condition_id)
                if existing is not None:
                    existing_contract = _technical_condition_to_contract(existing)
                    _require(
                        existing_contract.matching_run_id == run.matching_run_id
                        and existing_contract.subject_target_id == target_id
                        and existing_contract.scope_kind is scope
                        and existing_contract.condition_code == condition_code
                        and existing_contract.unresolved_marker == unresolved_marker,
                        "technical condition identity already exists with different values",
                    )
                    return RecordedTechnicalCondition(
                        condition=existing_contract,
                        reused_existing=True,
                    )

            resolved_id = condition_id or uuid.uuid4()
            try:
                contract = TechnicalProcessingCondition(
                    condition_id=resolved_id,
                    matching_run_id=run.matching_run_id,
                    subject_target_id=target_id,
                    scope_kind=scope,
                    condition_code=condition_code,
                    unresolved_marker=unresolved_marker,
                    recorded_at=recorded_at,
                )
            except TechnicalProcessingContractError as exc:
                raise TechnicalProcessingIntegrityError(str(exc)) from exc

            session.add(
                TechnicalProcessingConditionModel(
                    condition_id=contract.condition_id,
                    matching_run_id=contract.matching_run_id,
                    subject_target_id=contract.subject_target_id,
                    scope_kind=contract.scope_kind.value,
                    condition_code=contract.condition_code,
                    unresolved_marker=contract.unresolved_marker,
                    recorded_at=contract.recorded_at,
                )
            )
            session.flush()
            return RecordedTechnicalCondition(
                condition=contract,
                reused_existing=False,
            )

    def get_stage_outcome(self, stage_outcome_id: uuid.UUID) -> StageProcessingOutcome | None:
        """Read one stage outcome by identity."""
        _require_uuid(stage_outcome_id, "stage_outcome_id")
        with self._session_factory() as session:
            row = session.get(RunStageOutcomeModel, stage_outcome_id)
            if row is None:
                return None
            return _stage_outcome_to_contract(row)

    def list_stage_outcomes(
        self,
        *,
        matching_run_id: uuid.UUID | None = None,
        stage_name: StageName | str | None = None,
        subject_target_id: uuid.UUID | None = None,
    ) -> tuple[StageProcessingOutcome, ...]:
        """Read stage outcomes filtered by exact run, stage, or subject target."""
        if matching_run_id is not None:
            _require_uuid(matching_run_id, "matching_run_id")
        if subject_target_id is not None:
            _require_uuid(subject_target_id, "subject_target_id")
        stage = _coerce_stage(stage_name) if stage_name is not None else None
        with self._session_factory() as session:
            statement = select(RunStageOutcomeModel)
            if matching_run_id is not None:
                statement = statement.where(RunStageOutcomeModel.matching_run_id == matching_run_id)
            if stage is not None:
                statement = statement.where(RunStageOutcomeModel.stage_name == stage.value)
            if subject_target_id is not None:
                statement = statement.where(
                    RunStageOutcomeModel.subject_target_id == subject_target_id
                )
            rows = list(
                session.scalars(
                    statement.order_by(
                        RunStageOutcomeModel.matching_run_id,
                        RunStageOutcomeModel.stage_name,
                        RunStageOutcomeModel.subject_target_id,
                        RunStageOutcomeModel.stage_outcome_id,
                    )
                ).all()
            )
            return tuple(_stage_outcome_to_contract(row) for row in rows)

    def get_technical_condition(
        self, condition_id: uuid.UUID
    ) -> TechnicalProcessingCondition | None:
        """Read one technical condition by identity."""
        _require_uuid(condition_id, "condition_id")
        with self._session_factory() as session:
            row = session.get(TechnicalProcessingConditionModel, condition_id)
            if row is None:
                return None
            return _technical_condition_to_contract(row)

    def list_technical_conditions(
        self,
        *,
        matching_run_id: uuid.UUID | None = None,
        subject_target_id: uuid.UUID | None = None,
        scope_kind: TechnicalScopeKind | str | None = None,
    ) -> tuple[TechnicalProcessingCondition, ...]:
        """Read technical conditions filtered by exact run, subject target, or scope."""
        if matching_run_id is not None:
            _require_uuid(matching_run_id, "matching_run_id")
        if subject_target_id is not None:
            _require_uuid(subject_target_id, "subject_target_id")
        scope = _coerce_scope(scope_kind) if scope_kind is not None else None
        with self._session_factory() as session:
            statement = select(TechnicalProcessingConditionModel)
            if matching_run_id is not None:
                statement = statement.where(
                    TechnicalProcessingConditionModel.matching_run_id == matching_run_id
                )
            if subject_target_id is not None:
                statement = statement.where(
                    TechnicalProcessingConditionModel.subject_target_id == subject_target_id
                )
            if scope is not None:
                statement = statement.where(
                    TechnicalProcessingConditionModel.scope_kind == scope.value
                )
            rows = list(
                session.scalars(
                    statement.order_by(
                        TechnicalProcessingConditionModel.matching_run_id,
                        TechnicalProcessingConditionModel.scope_kind,
                        TechnicalProcessingConditionModel.subject_target_id,
                        TechnicalProcessingConditionModel.condition_id,
                    )
                ).all()
            )
            return tuple(_technical_condition_to_contract(row) for row in rows)


__all__ = [
    "RecordedStageOutcome",
    "RecordedTechnicalCondition",
    "TechnicalProcessingIntegrityError",
    "TechnicalProcessingPersistenceError",
    "TechnicalProcessingRepository",
    "TechnicalProcessingStateError",
]
