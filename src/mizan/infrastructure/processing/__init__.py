"""Pure processing helpers for canonical mapping definitions and integrity."""

from mizan.infrastructure.processing.canonical_json import (
    CanonicalJsonError,
    canonical_json_bytes,
    canonical_json_sha256,
)
from mizan.infrastructure.processing.mapping_configuration import (
    BASELINE_MAPPING_VERSION_LABEL,
    CANONICAL_CONTRACT_VERSION,
    CANONICAL_MAPPING_SCOPE,
    MAPPING_CONFIGURATION_FORMAT_VERSION,
    TARGET_FIELDS_BY_MODEL,
    MappingConfigurationConflictError,
    MappingConfigurationError,
    MappingConfigurationNotFoundError,
    MappingDefinitionError,
    MappingIntegrityError,
    build_baseline_mapping_payload,
    mapping_definition_sha256,
    validate_mapping_definition,
)

__all__ = [
    "BASELINE_MAPPING_VERSION_LABEL",
    "CANONICAL_CONTRACT_VERSION",
    "CANONICAL_MAPPING_SCOPE",
    "MAPPING_CONFIGURATION_FORMAT_VERSION",
    "TARGET_FIELDS_BY_MODEL",
    "CanonicalJsonError",
    "MappingConfigurationConflictError",
    "MappingConfigurationError",
    "MappingConfigurationNotFoundError",
    "MappingDefinitionError",
    "MappingIntegrityError",
    "build_baseline_mapping_payload",
    "canonical_json_bytes",
    "canonical_json_sha256",
    "mapping_definition_sha256",
    "validate_mapping_definition",
]
