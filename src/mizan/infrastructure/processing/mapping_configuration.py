"""Minimal canonicalization mapping definition contract and baseline payload.

Format version ``"1"`` declares one JSON object with:

* ``scope = "canonicalization_mapping"``;
* ``canonical_contract_version = "1"``;
* ``source_schemas``: one entry per approved source file, each declaring its
  file name, ingestion schema version, ordered expected header, one exact
  canonical target model, and one field-to-field mapping entry per field.

The mapping payload contains only declared structural mappings. It carries no
business rules, calculated values, alias tables, normalization rules, matching
logic, or cross-record relationships.
"""

from __future__ import annotations

from mizan.infrastructure.ingestion.schemas import (
    BANK_TRANSACTIONS_FILE,
    GATEWAY_SETTLEMENT_LINES_FILE,
    GATEWAY_SETTLEMENTS_FILE,
    INGESTION_SCHEMA_VERSION,
    ORDERS_FILE,
    PAYMENTS_FILE,
    SOURCE_SCHEMAS,
    FieldKind,
)
from mizan.infrastructure.processing.canonical_json import (
    CanonicalJsonError,
    canonical_json_bytes,
    canonical_json_sha256,
)

MAPPING_CONFIGURATION_FORMAT_VERSION = "1"
CANONICAL_MAPPING_SCOPE = "canonicalization_mapping"
CANONICAL_CONTRACT_VERSION = "1"
BASELINE_MAPPING_VERSION_LABEL = "canonical-mapping-1"

# The five approved source files map to one exact canonical model each.
BASELINE_TARGET_MODEL_BY_FILE: dict[str, str] = {
    ORDERS_FILE: "CanonicalOrder",
    PAYMENTS_FILE: "CanonicalPaymentEvent",
    GATEWAY_SETTLEMENTS_FILE: "CanonicalSettlementBatch",
    GATEWAY_SETTLEMENT_LINES_FILE: "CanonicalSettlementLine",
    BANK_TRANSACTIONS_FILE: "CanonicalBankTransaction",
}

# Approved canonical business field order for each target model. These are the
# exact target fields allowed in format version 1 mapping definitions.
TARGET_FIELDS_BY_MODEL: dict[str, tuple[str, ...]] = {
    "CanonicalOrder": (
        "order_id",
        "order_reference",
        "order_created_at",
        "order_status",
        "order_amount",
        "currency",
    ),
    "CanonicalPaymentEvent": (
        "payment_id",
        "event_type",
        "event_status",
        "event_amount",
        "currency",
        "gateway_reference",
        "event_timestamp",
        "merchant_order_reference",
    ),
    "CanonicalSettlementBatch": (
        "settlement_batch_id",
        "settlement_date",
        "gross_amount",
        "documented_fee_amount",
        "documented_adjustment_amount",
        "unexplained_residual_amount",
        "net_payout",
        "currency",
        "line_detail_available",
    ),
    "CanonicalSettlementLine": (
        "settlement_line_id",
        "settlement_batch_id",
        "gateway_reference",
        "line_type",
        "line_amount",
        "currency",
    ),
    "CanonicalBankTransaction": (
        "bank_transaction_id",
        "account_reference",
        "posted_amount",
        "currency",
        "direction",
        "posting_date",
        "value_date",
        "bank_reference",
        "narrative",
    ),
}

_TOP_LEVEL_KEYS = frozenset({"scope", "canonical_contract_version", "source_schemas"})
_SCHEMA_ENTRY_KEYS = frozenset(
    {
        "file_name",
        "ingestion_schema_version",
        "expected_header",
        "target_model",
        "fields",
    }
)
_FIELD_ENTRY_KEYS = frozenset({"source_field", "target_field", "kind", "required"})


class MappingConfigurationError(RuntimeError):
    """Base error for mapping configuration persistence and resolution."""


class MappingDefinitionError(MappingConfigurationError):
    """Raised when a mapping definition or format is invalid or unsupported."""


class MappingIntegrityError(MappingConfigurationError):
    """Raised when a stored mapping definition fails its SHA-256 integrity check."""


class MappingConfigurationConflictError(MappingConfigurationError):
    """Raised when an immutable mapping label/version cannot be redefined."""


class MappingConfigurationNotFoundError(MappingConfigurationError):
    """Raised when an explicitly referenced mapping version does not exist."""


def mapping_definition_sha256(definition_payload: dict[str, object]) -> str:
    """Return the SHA-256 of the canonical mapping definition bytes."""
    try:
        return canonical_json_sha256(definition_payload)
    except CanonicalJsonError as exc:
        raise MappingDefinitionError(
            f"mapping definition is not canonical-JSON serializable: {exc}"
        ) from exc


def build_baseline_mapping_payload() -> dict[str, object]:
    """Build the minimal approved ``canonical-mapping-1`` definition payload."""
    source_schemas: list[dict[str, object]] = []
    for schema in SOURCE_SCHEMAS:
        target_model = BASELINE_TARGET_MODEL_BY_FILE[schema.file_name]
        target_fields = TARGET_FIELDS_BY_MODEL[target_model]
        if len(target_fields) != len(schema.fields):
            raise RuntimeError(f"approved target field count does not match {schema.file_name}")

        fields: list[dict[str, object]] = []
        for spec, target_field in zip(schema.fields, target_fields, strict=True):
            field_entry: dict[str, object] = {
                "source_field": spec.name,
                "target_field": target_field,
                "kind": spec.kind.value,
                "required": spec.required,
            }
            if spec.kind is FieldKind.ENUM:
                field_entry["choices"] = list(spec.choices)
            fields.append(field_entry)

        source_schemas.append(
            {
                "file_name": schema.file_name,
                "ingestion_schema_version": INGESTION_SCHEMA_VERSION,
                "expected_header": list(schema.column_names),
                "target_model": target_model,
                "fields": fields,
            }
        )

    return {
        "scope": CANONICAL_MAPPING_SCOPE,
        "canonical_contract_version": CANONICAL_CONTRACT_VERSION,
        "source_schemas": source_schemas,
    }


def validate_mapping_definition(
    definition_payload: object,
    *,
    configuration_format_version: str,
) -> None:
    """Validate a format version 1 mapping definition without normalizing it."""
    if (
        not isinstance(configuration_format_version, str)
        or configuration_format_version != MAPPING_CONFIGURATION_FORMAT_VERSION
    ):
        raise MappingDefinitionError(
            "unsupported mapping configuration_format_version: " f"{configuration_format_version!r}"
        )

    try:
        canonical_json_bytes(definition_payload)
    except CanonicalJsonError as exc:
        raise MappingDefinitionError(
            f"mapping definition is not canonical-JSON serializable: {exc}"
        ) from exc

    if not isinstance(definition_payload, dict):
        raise MappingDefinitionError("mapping definition payload must be a JSON object")
    if set(definition_payload) != _TOP_LEVEL_KEYS:
        raise MappingDefinitionError(
            "mapping definition payload must contain exactly scope, "
            "canonical_contract_version, and source_schemas"
        )
    if definition_payload["scope"] != CANONICAL_MAPPING_SCOPE:
        raise MappingDefinitionError("mapping definition scope must be canonicalization_mapping")
    if definition_payload["canonical_contract_version"] != CANONICAL_CONTRACT_VERSION:
        raise MappingDefinitionError("mapping definition canonical_contract_version must be '1'")

    source_schemas = definition_payload["source_schemas"]
    if not isinstance(source_schemas, list) or len(source_schemas) != len(SOURCE_SCHEMAS):
        raise MappingDefinitionError(
            "mapping definition source_schemas must declare exactly the five approved files"
        )

    approved_by_file = {schema.file_name: schema for schema in SOURCE_SCHEMAS}
    seen_files: set[str] = set()
    for entry in source_schemas:
        if not isinstance(entry, dict) or set(entry) != _SCHEMA_ENTRY_KEYS:
            raise MappingDefinitionError(
                "each source_schemas entry must contain exactly file_name, "
                "ingestion_schema_version, expected_header, target_model, and fields"
            )

        file_name = entry["file_name"]
        if not isinstance(file_name, str) or file_name not in approved_by_file:
            raise MappingDefinitionError(f"unsupported source schema file_name: {file_name!r}")
        if file_name in seen_files:
            raise MappingDefinitionError(f"duplicate source schema file_name: {file_name!r}")
        seen_files.add(file_name)

        source_schema = approved_by_file[file_name]
        if entry["ingestion_schema_version"] != INGESTION_SCHEMA_VERSION:
            raise MappingDefinitionError(
                f"{file_name} declares unsupported ingestion_schema_version "
                f"{entry['ingestion_schema_version']!r}"
            )
        if entry["expected_header"] != list(source_schema.column_names):
            raise MappingDefinitionError(
                f"{file_name} expected_header does not match the approved source header"
            )

        target_model = entry["target_model"]
        expected_model = BASELINE_TARGET_MODEL_BY_FILE[file_name]
        if target_model != expected_model:
            raise MappingDefinitionError(f"{file_name} target_model must be {expected_model!r}")

        fields = entry["fields"]
        if not isinstance(fields, list):
            raise MappingDefinitionError(f"{file_name} fields must be a JSON array")
        source_specs = {spec.name: spec for spec in source_schema.fields}
        target_fields = TARGET_FIELDS_BY_MODEL[expected_model]
        seen_source: set[str] = set()
        seen_target: set[str] = set()

        for field_entry in fields:
            if not isinstance(field_entry, dict):
                raise MappingDefinitionError(f"{file_name} field entries must be JSON objects")
            kind = field_entry.get("kind")
            if not isinstance(kind, str) or kind not in {item.value for item in FieldKind}:
                raise MappingDefinitionError(f"{file_name} has an unsupported field kind: {kind!r}")

            expected_keys = set(_FIELD_ENTRY_KEYS)
            if kind == FieldKind.ENUM.value:
                expected_keys.add("choices")
            if set(field_entry) != expected_keys:
                raise MappingDefinitionError(
                    f"{file_name} field entries have missing or unsupported keys"
                )

            source_field = field_entry["source_field"]
            target_field = field_entry["target_field"]
            if not isinstance(source_field, str) or source_field not in source_specs:
                raise MappingDefinitionError(
                    f"{file_name} maps unsupported source_field: {source_field!r}"
                )
            if source_field in seen_source:
                raise MappingDefinitionError(
                    f"{file_name} maps source_field more than once: {source_field!r}"
                )
            seen_source.add(source_field)

            if not isinstance(target_field, str) or target_field not in target_fields:
                raise MappingDefinitionError(
                    f"{file_name} maps to unsupported target_field: {target_field!r}"
                )
            if target_field in seen_target:
                raise MappingDefinitionError(
                    f"{file_name} maps a target_field more than once: {target_field!r}"
                )
            seen_target.add(target_field)

            spec = source_specs[source_field]
            if kind != spec.kind.value:
                raise MappingDefinitionError(
                    f"{file_name}.{source_field} kind does not match its source schema"
                )
            required = field_entry["required"]
            if not isinstance(required, bool) or required != spec.required:
                raise MappingDefinitionError(
                    f"{file_name}.{source_field} required does not match its source schema"
                )
            if kind == FieldKind.ENUM.value:
                choices = field_entry["choices"]
                if not isinstance(choices, list) or not all(
                    isinstance(choice, str) for choice in choices
                ):
                    raise MappingDefinitionError(
                        f"{file_name}.{source_field} choices must be a string array"
                    )
                if tuple(choices) != spec.choices:
                    raise MappingDefinitionError(
                        f"{file_name}.{source_field} choices do not match its source schema"
                    )

        if seen_source != set(source_specs):
            raise MappingDefinitionError(f"{file_name} fields do not map every source field")
        if seen_target != set(target_fields):
            raise MappingDefinitionError(f"{file_name} fields do not map every target field")

    if seen_files != set(approved_by_file):
        raise MappingDefinitionError(
            "mapping definition source_schemas do not cover exactly the five approved files"
        )


__all__ = [
    "BASELINE_MAPPING_VERSION_LABEL",
    "BASELINE_TARGET_MODEL_BY_FILE",
    "CANONICAL_CONTRACT_VERSION",
    "CANONICAL_MAPPING_SCOPE",
    "MAPPING_CONFIGURATION_FORMAT_VERSION",
    "TARGET_FIELDS_BY_MODEL",
    "MappingConfigurationConflictError",
    "MappingConfigurationError",
    "MappingConfigurationNotFoundError",
    "MappingDefinitionError",
    "MappingIntegrityError",
    "build_baseline_mapping_payload",
    "mapping_definition_sha256",
    "validate_mapping_definition",
]
