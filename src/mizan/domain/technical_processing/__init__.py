"""Pure domain contracts for technical processing outcomes and conditions."""

from mizan.domain.technical_processing.contracts import (
    STAGE_SCOPE_KINDS,
    TECHNICAL_STAGES_DO_NOT_USE_BOUNDARY_DISPOSITION,
    ProcessingOutcome,
    StageName,
    StageProcessingOutcome,
    TechnicalProcessingCondition,
    TechnicalProcessingContractError,
    TechnicalProcessingDomainError,
    TechnicalScopeKind,
)

__all__ = [
    "STAGE_SCOPE_KINDS",
    "TECHNICAL_STAGES_DO_NOT_USE_BOUNDARY_DISPOSITION",
    "ProcessingOutcome",
    "StageName",
    "StageProcessingOutcome",
    "TechnicalProcessingCondition",
    "TechnicalProcessingContractError",
    "TechnicalProcessingDomainError",
    "TechnicalScopeKind",
]
