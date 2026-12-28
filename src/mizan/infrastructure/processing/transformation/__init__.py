"""Pure canonical transformation engine and public contracts for MIZAN.

The package transforms one eligible validated raw record at a time using an
already resolved, integrity-verified immutable mapping definition. It does not
persist records, orchestrate runs, invoke CLI commands, or perform matching,
reconciliation, or financial calculations.
"""

from mizan.infrastructure.processing.transformation.contracts import (
    CANONICAL_MODEL_TYPE_BY_NAME,
    CANONICAL_MODEL_TYPES,
    CanonicalBankTransaction,
    CanonicalModel,
    CanonicalOrder,
    CanonicalPaymentEvent,
    CanonicalSettlementBatch,
    CanonicalSettlementLine,
    CanonicalSourceContext,
    IneligibleRecordError,
    ResolvedMapping,
    ResolvedMappingDefinition,
    TransformationConfigurationError,
    TransformationError,
    TransformationFailure,
    TransformationOutcome,
    TransformationResult,
    TransformationStage,
)
from mizan.infrastructure.processing.transformation.engine import (
    CanonicalTransformationEngine,
)
from mizan.infrastructure.processing.transformation.mapping import (
    CompiledFieldMapping,
    CompiledMapping,
    CompiledSchemaMapping,
    TargetFieldContract,
    compile_mapping_definition,
    validate_source_compatibility,
)
from mizan.infrastructure.processing.transformation.stages import (
    MappedCanonicalValues,
    ParsedSourceRecord,
    TransformationStageFailure,
    TypedSourceRecord,
    construct_canonical_model,
    convert_source_types,
    generate_transformation_result,
    map_fields,
    parse_source_record,
    source_context_from_raw_record,
)

__all__ = [
    "CANONICAL_MODEL_TYPES",
    "CANONICAL_MODEL_TYPE_BY_NAME",
    "CanonicalBankTransaction",
    "CanonicalModel",
    "CanonicalOrder",
    "CanonicalPaymentEvent",
    "CanonicalSettlementBatch",
    "CanonicalSettlementLine",
    "CanonicalSourceContext",
    "CanonicalTransformationEngine",
    "CompiledFieldMapping",
    "CompiledMapping",
    "CompiledSchemaMapping",
    "IneligibleRecordError",
    "MappedCanonicalValues",
    "ParsedSourceRecord",
    "ResolvedMapping",
    "ResolvedMappingDefinition",
    "TargetFieldContract",
    "TransformationConfigurationError",
    "TransformationError",
    "TransformationFailure",
    "TransformationOutcome",
    "TransformationResult",
    "TransformationStage",
    "TransformationStageFailure",
    "TypedSourceRecord",
    "compile_mapping_definition",
    "construct_canonical_model",
    "convert_source_types",
    "generate_transformation_result",
    "map_fields",
    "parse_source_record",
    "source_context_from_raw_record",
    "validate_source_compatibility",
]
