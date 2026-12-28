"""Explicit per-record transformation stages for MIZAN canonicalization.

Each stage is a pure function operating on immutable intermediate values:

1. parsing binds preserved raw cells to declared source fields;
2. type conversion turns exact raw text into typed values or logical Unavailable;
3. field mapping applies the exact resolved source-to-target field mapping;
4. canonical model construction validates target contracts and builds one model.

Any stage-specific record problem raises ``TransformationStageFailure`` with a
structured ``TransformationFailure``; the engine converts that signal into one
explicit ``TRANSFORMATION_FAILED`` result for the record.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from decimal import Decimal
from types import MappingProxyType

from mizan.infrastructure.ingestion.models import (
    RawRecord,
    UnavailableValue,
)
from mizan.infrastructure.ingestion.schemas import SCHEMA_BY_FILE, FieldKind
from mizan.infrastructure.ingestion.validation import parse_field_value
from mizan.infrastructure.processing.mapping_configuration import TARGET_FIELDS_BY_MODEL
from mizan.infrastructure.processing.transformation.contracts import (
    CANONICAL_MODEL_TYPE_BY_NAME,
    CanonicalModel,
    CanonicalSourceContext,
    TransformationConfigurationError,
    TransformationFailure,
    TransformationResult,
    TransformationStage,
)
from mizan.infrastructure.processing.transformation.mapping import (
    TARGET_FIELD_CONTRACTS_BY_MODEL,
    CompiledSchemaMapping,
    TargetFieldContract,
)

FAILURE_CODE_MISSING_SOURCE_FIELD = "missing_source_field"
FAILURE_CODE_INVALID_SOURCE_SHAPE = "invalid_source_shape"
FAILURE_CODE_MISSING_TYPED_SOURCE_FIELD = "missing_typed_source_field"
FAILURE_CODE_UNSUPPORTED_TYPE_CONVERSION = "unsupported_type_conversion"
FAILURE_CODE_UNAVAILABLE_REQUIRED_TARGET = "unavailable_required_target_field"
FAILURE_CODE_UNREPRESENTABLE_TARGET_VALUE = "unrepresentable_target_value"


class TransformationStageFailure(Exception):
    """Internal structured signal raised by a record-level pipeline stage."""

    def __init__(self, failure: TransformationFailure) -> None:
        super().__init__(failure.message)
        self.failure = failure


@dataclass(frozen=True)
class ParsedSourceRecord:
    """Source-named exact text bound from preserved cells and header."""

    source: CanonicalSourceContext
    raw_values: Mapping[str, str]


@dataclass(frozen=True)
class TypedSourceRecord:
    """Source-named exact typed values or logical Unavailable states."""

    parsed: ParsedSourceRecord
    typed_values: Mapping[str, object]


@dataclass(frozen=True)
class MappedCanonicalValues:
    """Target-named canonical business values produced by field mapping."""

    typed_record: TypedSourceRecord
    target_values: Mapping[str, object]


def source_context_from_raw_record(raw_record: RawRecord) -> CanonicalSourceContext:
    """Copy immutable source lineage context without modifying raw evidence."""
    return CanonicalSourceContext(
        file_name=raw_record.file_name,
        source_category=raw_record.source_category,
        snapshot_reference=raw_record.snapshot_reference,
        row_number=raw_record.row_number,
        record_number=raw_record.record_number,
    )


def _stage_failure(
    *,
    stage: TransformationStage,
    code: str,
    message: str,
    source: CanonicalSourceContext,
    target_model: str | None,
    source_field: str | None = None,
    target_field: str | None = None,
    original_value: str | None = None,
) -> TransformationStageFailure:
    return TransformationStageFailure(
        TransformationFailure(
            stage=stage,
            code=code,
            message=message,
            source_file=source.file_name,
            target_model=target_model,
            source_field=source_field,
            target_field=target_field,
            original_value=original_value,
        )
    )


def parse_source_record(
    compiled_schema: CompiledSchemaMapping,
    raw_record: RawRecord,
) -> ParsedSourceRecord:
    """Stage 1: bind preserved cells to declared source field names.

    Header/schema compatibility is a run-level check. A mismatched header is
    rejected as a configuration/source-schema failure and is never converted to
    a record-level ``TRANSFORMATION_FAILED`` outcome. Only record-local shape
    problems such as an incorrect cell count become parsing failures.
    """
    source = source_context_from_raw_record(raw_record)
    target_model = compiled_schema.target_model
    expected_header = compiled_schema.expected_header
    header = tuple(raw_record.header)

    if header != expected_header:
        raise TransformationConfigurationError(
            f"source record header for {source.file_name!r} is incompatible with the "
            "approved source schema"
        )

    if len(raw_record.cells) != len(expected_header):
        raise _stage_failure(
            stage=TransformationStage.PARSING,
            code=FAILURE_CODE_INVALID_SOURCE_SHAPE,
            message=(
                f"source record has {len(raw_record.cells)} cells; "
                f"expected {len(expected_header)}"
            ),
            source=source,
            target_model=target_model,
        )

    raw_values = dict(zip(expected_header, raw_record.cells, strict=True))
    return ParsedSourceRecord(
        source=source,
        raw_values=MappingProxyType(raw_values),
    )


def convert_source_types(
    parsed: ParsedSourceRecord,
    compiled_schema: CompiledSchemaMapping,
) -> TypedSourceRecord:
    """Stage 2: parse exact raw text using the approved source field rules."""
    source = parsed.source
    target_model = compiled_schema.target_model
    source_schema = SCHEMA_BY_FILE.get(compiled_schema.file_name)
    if source_schema is None:
        raise TransformationConfigurationError(
            f"compiled mapping references an unapproved source schema: "
            f"{compiled_schema.file_name!r}"
        )

    typed_values: dict[str, object] = {}
    for field_mapping in compiled_schema.fields:
        source_field = field_mapping.source_field
        if source_field not in parsed.raw_values:
            raise _stage_failure(
                stage=TransformationStage.TYPE_CONVERSION,
                code=FAILURE_CODE_MISSING_SOURCE_FIELD,
                message=f"source record is missing mapped field {source_field!r}",
                source=source,
                target_model=target_model,
                source_field=source_field,
                target_field=field_mapping.target_field,
            )

        raw_value = parsed.raw_values[source_field]
        field_spec = source_schema.field(source_field)
        converted, issue = parse_field_value(
            field_spec,
            raw_value,
            file_name=source.file_name,
            row_number=source.row_number,
            record_number=source.record_number,
        )
        if issue is not None:
            raise _stage_failure(
                stage=TransformationStage.TYPE_CONVERSION,
                code=issue.code,
                message=issue.message,
                source=source,
                target_model=target_model,
                source_field=source_field,
                target_field=field_mapping.target_field,
                original_value=(
                    issue.original_value if issue.original_value is not None else raw_value
                ),
            )
        if converted is None:
            raise _stage_failure(
                stage=TransformationStage.TYPE_CONVERSION,
                code=FAILURE_CODE_UNSUPPORTED_TYPE_CONVERSION,
                message=f"field {source_field!r} could not be converted to {field_mapping.kind}",
                source=source,
                target_model=target_model,
                source_field=source_field,
                target_field=field_mapping.target_field,
                original_value=raw_value,
            )
        typed_values[source_field] = converted

    return TypedSourceRecord(
        parsed=parsed,
        typed_values=MappingProxyType(typed_values),
    )


def map_fields(
    typed: TypedSourceRecord,
    compiled_schema: CompiledSchemaMapping,
) -> MappedCanonicalValues:
    """Stage 3: apply the exact resolved source-to-target field mapping."""
    source = typed.parsed.source
    target_model = compiled_schema.target_model
    target_values: dict[str, object] = {}
    missing_sentinel = object()

    for field_mapping in compiled_schema.fields:
        source_field = field_mapping.source_field
        target_field = field_mapping.target_field
        value = typed.typed_values.get(source_field, missing_sentinel)
        if value is missing_sentinel:
            raise _stage_failure(
                stage=TransformationStage.FIELD_MAPPING,
                code=FAILURE_CODE_MISSING_TYPED_SOURCE_FIELD,
                message=f"typed source value is missing for mapped field {source_field!r}",
                source=source,
                target_model=target_model,
                source_field=source_field,
                target_field=target_field,
            )
        if target_field in target_values:
            raise TransformationConfigurationError(
                f"mapping assigns target field {target_field!r} more than once"
            )
        target_values[target_field] = value

    contracts = TARGET_FIELD_CONTRACTS_BY_MODEL.get(target_model)
    if contracts is None:
        raise TransformationConfigurationError(
            f"unsupported target model in mapping: {target_model!r}"
        )

    for target_field in TARGET_FIELDS_BY_MODEL[target_model]:
        if target_field not in target_values:
            raise TransformationConfigurationError(
                f"canonical target field {target_field!r} was not mapped"
            )

    for target_field in target_values:
        if target_field not in contracts:
            raise TransformationConfigurationError(
                f"mapped target field {target_field!r} is not in the canonical contract"
            )

    return MappedCanonicalValues(
        typed_record=typed,
        target_values=MappingProxyType(target_values),
    )


def construct_canonical_model(
    mapped: MappedCanonicalValues,
    compiled_schema: CompiledSchemaMapping,
) -> CanonicalModel:
    """Stage 4: validate target values and construct exactly one canonical model."""
    source = mapped.typed_record.parsed.source
    target_model = compiled_schema.target_model
    contracts = TARGET_FIELD_CONTRACTS_BY_MODEL.get(target_model)
    model_type = CANONICAL_MODEL_TYPE_BY_NAME.get(target_model)
    if contracts is None or model_type is None:
        raise TransformationConfigurationError(
            f"unsupported canonical target model: {target_model!r}"
        )

    target_values = mapped.target_values
    for target_field in TARGET_FIELDS_BY_MODEL[target_model]:
        if target_field not in target_values:
            raise TransformationConfigurationError(
                f"canonical target field {target_field!r} is missing"
            )

    for target_field in target_values:
        if target_field not in contracts:
            raise TransformationConfigurationError(
                f"canonical target field {target_field!r} is unsupported"
            )

    for target_field in TARGET_FIELDS_BY_MODEL[target_model]:
        contract = contracts[target_field]
        value = target_values[target_field]
        if isinstance(value, UnavailableValue):
            if contract.required:
                raise _stage_failure(
                    stage=TransformationStage.CANONICAL_MODEL_CONSTRUCTION,
                    code=FAILURE_CODE_UNAVAILABLE_REQUIRED_TARGET,
                    message=(
                        f"required canonical target field {target_field!r} " "cannot be Unavailable"
                    ),
                    source=source,
                    target_model=target_model,
                    target_field=target_field,
                )
            continue
        if not _value_matches_contract(value, contract):
            raise _stage_failure(
                stage=TransformationStage.CANONICAL_MODEL_CONSTRUCTION,
                code=FAILURE_CODE_UNREPRESENTABLE_TARGET_VALUE,
                message=(
                    f"value for target field {target_field!r} is not representable as "
                    f"{contract.kind.value}"
                ),
                source=source,
                target_model=target_model,
                target_field=target_field,
            )

    model = model_type(source=source, **target_values)
    return model


def generate_transformation_result(
    *,
    source: CanonicalSourceContext,
    canonical_model: CanonicalModel | None = None,
    failure: TransformationFailure | None = None,
) -> TransformationResult:
    """Stage 5: generate exactly one success or failure result object."""
    if canonical_model is not None and failure is not None:
        raise ValueError("a transformation result cannot carry both a model and a failure")
    if canonical_model is not None:
        return TransformationResult.canonicalized(
            source=source,
            canonical_model=canonical_model,
        )
    if failure is not None:
        return TransformationResult.failed(source=source, failure=failure)
    raise ValueError("a transformation result requires a canonical model or a failure")


def _value_matches_contract(value: object, contract: TargetFieldContract) -> bool:
    if contract.kind in (FieldKind.TEXT, FieldKind.CURRENCY):
        return isinstance(value, str)
    if contract.kind is FieldKind.ENUM:
        return isinstance(value, str) and value in contract.choices
    if contract.kind is FieldKind.DECIMAL:
        return isinstance(value, Decimal) and value.is_finite()
    if contract.kind is FieldKind.DATE:
        return type(value) is date
    if contract.kind is FieldKind.TIMESTAMP:
        return (
            isinstance(value, datetime)
            and value.tzinfo is not None
            and value.utcoffset() == timedelta(0)
        )
    if contract.kind is FieldKind.BOOLEAN:
        return type(value) is bool
    return False


__all__ = [
    "FAILURE_CODE_INVALID_SOURCE_SHAPE",
    "FAILURE_CODE_MISSING_SOURCE_FIELD",
    "FAILURE_CODE_MISSING_TYPED_SOURCE_FIELD",
    "FAILURE_CODE_UNAVAILABLE_REQUIRED_TARGET",
    "FAILURE_CODE_UNREPRESENTABLE_TARGET_VALUE",
    "FAILURE_CODE_UNSUPPORTED_TYPE_CONVERSION",
    "MappedCanonicalValues",
    "ParsedSourceRecord",
    "TransformationStageFailure",
    "TypedSourceRecord",
    "construct_canonical_model",
    "convert_source_types",
    "generate_transformation_result",
    "map_fields",
    "parse_source_record",
    "source_context_from_raw_record",
]
