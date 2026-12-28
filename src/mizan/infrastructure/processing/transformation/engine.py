"""Pure per-record canonical transformation engine.

The engine is constructed with one already resolved, integrity-verified mapping
definition. Construction compiles a frozen snapshot and validates mapping,
source-schema, and canonical-contract compatibility up front. Each call to
``transform`` accepts exactly one eligible VALID ingestion record and returns
one explicit result without database, CLI, orchestration, or cross-record
access.
"""

from __future__ import annotations

from collections.abc import Sequence

from mizan.infrastructure.ingestion.models import RecordResult, RecordStatus
from mizan.infrastructure.ingestion.schemas import SourceCategory
from mizan.infrastructure.processing.transformation.contracts import (
    IneligibleRecordError,
    ResolvedMapping,
    TransformationResult,
)
from mizan.infrastructure.processing.transformation.mapping import (
    CompiledMapping,
    CompiledSchemaMapping,
    compile_mapping_definition,
    validate_source_compatibility,
)
from mizan.infrastructure.processing.transformation.stages import (
    TransformationStageFailure,
    construct_canonical_model,
    convert_source_types,
    generate_transformation_result,
    map_fields,
    parse_source_record,
    source_context_from_raw_record,
)


class CanonicalTransformationEngine:
    """Apply one immutable resolved mapping definition to eligible records."""

    def __init__(self, resolved_mapping: ResolvedMapping) -> None:
        self._mapping: CompiledMapping = compile_mapping_definition(resolved_mapping)

    def validate_source_compatibility(
        self,
        *,
        file_name: str,
        header: Sequence[str],
        ingestion_schema_version: str | None = None,
        source_category: SourceCategory | str | None = None,
    ) -> CompiledSchemaMapping:
        """Run-level source schema compatibility gate before record transformation.

        Orchestration should call this for every eligible source file before the
        per-record loop, supplying the ingestion schema version when available.
        The same source-file/header/category gate is also enforced by
        ``transform`` so incompatible file context can never become an artificial
        ``TRANSFORMATION_FAILED`` outcome.
        """
        return validate_source_compatibility(
            self._mapping,
            file_name=file_name,
            header=header,
            ingestion_schema_version=ingestion_schema_version,
            source_category=source_category,
        )

    def transform(self, record: RecordResult) -> TransformationResult:
        """Transform one eligible validated record into one explicit result."""
        if not isinstance(record, RecordResult):
            raise TypeError("record must be an ingestion RecordResult")
        if record.status != RecordStatus.VALID:
            raise IneligibleRecordError(
                f"only valid ingestion records are eligible for transformation; "
                f"got status {record.status.value!r}"
            )

        raw_record = record.raw_record
        source = source_context_from_raw_record(raw_record)
        compiled_schema = self.validate_source_compatibility(
            file_name=raw_record.file_name,
            header=raw_record.header,
            source_category=raw_record.source_category,
        )

        try:
            parsed = parse_source_record(compiled_schema, raw_record)
            typed = convert_source_types(parsed, compiled_schema)
            mapped = map_fields(typed, compiled_schema)
            canonical_model = construct_canonical_model(mapped, compiled_schema)
        except TransformationStageFailure as exc:
            return generate_transformation_result(source=source, failure=exc.failure)

        return generate_transformation_result(
            source=source,
            canonical_model=canonical_model,
        )


__all__ = ["CanonicalTransformationEngine"]
