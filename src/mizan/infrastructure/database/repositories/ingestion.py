"""Insert-only repositories for the approved ingestion persistence layer.

Source evidence (input snapshots, source files, raw source records), configuration
versions, validation results, and technical conditions are only inserted or read.
The only update performed here is the bounded lifecycle transition of a processing
run from open to finalized. There are no update or delete operations for evidence
or recorded outcomes.
"""

from __future__ import annotations

import copy
import hashlib
import uuid
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import and_, select
from sqlalchemy.orm import Session, sessionmaker

from mizan.infrastructure.database.engine import session_scope
from mizan.infrastructure.database.models.ingestion import (
    InputSnapshot,
    ProcessingRun,
    RawSourceRecord,
    RuleConfigurationVersion,
    SourceFile,
    TechnicalCondition,
    ValidationResult,
)


class IngestionPersistenceError(RuntimeError):
    """Raised when a persistence operation violates ingestion persistence rules."""


class EvidenceIntegrityError(IngestionPersistenceError):
    """Raised when preserved file bytes and their recorded integrity metadata disagree."""


class RunStateError(IngestionPersistenceError):
    """Raised when a run is missing or a lifecycle transition is not allowed."""


@dataclass(frozen=True)
class NewRawRecord:
    """One raw source record to preserve inside a newly declared snapshot."""

    record_ordinal: int
    source_row_number: int
    cells: tuple[str, ...]


@dataclass(frozen=True)
class NewSourceFile:
    """One supplied file occurrence to preserve inside a newly declared snapshot."""

    supplied_file_name: str
    source_category: str | None
    file_content: bytes | None
    size_bytes: int | None
    sha256: str | None
    extracted_header: tuple[str, ...] | None
    records: tuple[NewRawRecord, ...] = ()


@dataclass(frozen=True)
class NewCondition:
    """One structured technical issue or observation to insert."""

    finding_kind: str
    stage: str
    code: str
    message: str
    file_name_context: str | None = None
    source_row_number: int | None = None
    source_record_number: int | None = None
    field_name: str | None = None
    original_value: str | None = None
    related_record_id: uuid.UUID | None = None
    related_source_row_number: int | None = None


@dataclass(frozen=True)
class FileValidationInput:
    """File-level validation outcome and its technical conditions."""

    outcome: str
    conditions: tuple[NewCondition, ...] = ()


@dataclass(frozen=True)
class RecordValidationInput:
    """Record-level validation outcome and its technical conditions."""

    raw_record_id: uuid.UUID
    outcome: str
    conditions: tuple[NewCondition, ...] = ()


@dataclass(frozen=True)
class PreservedRawRecord:
    """Read view of one preserved raw source record."""

    record_id: uuid.UUID
    snapshot_id: uuid.UUID
    file_id: uuid.UUID
    record_ordinal: int
    source_row_number: int
    cells: tuple[str, ...]


@dataclass(frozen=True)
class PreservedSourceFile:
    """Read view of one preserved source file and its extracted raw records."""

    file_id: uuid.UUID
    snapshot_id: uuid.UUID
    file_ordinal: int
    supplied_file_name: str
    source_category: str | None
    file_content: bytes | None
    size_bytes: int | None
    sha256: str | None
    extracted_header: tuple[str, ...] | None
    records: tuple[PreservedRawRecord, ...]


@dataclass(frozen=True)
class PreservedSnapshot:
    """Read view of one input snapshot with its complete preserved evidence."""

    snapshot_id: uuid.UUID
    declared_at: datetime
    supplied_reference: str | None
    period_context: dict[str, object] | None
    files: tuple[PreservedSourceFile, ...]


@dataclass(frozen=True)
class RuleConfigurationVersionRecord:
    """Read view of an immutable configuration version."""

    rule_version_id: uuid.UUID
    version_label: str
    configuration_format_version: str
    definition_payload: dict[str, object]
    provisional_label: str | None
    declared_at: datetime


@dataclass(frozen=True)
class ProcessingRunRecord:
    """Read view of one processing run and its bounded lifecycle state."""

    run_id: uuid.UUID
    snapshot_id: uuid.UUID
    rule_version_id: uuid.UUID
    started_at: datetime
    run_status: str
    finalized_at: datetime | None


@dataclass(frozen=True)
class IngestionRunListRecord:
    """Operator catalogue view of one ingestion run and its readable labels."""

    run_id: uuid.UUID
    snapshot_id: uuid.UUID
    snapshot_reference: str | None
    rule_version_id: uuid.UUID
    rule_version_label: str
    started_at: datetime
    run_status: str
    finalized_at: datetime | None


@dataclass(frozen=True)
class ValidationResultRecord:
    """Read view of one run-scoped validation result."""

    result_id: uuid.UUID
    run_id: uuid.UUID
    snapshot_id: uuid.UUID
    subject_kind: str
    source_file_id: uuid.UUID | None
    raw_record_id: uuid.UUID | None
    outcome: str
    recorded_at: datetime


@dataclass(frozen=True)
class TechnicalConditionRecord:
    """Read view of one structured technical condition."""

    condition_id: uuid.UUID
    run_id: uuid.UUID
    snapshot_id: uuid.UUID
    validation_result_id: uuid.UUID | None
    finding_kind: str
    stage: str
    code: str
    message: str
    file_name_context: str | None
    source_row_number: int | None
    source_record_number: int | None
    field_name: str | None
    original_value: str | None
    related_record_id: uuid.UUID | None
    related_source_row_number: int | None
    recorded_at: datetime


def _verified_write_content(file: NewSourceFile) -> bytes | None:
    """Verify integrity metadata before persisting bytes; never invent metadata."""
    if file.file_content is None:
        if file.size_bytes is not None or file.sha256 is not None:
            raise EvidenceIntegrityError(
                "size_bytes and sha256 must be NULL when file_content is unavailable"
            )
        if file.records:
            raise EvidenceIntegrityError(
                "raw records cannot be preserved when file_content is unavailable"
            )
        return None

    content = bytes(file.file_content)
    if file.size_bytes != len(content):
        raise EvidenceIntegrityError("size_bytes does not match preserved file_content")
    expected_digest = file.sha256
    actual_digest = hashlib.sha256(content).hexdigest()
    if expected_digest is None or expected_digest != actual_digest:
        raise EvidenceIntegrityError("sha256 does not match preserved file_content")
    return content


def _validate_new_records(file: NewSourceFile) -> None:
    seen_ordinals: set[int] = set()
    for record in file.records:
        if record.record_ordinal <= 0:
            raise IngestionPersistenceError("record_ordinal must be positive")
        if record.source_row_number <= 0:
            raise IngestionPersistenceError("source_row_number must be positive")
        if record.record_ordinal in seen_ordinals:
            raise IngestionPersistenceError(
                f"duplicate record_ordinal {record.record_ordinal} in a source file"
            )
        seen_ordinals.add(record.record_ordinal)


def _verified_read_content(row: SourceFile) -> bytes | None:
    """Verify preserved bytes against recorded size and SHA-256 on read."""
    content = row.file_content
    if content is None:
        if row.size_bytes is not None or row.sha256 is not None:
            raise EvidenceIntegrityError(
                f"source file {row.file_id} has metadata without preserved file_content"
            )
        return None

    data = bytes(content)
    if row.size_bytes != len(data):
        raise EvidenceIntegrityError(
            f"source file {row.file_id} size_bytes does not match preserved content"
        )
    actual_digest = hashlib.sha256(data).hexdigest()
    if row.sha256 != actual_digest:
        raise EvidenceIntegrityError(
            f"source file {row.file_id} sha256 does not match preserved content"
        )
    return data


def _to_raw_record_record(row: RawSourceRecord) -> PreservedRawRecord:
    return PreservedRawRecord(
        record_id=row.record_id,
        snapshot_id=row.snapshot_id,
        file_id=row.file_id,
        record_ordinal=row.record_ordinal,
        source_row_number=row.source_row_number,
        cells=tuple(row.cells),
    )


def _to_source_file_record(
    row: SourceFile,
    records: Sequence[RawSourceRecord],
) -> PreservedSourceFile:
    content = _verified_read_content(row)
    header = tuple(row.extracted_header) if row.extracted_header is not None else None
    return PreservedSourceFile(
        file_id=row.file_id,
        snapshot_id=row.snapshot_id,
        file_ordinal=row.file_ordinal,
        supplied_file_name=row.supplied_file_name,
        source_category=row.source_category,
        file_content=content,
        size_bytes=row.size_bytes,
        sha256=row.sha256,
        extracted_header=header,
        records=tuple(_to_raw_record_record(record) for record in records),
    )


def _to_run_record(row: ProcessingRun) -> ProcessingRunRecord:
    return ProcessingRunRecord(
        run_id=row.run_id,
        snapshot_id=row.snapshot_id,
        rule_version_id=row.rule_version_id,
        started_at=row.started_at,
        run_status=row.run_status,
        finalized_at=row.finalized_at,
    )


def _to_rule_configuration_version_record(
    row: RuleConfigurationVersion,
) -> RuleConfigurationVersionRecord:
    return RuleConfigurationVersionRecord(
        rule_version_id=row.rule_version_id,
        version_label=row.version_label,
        configuration_format_version=row.configuration_format_version,
        definition_payload=copy.deepcopy(row.definition_payload),
        provisional_label=row.provisional_label,
        declared_at=row.declared_at,
    )


def _build_condition(
    *,
    condition_id: uuid.UUID,
    run_id: uuid.UUID,
    snapshot_id: uuid.UUID,
    validation_result_id: uuid.UUID | None,
    condition: NewCondition,
    recorded_at: datetime,
) -> TechnicalCondition:
    return TechnicalCondition(
        condition_id=condition_id,
        run_id=run_id,
        snapshot_id=snapshot_id,
        validation_result_id=validation_result_id,
        finding_kind=condition.finding_kind,
        stage=condition.stage,
        code=condition.code,
        message=condition.message,
        file_name_context=condition.file_name_context,
        source_row_number=condition.source_row_number,
        source_record_number=condition.source_record_number,
        field_name=condition.field_name,
        original_value=condition.original_value,
        related_record_id=condition.related_record_id,
        related_source_row_number=condition.related_source_row_number,
        recorded_at=recorded_at,
    )


class IngestionRepository:
    """Repository for the seven approved ingestion persistence relations."""

    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory

    def insert_rule_configuration_version(
        self,
        *,
        version_label: str,
        configuration_format_version: str,
        definition_payload: Mapping[str, object],
        provisional_label: str | None,
        declared_at: datetime,
    ) -> uuid.UUID:
        """Explicitly insert a new immutable ingestion/validation configuration version."""
        rule_version_id = uuid.uuid4()
        with session_scope(self._session_factory) as session:
            session.add(
                RuleConfigurationVersion(
                    rule_version_id=rule_version_id,
                    version_label=version_label,
                    configuration_format_version=configuration_format_version,
                    definition_payload=copy.deepcopy(dict(definition_payload)),
                    provisional_label=provisional_label,
                    declared_at=declared_at,
                )
            )
            session.flush()
        return rule_version_id

    def insert_snapshot(
        self,
        *,
        declared_at: datetime,
        supplied_reference: str | None,
        period_context: Mapping[str, object] | None,
        files: Sequence[NewSourceFile],
    ) -> uuid.UUID:
        """Atomically declare one new snapshot with its files and raw records.

        Every call creates a distinct snapshot. No deduplication or reuse by name,
        hash, or any other identity is performed.
        """
        prepared: list[tuple[int, NewSourceFile, bytes | None, list[uuid.UUID]]] = []
        for file_ordinal, file in enumerate(files, start=1):
            content = _verified_write_content(file)
            _validate_new_records(file)
            record_ids = [uuid.uuid4() for _ in file.records]
            prepared.append((file_ordinal, file, content, record_ids))

        snapshot_id = uuid.uuid4()
        period = copy.deepcopy(dict(period_context)) if period_context is not None else None
        with session_scope(self._session_factory) as session:
            session.add(
                InputSnapshot(
                    snapshot_id=snapshot_id,
                    declared_at=declared_at,
                    supplied_reference=supplied_reference,
                    period_context=period,
                )
            )
            session.flush()

            file_rows: list[tuple[NewSourceFile, uuid.UUID, list[uuid.UUID]]] = []
            for file_ordinal, file, content, record_ids in prepared:
                file_id = uuid.uuid4()
                header = list(file.extracted_header) if file.extracted_header is not None else None
                session.add(
                    SourceFile(
                        file_id=file_id,
                        snapshot_id=snapshot_id,
                        file_ordinal=file_ordinal,
                        supplied_file_name=file.supplied_file_name,
                        source_category=file.source_category,
                        file_content=content,
                        size_bytes=file.size_bytes,
                        sha256=file.sha256,
                        extracted_header=header,
                    )
                )
                file_rows.append((file, file_id, record_ids))
            session.flush()

            for file, file_id, record_ids in file_rows:
                for record, record_id in zip(file.records, record_ids, strict=True):
                    session.add(
                        RawSourceRecord(
                            record_id=record_id,
                            snapshot_id=snapshot_id,
                            file_id=file_id,
                            record_ordinal=record.record_ordinal,
                            source_row_number=record.source_row_number,
                            cells=list(record.cells),
                        )
                    )
            session.flush()
        return snapshot_id

    def insert_run(
        self,
        *,
        snapshot_id: uuid.UUID,
        rule_version_id: uuid.UUID,
        started_at: datetime,
    ) -> uuid.UUID:
        """Create a new open run bound to exactly one snapshot and one configuration version."""
        run_id = uuid.uuid4()
        with session_scope(self._session_factory) as session:
            snapshot = session.get(InputSnapshot, snapshot_id)
            if snapshot is None:
                raise IngestionPersistenceError(f"input snapshot not found: {snapshot_id}")
            rule_version = session.get(RuleConfigurationVersion, rule_version_id)
            if rule_version is None:
                raise IngestionPersistenceError(
                    f"rule configuration version not found: {rule_version_id}"
                )
            session.add(
                ProcessingRun(
                    run_id=run_id,
                    snapshot_id=snapshot_id,
                    rule_version_id=rule_version_id,
                    started_at=started_at,
                    run_status="open",
                    finalized_at=None,
                )
            )
            session.flush()
        return run_id

    def insert_file_validation(
        self,
        *,
        run_id: uuid.UUID,
        file_id: uuid.UUID,
        file_validation: FileValidationInput,
        record_validations: Sequence[RecordValidationInput],
        recorded_at: datetime,
    ) -> uuid.UUID:
        """Atomically insert one file's validation results and technical conditions."""
        seen_subjects: set[uuid.UUID] = set()
        for record_validation in record_validations:
            if record_validation.raw_record_id in seen_subjects:
                raise IngestionPersistenceError(
                    f"duplicate record validation subject: {record_validation.raw_record_id}"
                )
            seen_subjects.add(record_validation.raw_record_id)

        with session_scope(self._session_factory) as session:
            run = session.get(ProcessingRun, run_id)
            if run is None:
                raise RunStateError(f"processing run not found: {run_id}")
            if run.run_status != "open":
                raise RunStateError(f"processing run {run_id} is not open")

            source_file = session.get(SourceFile, file_id)
            if source_file is None or source_file.snapshot_id != run.snapshot_id:
                raise IngestionPersistenceError(
                    f"source file {file_id} does not belong to run snapshot {run.snapshot_id}"
                )

            file_record_ids = set(
                session.scalars(
                    select(RawSourceRecord.record_id).where(
                        RawSourceRecord.file_id == file_id,
                        RawSourceRecord.snapshot_id == run.snapshot_id,
                    )
                ).all()
            )
            for record_validation in record_validations:
                if record_validation.raw_record_id not in file_record_ids:
                    raise IngestionPersistenceError(
                        f"raw record {record_validation.raw_record_id} does not belong to "
                        f"source file {file_id}"
                    )

            file_result_id = uuid.uuid4()
            session.add(
                ValidationResult(
                    result_id=file_result_id,
                    run_id=run_id,
                    snapshot_id=run.snapshot_id,
                    subject_kind="file",
                    source_file_id=file_id,
                    raw_record_id=None,
                    outcome=file_validation.outcome,
                    recorded_at=recorded_at,
                )
            )
            session.flush()
            for condition in file_validation.conditions:
                session.add(
                    _build_condition(
                        condition_id=uuid.uuid4(),
                        run_id=run_id,
                        snapshot_id=run.snapshot_id,
                        validation_result_id=file_result_id,
                        condition=condition,
                        recorded_at=recorded_at,
                    )
                )
            session.flush()

            for record_validation in record_validations:
                record_result_id = uuid.uuid4()
                session.add(
                    ValidationResult(
                        result_id=record_result_id,
                        run_id=run_id,
                        snapshot_id=run.snapshot_id,
                        subject_kind="record",
                        source_file_id=None,
                        raw_record_id=record_validation.raw_record_id,
                        outcome=record_validation.outcome,
                        recorded_at=recorded_at,
                    )
                )
                session.flush()
                for condition in record_validation.conditions:
                    session.add(
                        _build_condition(
                            condition_id=uuid.uuid4(),
                            run_id=run_id,
                            snapshot_id=run.snapshot_id,
                            validation_result_id=record_result_id,
                            condition=condition,
                            recorded_at=recorded_at,
                        )
                    )
                session.flush()
        return file_result_id

    def insert_run_conditions(
        self,
        *,
        run_id: uuid.UUID,
        conditions: Sequence[NewCondition],
        recorded_at: datetime,
    ) -> tuple[uuid.UUID, ...]:
        """Insert run-level technical conditions without fabricating file/record links."""
        condition_ids: list[uuid.UUID] = []
        with session_scope(self._session_factory) as session:
            run = session.get(ProcessingRun, run_id)
            if run is None:
                raise RunStateError(f"processing run not found: {run_id}")
            if run.run_status != "open":
                raise RunStateError(f"processing run {run_id} is not open")
            for condition in conditions:
                condition_id = uuid.uuid4()
                session.add(
                    _build_condition(
                        condition_id=condition_id,
                        run_id=run_id,
                        snapshot_id=run.snapshot_id,
                        validation_result_id=None,
                        condition=condition,
                        recorded_at=recorded_at,
                    )
                )
                condition_ids.append(condition_id)
            session.flush()
        return tuple(condition_ids)

    def finalize_run(self, *, run_id: uuid.UUID, finalized_at: datetime) -> None:
        """Finalize one open run after every preserved subject has a result."""
        with session_scope(self._session_factory) as session:
            run = session.get(ProcessingRun, run_id)
            if run is None:
                raise RunStateError(f"processing run not found: {run_id}")
            if run.run_status != "open":
                raise RunStateError(f"processing run {run_id} is already {run.run_status}")

            missing_file_id = session.scalar(
                select(SourceFile.file_id)
                .outerjoin(
                    ValidationResult,
                    and_(
                        ValidationResult.run_id == run.run_id,
                        ValidationResult.snapshot_id == run.snapshot_id,
                        ValidationResult.source_file_id == SourceFile.file_id,
                        ValidationResult.subject_kind == "file",
                    ),
                )
                .where(
                    SourceFile.snapshot_id == run.snapshot_id,
                    ValidationResult.result_id.is_(None),
                )
                .limit(1)
            )
            if missing_file_id is not None:
                raise RunStateError(
                    f"processing run {run_id} is missing a validation result for source "
                    f"file {missing_file_id}"
                )

            missing_record_id = session.scalar(
                select(RawSourceRecord.record_id)
                .outerjoin(
                    ValidationResult,
                    and_(
                        ValidationResult.run_id == run.run_id,
                        ValidationResult.snapshot_id == run.snapshot_id,
                        ValidationResult.raw_record_id == RawSourceRecord.record_id,
                        ValidationResult.subject_kind == "record",
                    ),
                )
                .where(
                    RawSourceRecord.snapshot_id == run.snapshot_id,
                    ValidationResult.result_id.is_(None),
                )
                .limit(1)
            )
            if missing_record_id is not None:
                raise RunStateError(
                    f"processing run {run_id} is missing a validation result for raw "
                    f"record {missing_record_id}"
                )

            run.run_status = "finalized"
            run.finalized_at = finalized_at
            session.flush()

    def get_snapshot(self, snapshot_id: uuid.UUID) -> PreservedSnapshot | None:
        """Read one snapshot and verify integrity of every available file content."""
        with self._session_factory() as session:
            snapshot = session.get(InputSnapshot, snapshot_id)
            if snapshot is None:
                return None
            file_rows = session.scalars(
                select(SourceFile)
                .where(SourceFile.snapshot_id == snapshot_id)
                .order_by(SourceFile.file_ordinal, SourceFile.file_id)
            ).all()
            file_records: list[PreservedSourceFile] = []
            for file_row in file_rows:
                record_rows = session.scalars(
                    select(RawSourceRecord)
                    .where(RawSourceRecord.file_id == file_row.file_id)
                    .order_by(RawSourceRecord.record_ordinal, RawSourceRecord.record_id)
                ).all()
                file_records.append(_to_source_file_record(file_row, record_rows))
            return PreservedSnapshot(
                snapshot_id=snapshot.snapshot_id,
                declared_at=snapshot.declared_at,
                supplied_reference=snapshot.supplied_reference,
                period_context=(
                    copy.deepcopy(snapshot.period_context)
                    if snapshot.period_context is not None
                    else None
                ),
                files=tuple(file_records),
            )

    def get_source_file(self, file_id: uuid.UUID) -> PreservedSourceFile | None:
        """Read one preserved source file and verify its content integrity."""
        with self._session_factory() as session:
            file_row = session.get(SourceFile, file_id)
            if file_row is None:
                return None
            record_rows = session.scalars(
                select(RawSourceRecord)
                .where(RawSourceRecord.file_id == file_id)
                .order_by(RawSourceRecord.record_ordinal, RawSourceRecord.record_id)
            ).all()
            return _to_source_file_record(file_row, record_rows)

    def get_rule_configuration_version(
        self,
        rule_version_id: uuid.UUID,
    ) -> RuleConfigurationVersionRecord | None:
        """Read one immutable configuration version."""
        with self._session_factory() as session:
            row = session.get(RuleConfigurationVersion, rule_version_id)
            return _to_rule_configuration_version_record(row) if row is not None else None

    def get_rule_configuration_version_by_label(
        self,
        version_label: str,
    ) -> RuleConfigurationVersionRecord | None:
        """Read one immutable configuration version by its unique label."""
        with self._session_factory() as session:
            row = session.scalar(
                select(RuleConfigurationVersion).where(
                    RuleConfigurationVersion.version_label == version_label
                )
            )
            return _to_rule_configuration_version_record(row) if row is not None else None

    def get_run(self, run_id: uuid.UUID) -> ProcessingRunRecord | None:
        """Read one processing run and its lifecycle state."""
        with self._session_factory() as session:
            row = session.get(ProcessingRun, run_id)
            return _to_run_record(row) if row is not None else None

    def list_runs(self) -> tuple[IngestionRunListRecord, ...]:
        """Return every stored ingestion run, newest first, with readable labels."""
        with self._session_factory() as session:
            rows = session.execute(
                select(ProcessingRun, InputSnapshot, RuleConfigurationVersion)
                .join(InputSnapshot, ProcessingRun.snapshot_id == InputSnapshot.snapshot_id)
                .join(
                    RuleConfigurationVersion,
                    ProcessingRun.rule_version_id == RuleConfigurationVersion.rule_version_id,
                )
                .order_by(ProcessingRun.started_at.desc(), ProcessingRun.run_id.desc())
            ).all()
            return tuple(
                IngestionRunListRecord(
                    run_id=run.run_id,
                    snapshot_id=run.snapshot_id,
                    snapshot_reference=snapshot.supplied_reference,
                    rule_version_id=run.rule_version_id,
                    rule_version_label=rule_version.version_label,
                    started_at=run.started_at,
                    run_status=run.run_status,
                    finalized_at=run.finalized_at,
                )
                for run, snapshot, rule_version in rows
            )

    def list_rule_configuration_versions(self) -> tuple[RuleConfigurationVersionRecord, ...]:
        """Return every stored configuration version, newest first."""
        with self._session_factory() as session:
            rows = session.scalars(
                select(RuleConfigurationVersion).order_by(
                    RuleConfigurationVersion.declared_at.desc(),
                    RuleConfigurationVersion.rule_version_id.desc(),
                )
            ).all()
            return tuple(_to_rule_configuration_version_record(row) for row in rows)

    def list_runs_for_snapshot(self, snapshot_id: uuid.UUID) -> tuple[ProcessingRunRecord, ...]:
        """Return retained runs bound to one snapshot, in start order."""
        with self._session_factory() as session:
            rows = session.scalars(
                select(ProcessingRun)
                .where(ProcessingRun.snapshot_id == snapshot_id)
                .order_by(ProcessingRun.started_at, ProcessingRun.run_id)
            ).all()
            return tuple(_to_run_record(row) for row in rows)

    def list_validation_results(self, run_id: uuid.UUID) -> tuple[ValidationResultRecord, ...]:
        """Return every retained validation result for one run."""
        with self._session_factory() as session:
            rows = session.scalars(
                select(ValidationResult)
                .where(ValidationResult.run_id == run_id)
                .order_by(ValidationResult.recorded_at, ValidationResult.result_id)
            ).all()
            return tuple(
                ValidationResultRecord(
                    result_id=row.result_id,
                    run_id=row.run_id,
                    snapshot_id=row.snapshot_id,
                    subject_kind=row.subject_kind,
                    source_file_id=row.source_file_id,
                    raw_record_id=row.raw_record_id,
                    outcome=row.outcome,
                    recorded_at=row.recorded_at,
                )
                for row in rows
            )

    def list_technical_conditions(
        self,
        run_id: uuid.UUID,
    ) -> tuple[TechnicalConditionRecord, ...]:
        """Return every retained technical condition for one run."""
        with self._session_factory() as session:
            rows = session.scalars(
                select(TechnicalCondition)
                .where(TechnicalCondition.run_id == run_id)
                .order_by(TechnicalCondition.recorded_at, TechnicalCondition.condition_id)
            ).all()
            return tuple(
                TechnicalConditionRecord(
                    condition_id=row.condition_id,
                    run_id=row.run_id,
                    snapshot_id=row.snapshot_id,
                    validation_result_id=row.validation_result_id,
                    finding_kind=row.finding_kind,
                    stage=row.stage,
                    code=row.code,
                    message=row.message,
                    file_name_context=row.file_name_context,
                    source_row_number=row.source_row_number,
                    source_record_number=row.source_record_number,
                    field_name=row.field_name,
                    original_value=row.original_value,
                    related_record_id=row.related_record_id,
                    related_source_row_number=row.related_source_row_number,
                    recorded_at=row.recorded_at,
                )
                for row in rows
            )


__all__ = [
    "EvidenceIntegrityError",
    "FileValidationInput",
    "IngestionPersistenceError",
    "IngestionRepository",
    "IngestionRunListRecord",
    "NewCondition",
    "NewRawRecord",
    "NewSourceFile",
    "PreservedRawRecord",
    "PreservedSnapshot",
    "PreservedSourceFile",
    "ProcessingRunRecord",
    "RecordValidationInput",
    "RuleConfigurationVersionRecord",
    "RunStateError",
    "TechnicalConditionRecord",
    "ValidationResultRecord",
]
