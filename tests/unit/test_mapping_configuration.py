"""Unit tests for canonical JSON, mapping definitions, and baseline payload."""

from __future__ import annotations

import copy
from decimal import Decimal

import pytest

from mizan.infrastructure.processing import (
    CANONICAL_CONTRACT_VERSION,
    CANONICAL_MAPPING_SCOPE,
    MAPPING_CONFIGURATION_FORMAT_VERSION,
    CanonicalJsonError,
    MappingDefinitionError,
    build_baseline_mapping_payload,
    canonical_json_bytes,
    canonical_json_sha256,
    mapping_definition_sha256,
    validate_mapping_definition,
)

pytestmark = pytest.mark.unit


def test_canonical_json_is_deterministic_and_sorts_object_keys_recursively() -> None:
    first = {"b": 1, "a": {"y": True, "x": None}}
    second = {"a": {"x": None, "y": True}, "b": 1}

    first_bytes = canonical_json_bytes(first)
    second_bytes = canonical_json_bytes(second)

    assert first_bytes == b'{"a":{"x":null,"y":true},"b":1}'
    assert first_bytes == second_bytes
    assert canonical_json_sha256(first) == canonical_json_sha256(second)


def test_canonical_json_uses_compact_utf8_and_preserves_array_order() -> None:
    value = {"text": "ميزان", "items": ["first", "second"]}
    serialized = canonical_json_bytes(value)

    assert serialized.decode("utf-8") == '{"items":["first","second"],"text":"ميزان"}'
    assert "ميزان".encode() in serialized
    assert b" " not in serialized.replace("ميزان".encode(), b"")
    assert canonical_json_bytes({"items": ["second", "first"], "text": "ميزان"}) != serialized


def test_canonical_json_rejects_unsupported_values_floats_nan_and_infinity() -> None:
    cyclic: list[object] = []
    cyclic.append(cyclic)

    invalid_values: list[object] = [
        1.5,
        float("nan"),
        float("inf"),
        float("-inf"),
        Decimal("1.25"),
        b"bytes",
        ("tuple",),
        {"set"},
        object(),
        {1: "non-string key"},
        {"value": 1.0},
        cyclic,
    ]

    for value in invalid_values:
        with pytest.raises(CanonicalJsonError):
            canonical_json_bytes(value)


def test_baseline_mapping_payload_matches_the_five_approved_models() -> None:
    payload = build_baseline_mapping_payload()

    assert payload["scope"] == CANONICAL_MAPPING_SCOPE
    assert payload["canonical_contract_version"] == CANONICAL_CONTRACT_VERSION
    schemas = payload["source_schemas"]
    assert isinstance(schemas, list)
    assert [entry["file_name"] for entry in schemas] == [
        "orders.csv",
        "payments.csv",
        "gateway_settlements.csv",
        "gateway_settlement_lines.csv",
        "bank_transactions.csv",
    ]
    assert [entry["target_model"] for entry in schemas] == [
        "CanonicalOrder",
        "CanonicalPaymentEvent",
        "CanonicalSettlementBatch",
        "CanonicalSettlementLine",
        "CanonicalBankTransaction",
    ]
    for entry in schemas:
        assert entry["ingestion_schema_version"] == "0.1.0-provisional"
        fields = entry["fields"]
        assert isinstance(fields, list)
        assert len(fields) == len(entry["expected_header"])
        for field in fields:
            assert field["source_field"] == field["target_field"]
            if field["kind"] == "enum":
                assert field["choices"]
            else:
                assert "choices" not in field
        assert "matching" not in canonical_json_bytes(payload).decode("utf-8").lower()
        assert "calculation" not in canonical_json_bytes(payload).decode("utf-8").lower()

    validate_mapping_definition(
        payload,
        configuration_format_version=MAPPING_CONFIGURATION_FORMAT_VERSION,
    )
    assert mapping_definition_sha256(payload) == canonical_json_sha256(payload)


def test_different_valid_mapping_definitions_produce_different_hashes() -> None:
    baseline = build_baseline_mapping_payload()
    altered = copy.deepcopy(baseline)
    schemas = altered["source_schemas"]
    assert isinstance(schemas, list)
    order_fields = schemas[0]["fields"]
    assert isinstance(order_fields, list)
    order_fields[0]["target_field"], order_fields[1]["target_field"] = (
        order_fields[1]["target_field"],
        order_fields[0]["target_field"],
    )

    validate_mapping_definition(
        altered,
        configuration_format_version=MAPPING_CONFIGURATION_FORMAT_VERSION,
    )
    assert canonical_json_sha256(altered) != canonical_json_sha256(baseline)


def _mutated_baseline() -> dict[str, object]:
    return copy.deepcopy(build_baseline_mapping_payload())


def test_validate_mapping_definition_rejects_invalid_or_unsupported_definitions() -> None:
    assert isinstance(build_baseline_mapping_payload(), dict)

    with pytest.raises(MappingDefinitionError):
        validate_mapping_definition(
            build_baseline_mapping_payload(),
            configuration_format_version="2",
        )

    wrong_scope = _mutated_baseline()
    wrong_scope["scope"] = "other"
    with pytest.raises(MappingDefinitionError):
        validate_mapping_definition(wrong_scope, configuration_format_version="1")

    wrong_contract = _mutated_baseline()
    wrong_contract["canonical_contract_version"] = "2"
    with pytest.raises(MappingDefinitionError):
        validate_mapping_definition(wrong_contract, configuration_format_version="1")

    extra_top_key = _mutated_baseline()
    extra_top_key["unsupported"] = True
    with pytest.raises(MappingDefinitionError):
        validate_mapping_definition(extra_top_key, configuration_format_version="1")

    missing_schema = _mutated_baseline()
    schemas = missing_schema["source_schemas"]
    assert isinstance(schemas, list)
    schemas.pop()
    with pytest.raises(MappingDefinitionError):
        validate_mapping_definition(missing_schema, configuration_format_version="1")

    duplicate_file = _mutated_baseline()
    schemas = duplicate_file["source_schemas"]
    assert isinstance(schemas, list)
    schemas[1]["file_name"] = schemas[0]["file_name"]
    with pytest.raises(MappingDefinitionError):
        validate_mapping_definition(duplicate_file, configuration_format_version="1")

    wrong_target_model = _mutated_baseline()
    schemas = wrong_target_model["source_schemas"]
    assert isinstance(schemas, list)
    schemas[0]["target_model"] = "CanonicalPaymentEvent"
    with pytest.raises(MappingDefinitionError):
        validate_mapping_definition(wrong_target_model, configuration_format_version="1")

    wrong_header = _mutated_baseline()
    schemas = wrong_header["source_schemas"]
    assert isinstance(schemas, list)
    schemas[0]["expected_header"] = list(reversed(schemas[0]["expected_header"]))
    with pytest.raises(MappingDefinitionError):
        validate_mapping_definition(wrong_header, configuration_format_version="1")

    unsupported_kind = _mutated_baseline()
    schemas = unsupported_kind["source_schemas"]
    assert isinstance(schemas, list)
    schemas[0]["fields"][0]["kind"] = "float"
    with pytest.raises(MappingDefinitionError):
        validate_mapping_definition(unsupported_kind, configuration_format_version="1")

    wrong_required = _mutated_baseline()
    schemas = wrong_required["source_schemas"]
    assert isinstance(schemas, list)
    schemas[0]["fields"][0]["required"] = False
    with pytest.raises(MappingDefinitionError):
        validate_mapping_definition(wrong_required, configuration_format_version="1")

    wrong_choices = _mutated_baseline()
    schemas = wrong_choices["source_schemas"]
    assert isinstance(schemas, list)
    schemas[0]["fields"][3]["choices"] = ["confirmed", "fulfilled"]
    with pytest.raises(MappingDefinitionError):
        validate_mapping_definition(wrong_choices, configuration_format_version="1")

    unexpected_choices = _mutated_baseline()
    schemas = unexpected_choices["source_schemas"]
    assert isinstance(schemas, list)
    schemas[0]["fields"][0]["choices"] = []
    with pytest.raises(MappingDefinitionError):
        validate_mapping_definition(unexpected_choices, configuration_format_version="1")

    unsupported_target_field = _mutated_baseline()
    schemas = unsupported_target_field["source_schemas"]
    assert isinstance(schemas, list)
    schemas[0]["fields"][0]["target_field"] = "unsupported_field"
    with pytest.raises(MappingDefinitionError):
        validate_mapping_definition(unsupported_target_field, configuration_format_version="1")

    float_value = _mutated_baseline()
    float_value["unsupported"] = 1.5
    with pytest.raises(MappingDefinitionError):
        validate_mapping_definition(float_value, configuration_format_version="1")
