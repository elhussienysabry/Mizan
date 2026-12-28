"""Compile and validate immutable mapping definitions for transformation.

The compiler turns a resolved mapping definition into frozen source-to-target
mapping snapshots. It extends the format-v1 structural validation with target
canonical model contract checks so a syntactically valid mapping cannot place a
text value into a monetary target field or change target requiredness.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from mizan.infrastructure.ingestion.schemas import (
    SCHEMA_BY_FILE,
    SOURCE_SCHEMAS,
    FieldKind,
    SourceCategory,
)
from mizan.infrastructure.processing.mapping_configuration import (
    CANONICAL_CONTRACT_VERSION,
    MAPPING_CONFIGURATION_FORMAT_VERSION,
    TARGET_FIELDS_BY_MODEL,
    MappingDefinitionError,
    validate_mapping_definition,
)
from mizan.infrastructure.processing.transformation.contracts import (
    CANONICAL_MODEL_TYPE_BY_NAME,
    ResolvedMapping,
    TransformationConfigurationError,
)


@dataclass(frozen=True)
class TargetFieldContract:
    """Canonical target-field type and optionality contract for format version 1."""

    kind: FieldKind
    required: bool
    choices: tuple[str, ...] = ()


def _contract(
    kind: FieldKind,
    required: bool = True,
    *,
    choices: tuple[str, ...] = (),
) -> TargetFieldContract:
    return TargetFieldContract(kind=kind, required=required, choices=choices)


TARGET_FIELD_CONTRACTS_BY_MODEL: dict[str, dict[str, TargetFieldContract]] = {
    "CanonicalOrder": {
        "order_id": _contract(FieldKind.TEXT),
        "order_reference": _contract(FieldKind.TEXT),
        "order_created_at": _contract(FieldKind.TIMESTAMP),
        "order_status": _contract(
            FieldKind.ENUM,
            choices=("confirmed", "fulfilled", "cancelled"),
        ),
        "order_amount": _contract(FieldKind.DECIMAL),
        "currency": _contract(FieldKind.CURRENCY),
    },
    "CanonicalPaymentEvent": {
        "payment_id": _contract(FieldKind.TEXT),
        "event_type": _contract(
            FieldKind.ENUM,
            choices=("attempt", "authorization", "capture", "refund"),
        ),
        "event_status": _contract(
            FieldKind.ENUM,
            choices=("approved", "failed", "captured", "refunded", "declined"),
        ),
        "event_amount": _contract(FieldKind.DECIMAL),
        "currency": _contract(FieldKind.CURRENCY),
        "gateway_reference": _contract(FieldKind.TEXT),
        "event_timestamp": _contract(FieldKind.TIMESTAMP),
        "merchant_order_reference": _contract(FieldKind.TEXT, required=False),
    },
    "CanonicalSettlementBatch": {
        "settlement_batch_id": _contract(FieldKind.TEXT),
        "settlement_date": _contract(FieldKind.DATE),
        "gross_amount": _contract(FieldKind.DECIMAL),
        "documented_fee_amount": _contract(FieldKind.DECIMAL),
        "documented_adjustment_amount": _contract(FieldKind.DECIMAL),
        "unexplained_residual_amount": _contract(FieldKind.DECIMAL),
        "net_payout": _contract(FieldKind.DECIMAL),
        "currency": _contract(FieldKind.CURRENCY),
        "line_detail_available": _contract(FieldKind.BOOLEAN),
    },
    "CanonicalSettlementLine": {
        "settlement_line_id": _contract(FieldKind.TEXT),
        "settlement_batch_id": _contract(FieldKind.TEXT),
        "gateway_reference": _contract(FieldKind.TEXT),
        "line_type": _contract(
            FieldKind.ENUM,
            choices=("capture", "refund"),
        ),
        "line_amount": _contract(FieldKind.DECIMAL),
        "currency": _contract(FieldKind.CURRENCY),
    },
    "CanonicalBankTransaction": {
        "bank_transaction_id": _contract(FieldKind.TEXT),
        "account_reference": _contract(FieldKind.TEXT),
        "posted_amount": _contract(FieldKind.DECIMAL),
        "currency": _contract(FieldKind.CURRENCY),
        "direction": _contract(
            FieldKind.ENUM,
            choices=("credit", "debit"),
        ),
        "posting_date": _contract(FieldKind.DATE),
        "value_date": _contract(FieldKind.DATE, required=False),
        "bank_reference": _contract(FieldKind.TEXT, required=False),
        "narrative": _contract(FieldKind.TEXT, required=False),
    },
}


@dataclass(frozen=True)
class CompiledFieldMapping:
    """One immutable source-field to canonical-target-field mapping."""

    source_field: str
    target_field: str
    kind: FieldKind
    required: bool
    choices: tuple[str, ...] = ()


@dataclass(frozen=True)
class CompiledSchemaMapping:
    """Immutable compiled mapping for one source file."""

    file_name: str
    ingestion_schema_version: str
    expected_header: tuple[str, ...]
    target_model: str
    fields: tuple[CompiledFieldMapping, ...]


@dataclass(frozen=True)
class CompiledMapping:
    """Immutable snapshot of one resolved mapping definition."""

    configuration_format_version: str
    canonical_contract_version: str
    source_schemas: tuple[CompiledSchemaMapping, ...]

    def schema_for(self, file_name: str) -> CompiledSchemaMapping | None:
        for schema in self.source_schemas:
            if schema.file_name == file_name:
                return schema
        return None


def compile_mapping_definition(resolved_mapping: ResolvedMapping) -> CompiledMapping:
    """Validate and freeze one resolved mapping definition.

    Any missing, unsupported, or incompatible mapping/source/canonical contract
    declaration raises ``TransformationConfigurationError`` as a run-level
    configuration/schema failure before any record transformation attempt.
    """
    try:
        configuration_format_version = resolved_mapping.configuration_format_version
        payload = resolved_mapping.definition_payload
    except AttributeError as exc:
        raise TransformationConfigurationError(
            "resolved mapping definition must expose configuration_format_version "
            "and definition_payload"
        ) from exc

    if configuration_format_version != MAPPING_CONFIGURATION_FORMAT_VERSION:
        raise TransformationConfigurationError(
            "unsupported mapping configuration_format_version: " f"{configuration_format_version!r}"
        )
    if not isinstance(payload, dict):
        raise TransformationConfigurationError("mapping definition payload must be a JSON object")

    try:
        validate_mapping_definition(
            payload,
            configuration_format_version=configuration_format_version,
        )
    except MappingDefinitionError as exc:
        raise TransformationConfigurationError(
            f"mapping definition is incompatible with format version 1: {exc}"
        ) from exc

    if payload["canonical_contract_version"] != CANONICAL_CONTRACT_VERSION:
        raise TransformationConfigurationError(
            "mapping definition canonical_contract_version is not supported"
        )

    raw_schemas = payload["source_schemas"]
    assert isinstance(raw_schemas, list)
    compiled_schemas: list[CompiledSchemaMapping] = []
    for raw_schema in raw_schemas:
        assert isinstance(raw_schema, dict)
        file_name = raw_schema["file_name"]
        assert isinstance(file_name, str)
        target_model = raw_schema["target_model"]
        assert isinstance(target_model, str)
        source_schema = SCHEMA_BY_FILE[file_name]
        expected_header = tuple(raw_schema["expected_header"])
        if expected_header != source_schema.column_names:
            raise TransformationConfigurationError(
                f"{file_name} expected_header does not match the approved source schema"
            )
        if target_model not in TARGET_FIELD_CONTRACTS_BY_MODEL:
            raise TransformationConfigurationError(
                f"{file_name} declares unsupported target_model: {target_model!r}"
            )
        if target_model not in CANONICAL_MODEL_TYPE_BY_NAME:
            raise TransformationConfigurationError(
                f"{file_name} target_model has no canonical model implementation"
            )
        model_contracts = TARGET_FIELD_CONTRACTS_BY_MODEL[target_model]
        if set(model_contracts) != set(TARGET_FIELDS_BY_MODEL[target_model]):
            raise TransformationConfigurationError(
                f"{target_model} canonical contract field declarations are inconsistent"
            )

        raw_fields = raw_schema["fields"]
        assert isinstance(raw_fields, list)
        compiled_fields: list[CompiledFieldMapping] = []
        for raw_field in raw_fields:
            assert isinstance(raw_field, dict)
            source_field = raw_field["source_field"]
            target_field = raw_field["target_field"]
            kind = FieldKind(raw_field["kind"])
            required = raw_field["required"]
            assert isinstance(source_field, str)
            assert isinstance(target_field, str)
            assert isinstance(required, bool)
            raw_choices = raw_field.get("choices", [])
            assert isinstance(raw_choices, list)
            choices = tuple(raw_choices)

            target_contract = model_contracts.get(target_field)
            if target_contract is None:
                raise TransformationConfigurationError(
                    f"{file_name}.{source_field} maps to unsupported target field "
                    f"{target_field!r}"
                )
            if target_contract.kind is not kind:
                raise TransformationConfigurationError(
                    f"{file_name}.{source_field} has kind {kind.value!r} but target field "
                    f"{target_model}.{target_field} requires {target_contract.kind.value!r}"
                )
            if target_contract.required is not required:
                raise TransformationConfigurationError(
                    f"{file_name}.{source_field} required={required!r} conflicts with target "
                    f"field {target_model}.{target_field} required="
                    f"{target_contract.required!r}"
                )
            if kind is FieldKind.ENUM and choices != target_contract.choices:
                raise TransformationConfigurationError(
                    f"{file_name}.{source_field} enum choices conflict with target field "
                    f"{target_model}.{target_field}"
                )

            compiled_fields.append(
                CompiledFieldMapping(
                    source_field=source_field,
                    target_field=target_field,
                    kind=kind,
                    required=required,
                    choices=choices,
                )
            )

        compiled_schemas.append(
            CompiledSchemaMapping(
                file_name=file_name,
                ingestion_schema_version=raw_schema["ingestion_schema_version"],
                expected_header=expected_header,
                target_model=target_model,
                fields=tuple(compiled_fields),
            )
        )

    if len(compiled_schemas) != len(SOURCE_SCHEMAS):
        raise TransformationConfigurationError(
            "mapping definition does not declare all approved source schemas"
        )

    return CompiledMapping(
        configuration_format_version=configuration_format_version,
        canonical_contract_version=CANONICAL_CONTRACT_VERSION,
        source_schemas=tuple(compiled_schemas),
    )


def validate_source_compatibility(
    compiled_mapping: CompiledMapping,
    *,
    file_name: str,
    header: Sequence[str],
    ingestion_schema_version: str | None = None,
    source_category: SourceCategory | str | None = None,
) -> CompiledSchemaMapping:
    """Verify one source file/header/schema identity against the compiled mapping.

    All failures in this function are run-level configuration/schema failures.
    Returning the compatible compiled schema allows the engine to reuse the
    exact validated mapping without another lookup.
    """
    compiled_schema = compiled_mapping.schema_for(file_name)
    if compiled_schema is None:
        raise TransformationConfigurationError(
            f"mapping definition does not declare source file {file_name!r}"
        )
    source_schema = SCHEMA_BY_FILE.get(file_name)
    if source_schema is None:
        raise TransformationConfigurationError(
            f"source file {file_name!r} is not an approved source schema"
        )
    if source_category is not None and source_category != source_schema.source_category:
        raise TransformationConfigurationError(
            f"{file_name} source category {source_category!r} does not match approved "
            f"source schema category {source_schema.source_category.value!r}"
        )
    if (
        ingestion_schema_version is not None
        and ingestion_schema_version != compiled_schema.ingestion_schema_version
    ):
        raise TransformationConfigurationError(
            f"{file_name} ingestion schema version {ingestion_schema_version!r} does not "
            f"match mapping version {compiled_schema.ingestion_schema_version!r}"
        )
    if tuple(header) != compiled_schema.expected_header:
        raise TransformationConfigurationError(
            f"{file_name} source header is incompatible with the resolved mapping definition"
        )
    return compiled_schema


__all__ = [
    "CompiledFieldMapping",
    "CompiledMapping",
    "CompiledSchemaMapping",
    "TARGET_FIELD_CONTRACTS_BY_MODEL",
    "TargetFieldContract",
    "compile_mapping_definition",
    "validate_source_compatibility",
]
