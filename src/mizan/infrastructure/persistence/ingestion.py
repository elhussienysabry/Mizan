"""Adapter from the read-only ingestion reports to the persistence layer.

The adapter maps the existing ingestion report models into the approved seven
relations without changing extraction or validation semantics. Snapshot
declaration is one transaction in the repository. Each file's validation
results and conditions are persisted in an independent transaction, and the run
is finalized only after all persistence steps complete successfully.
"""

from __future__ import annotations

import uuid
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from datetime import datetime

from mizan.infrastructure.database.models.ingestion import utc_now
from mizan.infrastructure.database.repositories.ingestion import (
    FileValidationInput,
    IngestionPersistenceError,
    IngestionRepository,
    NewCondition,
    NewRawRecord,
    NewSourceFile,
    PreservedSnapshot,
    PreservedSourceFile,
    RecordValidationInput,
)
from mizan.infrastructure.ingestion.models import (
    FileResult,
    IngestionIssue,
    IngestionObservation,
    IngestionReport,
)
from mizan.infrastructure.ingestion.schemas import INGESTION_SCHEMA_VERSION, SOURCE_SCHEMAS


class SnapshotMismatchError(IngestionPersistenceError):
    """Raised when a report does not match the preserved evidence of a snapshot."""


@dataclass(frozen=True)
class PersistedIngestionRun:
    """Identity and completion state of one persisted ingestion report run."""

    snapshot_id: uuid.UUID
    run_id: uuid.UUID
    rule_version_id: uuid.UUID
    file_ids: tuple[uuid.UUID, ...]
    snapshot_created: bool


@dataclass(frozen=True)
class _FilePlan:
    file_id: uuid.UUID
    file_validation: FileValidationInput
    record_validations: tuple[RecordValidationInput, ...]


def build_ingestion_configuration_payload() -> dict[str, object]:
    """Return a JSON-serializable ingestion/validation configuration context.

    This payload describes the current provisional ingestion schema declarations
    only. It is not a business matching or reconciliation rule definition.
    """
    return {
        "scope": "ingestion_validation",
        "ingestion_schema_version": INGESTION_SCHEMA_VERSION,
        "provisional": True,
        "source_schemas": [
            {
                "file_name": schema.file_name,
                "source_category": schema.source_category.value,
                "identifier_field": schema.identifier_field,
                "optional_file": schema.optional_file,
                "fields": [
                    {
                        "name": field.name,
                        "kind": field.kind.value,
                        "required": field.required,
                        "choices": list(field.choices),
                    }
                    for field in schema.fields
                ],
            }
            for schema in SOURCE_SCHEMAS
        ],
    }


class IngestionPersistenceAdapter:
    """Coordinate snapshot declaration and run-scoped ingestion persistence."""

    def __init__(
        self,
        repository: IngestionRepository,
        *,
        clock: Callable[[], datetime] = utc_now,
    ) -> None:
        self._repository = repository
        self._clock = clock

    def persist_new_snapshot(
        self,
        report: IngestionReport,
        *,
        rule_version_id: uuid.UUID,
        declared_at: datetime | None = None,
        period_context: Mapping[str, object] | None = None,
    ) -> PersistedIngestionRun:
        """Declare a new snapshot explicitly, then persist a new run over it."""
        snapshot_id = self._repository.insert_snapshot(
            declared_at=declared_at if declared_at is not None else self._clock(),
            supplied_reference=report.snapshot_reference,
            period_context=period_context,
            files=tuple(_new_file_from_result(file_result) for file_result in report.files),
        )
        snapshot = self._repository.get_snapshot(snapshot_id)
        if snapshot is None:
            raise IngestionPersistenceError(f"input snapshot not found after insert: {snapshot_id}")
        return self._persist_run_for_snapshot(
            report,
            snapshot,
            rule_version_id=rule_version_id,
            snapshot_created=True,
        )

    def persist_existing_snapshot(
        self,
        report: IngestionReport,
        *,
        snapshot_id: uuid.UUID,
        rule_version_id: uuid.UUID,
    ) -> PersistedIngestionRun:
        """Create an intentional new run over an existing explicitly identified snapshot."""
        snapshot = self._repository.get_snapshot(snapshot_id)
        if snapshot is None:
            raise SnapshotMismatchError(f"input snapshot not found: {snapshot_id}")
        return self._persist_run_for_snapshot(
            report,
            snapshot,
            rule_version_id=rule_version_id,
            snapshot_created=False,
        )

    def persist_report(
        self,
        report: IngestionReport,
        *,
        rule_version_id: uuid.UUID,
        snapshot_id: uuid.UUID | None = None,
        declared_at: datetime | None = None,
        period_context: Mapping[str, object] | None = None,
    ) -> PersistedIngestionRun:
        """Persist a report, explicitly creating a snapshot unless one is supplied."""
        if snapshot_id is None:
            return self.persist_new_snapshot(
                report,
                rule_version_id=rule_version_id,
                declared_at=declared_at,
                period_context=period_context,
            )
        if declared_at is not None or period_context is not None:
            raise IngestionPersistenceError(
                "declared_at and period_context are only accepted when declaring a new snapshot"
            )
        return self.persist_existing_snapshot(
            report,
            snapshot_id=snapshot_id,
            rule_version_id=rule_version_id,
        )

    def _persist_run_for_snapshot(
        self,
        report: IngestionReport,
        snapshot: PreservedSnapshot,
        *,
        rule_version_id: uuid.UUID,
        snapshot_created: bool,
    ) -> PersistedIngestionRun:
        file_plans, run_conditions = _prepare_report_persistence(report, snapshot)

        run_id = self._repository.insert_run(
            snapshot_id=snapshot.snapshot_id,
            rule_version_id=rule_version_id,
            started_at=self._clock(),
        )

        file_ids: list[uuid.UUID] = []
        for plan in file_plans:
            self._repository.insert_file_validation(
                run_id=run_id,
                file_id=plan.file_id,
                file_validation=plan.file_validation,
                record_validations=plan.record_validations,
                recorded_at=self._clock(),
            )
            file_ids.append(plan.file_id)

        if run_conditions:
            self._repository.insert_run_conditions(
                run_id=run_id,
                conditions=run_conditions,
                recorded_at=self._clock(),
            )

        self._repository.finalize_run(run_id=run_id, finalized_at=self._clock())
        return PersistedIngestionRun(
            snapshot_id=snapshot.snapshot_id,
            run_id=run_id,
            rule_version_id=rule_version_id,
            file_ids=tuple(file_ids),
            snapshot_created=snapshot_created,
        )


def _new_file_from_result(file_result: FileResult) -> NewSourceFile:
    category = (
        file_result.source_category.value if file_result.source_category is not None else None
    )
    records = tuple(
        NewRawRecord(
            record_ordinal=record_result.raw_record.record_number,
            source_row_number=record_result.raw_record.row_number,
            cells=record_result.raw_record.cells,
        )
        for record_result in file_result.records
    )
    return NewSourceFile(
        supplied_file_name=file_result.file_name,
        source_category=category,
        file_content=file_result.preserved_content,
        size_bytes=file_result.size_bytes,
        sha256=file_result.sha256,
        extracted_header=file_result.header,
        records=records,
    )


def _condition_from_issue(
    issue: IngestionIssue,
    *,
    fallback_file_name: str | None,
) -> NewCondition:
    file_name = issue.file_name if issue.file_name is not None else fallback_file_name
    return NewCondition(
        finding_kind="issue",
        stage=issue.stage.value,
        code=issue.code,
        message=issue.message,
        file_name_context=file_name,
        source_row_number=issue.row_number,
        source_record_number=issue.record_number,
        field_name=issue.field_name,
        original_value=issue.original_value,
    )


def _condition_from_observation(
    observation: IngestionObservation,
    *,
    fallback_file_name: str | None,
    row_to_record_id: Mapping[int, uuid.UUID],
) -> NewCondition:
    file_name = observation.file_name if observation.file_name is not None else fallback_file_name
    related_record_id: uuid.UUID | None = None
    if observation.related_row_number is not None:
        related_record_id = row_to_record_id.get(observation.related_row_number)
    return NewCondition(
        finding_kind="observation",
        stage=observation.stage.value,
        code=observation.code,
        message=observation.message,
        file_name_context=file_name,
        source_row_number=observation.row_number,
        source_record_number=observation.record_number,
        field_name=observation.field_name,
        original_value=observation.original_value,
        related_record_id=related_record_id,
        related_source_row_number=observation.related_row_number,
    )


def _prepare_report_persistence(
    report: IngestionReport,
    snapshot: PreservedSnapshot,
) -> tuple[tuple[_FilePlan, ...], tuple[NewCondition, ...]]:
    if len(report.files) != len(snapshot.files):
        raise SnapshotMismatchError(
            "ingestion report file count does not match the preserved snapshot"
        )

    file_plans: list[_FilePlan] = []
    for expected_ordinal, (file_result, source_file) in enumerate(
        zip(report.files, snapshot.files, strict=True),
        start=1,
    ):
        if source_file.file_ordinal != expected_ordinal:
            raise SnapshotMismatchError(
                f"snapshot file ordinal {source_file.file_ordinal} does not match report "
                f"position {expected_ordinal}"
            )
        if file_result.file_name != source_file.supplied_file_name:
            raise SnapshotMismatchError(
                f"report file {file_result.file_name!r} does not match snapshot file "
                f"{source_file.supplied_file_name!r}"
            )
        report_category = (
            file_result.source_category.value if file_result.source_category is not None else None
        )
        if report_category != source_file.source_category:
            raise SnapshotMismatchError(
                f"report source category for {file_result.file_name!r} does not match snapshot"
            )
        _verify_report_file_evidence(file_result, source_file)

        record_rows_match = len(file_result.records) == len(source_file.records)
        if not record_rows_match:
            raise SnapshotMismatchError(
                f"report record count for {file_result.file_name!r} does not match snapshot"
            )

        records_by_ordinal = {record.record_ordinal: record for record in source_file.records}
        row_to_record_id: dict[int, uuid.UUID] = {}
        for record in source_file.records:
            if record.source_row_number in row_to_record_id:
                raise SnapshotMismatchError(
                    f"snapshot file {file_result.file_name!r} has duplicate source row numbers"
                )
            row_to_record_id[record.source_row_number] = record.record_id

        record_validations: list[RecordValidationInput] = []
        used_record_ids: set[uuid.UUID] = set()
        for record_result in file_result.records:
            raw_record = record_result.raw_record
            stored_record = records_by_ordinal.get(raw_record.record_number)
            if stored_record is None:
                raise SnapshotMismatchError(
                    f"raw record ordinal {raw_record.record_number} from "
                    f"{file_result.file_name!r} is missing from snapshot"
                )
            if (
                stored_record.source_row_number != raw_record.row_number
                or stored_record.cells != raw_record.cells
            ):
                raise SnapshotMismatchError(
                    f"raw record {raw_record.record_number} from {file_result.file_name!r} "
                    "does not match snapshot evidence"
                )
            if stored_record.record_id in used_record_ids:
                raise SnapshotMismatchError(
                    f"duplicate raw record ordinal {raw_record.record_number} in report"
                )
            used_record_ids.add(stored_record.record_id)

            conditions: list[NewCondition] = [
                _condition_from_issue(issue, fallback_file_name=file_result.file_name)
                for issue in record_result.issues
            ]
            conditions.extend(
                _condition_from_observation(
                    observation,
                    fallback_file_name=file_result.file_name,
                    row_to_record_id=row_to_record_id,
                )
                for observation in record_result.observations
            )
            record_validations.append(
                RecordValidationInput(
                    raw_record_id=stored_record.record_id,
                    outcome=record_result.status.value,
                    conditions=tuple(conditions),
                )
            )

        file_conditions = tuple(
            _condition_from_issue(issue, fallback_file_name=file_result.file_name)
            for issue in file_result.issues
        )
        file_plans.append(
            _FilePlan(
                file_id=source_file.file_id,
                file_validation=FileValidationInput(
                    outcome=file_result.status.value,
                    conditions=file_conditions,
                ),
                record_validations=tuple(record_validations),
            )
        )

    run_conditions = tuple(
        _condition_from_issue(issue, fallback_file_name=None) for issue in report.issues
    )
    return tuple(file_plans), run_conditions


def _verify_report_file_evidence(
    file_result: FileResult,
    source_file: PreservedSourceFile,
) -> None:
    report_header = file_result.header
    if report_header != source_file.extracted_header:
        raise SnapshotMismatchError(
            f"report extracted header for {file_result.file_name!r} does not match snapshot"
        )
    if file_result.preserved_content is None:
        if (
            source_file.file_content is not None
            or source_file.size_bytes is not None
            or source_file.sha256 is not None
        ):
            raise SnapshotMismatchError(
                f"report has unavailable content for {file_result.file_name!r}, but snapshot "
                "preserves content"
            )
        if file_result.size_bytes is not None or file_result.sha256 is not None:
            raise SnapshotMismatchError(
                f"report has integrity metadata for unavailable content of "
                f"{file_result.file_name!r}"
            )
        return
    if source_file.file_content != file_result.preserved_content:
        raise SnapshotMismatchError(
            f"report file content for {file_result.file_name!r} does not match snapshot"
        )
    if file_result.size_bytes != source_file.size_bytes or file_result.sha256 != source_file.sha256:
        raise SnapshotMismatchError(
            f"report integrity metadata for {file_result.file_name!r} does not match snapshot"
        )


__all__ = [
    "IngestionPersistenceAdapter",
    "PersistedIngestionRun",
    "SnapshotMismatchError",
    "build_ingestion_configuration_payload",
]
