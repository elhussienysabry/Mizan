"""Pure contracts for technical processing outcomes and conditions.

The technical path stays separate from boundary dispositions and financial
discrepancy conditions. These records never create or change a boundary
outcome, a financial condition, an exception, source evidence, or a canonical
record. They preserve the run context, the real subject target, and explicit
reason or unresolved state without inventing root causes or business policy.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum

from mizan.domain.matching.contracts import ReconciliationBoundary


class TechnicalProcessingDomainError(RuntimeError):
    """Base error for technical processing contracts."""


class TechnicalProcessingContractError(TechnicalProcessingDomainError):
    """Raised when a stage outcome or technical condition is structurally invalid."""


class TechnicalScopeKind(StrEnum):
    """Approved subject scopes, aligned with reference target kinds.

    The Project Owner approved these exact tokens in Phase 8.12.
    ``RECONCILIATION_RUN`` is the existing reference-target kind token that
    resolves to a ``matching_run`` row. It does not name a separate run
    aggregate.
    """

    SOURCE_FILE = "source_file"
    RAW_SOURCE_RECORD = "raw_source_record"
    VALIDATION_RESULT = "validation_result"
    CANONICAL_RECORD = "canonical_record"
    COMPARISON_UNIT = "comparison_unit"
    RECONCILIATION_RUN = "reconciliation_run"


class StageName(StrEnum):
    """Approved stage labels derived from the execution flow.

    The Project Owner approved these exact snake_case values in Phase 8.12.
    """

    INGESTION_AND_VALIDATION = "ingestion_and_validation"
    CANONICAL_PROCESSING = "canonical_processing"
    COMPARISON_UNIT_PREPARATION = "comparison_unit_preparation"
    MATCHING_EVALUATION = "matching_evaluation"
    RUN_COMPLETION = "run_completion"


class ProcessingOutcome(StrEnum):
    """Approved outcome labels for the four design-level stage outcomes.

    The Project Owner approved these exact snake_case values in Phase 8.12.
    """

    PROCESSED = "processed"
    REJECTED = "rejected"
    NOT_APPLICABLE = "not_applicable"
    LIMITED_NOT_EXECUTED = "limited_not_executed"


STAGE_SCOPE_KINDS: dict[StageName, frozenset[TechnicalScopeKind]] = {
    StageName.INGESTION_AND_VALIDATION: frozenset(
        {
            TechnicalScopeKind.SOURCE_FILE,
            TechnicalScopeKind.RAW_SOURCE_RECORD,
            TechnicalScopeKind.VALIDATION_RESULT,
            TechnicalScopeKind.RECONCILIATION_RUN,
        }
    ),
    StageName.CANONICAL_PROCESSING: frozenset(
        {
            TechnicalScopeKind.RAW_SOURCE_RECORD,
            TechnicalScopeKind.VALIDATION_RESULT,
            TechnicalScopeKind.CANONICAL_RECORD,
            TechnicalScopeKind.RECONCILIATION_RUN,
        }
    ),
    StageName.COMPARISON_UNIT_PREPARATION: frozenset(
        {
            TechnicalScopeKind.CANONICAL_RECORD,
            TechnicalScopeKind.COMPARISON_UNIT,
            TechnicalScopeKind.RECONCILIATION_RUN,
        }
    ),
    StageName.MATCHING_EVALUATION: frozenset(
        {
            TechnicalScopeKind.COMPARISON_UNIT,
            TechnicalScopeKind.RECONCILIATION_RUN,
        }
    ),
    StageName.RUN_COMPLETION: frozenset({TechnicalScopeKind.RECONCILIATION_RUN}),
}

# Boundary outcomes are financial results, not technical conditions. This
# constant exists only to make the separation explicit for readers and tests.
TECHNICAL_STAGES_DO_NOT_USE_BOUNDARY_DISPOSITION = tuple(
    boundary.value for boundary in ReconciliationBoundary
)


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise TechnicalProcessingContractError(message)


def _require_uuid(value: uuid.UUID, field_name: str) -> None:
    _require(isinstance(value, uuid.UUID), f"{field_name} must be a UUID")


def _require_timezone(value: datetime, field_name: str) -> None:
    _require(
        isinstance(value, datetime) and value.tzinfo is not None,
        f"{field_name} must carry a time zone",
    )


def _require_optional_text(value: str | None, field_name: str) -> None:
    _require(
        value is None or (isinstance(value, str) and bool(value.strip())),
        f"{field_name} must not be blank",
    )


@dataclass(frozen=True)
class StageProcessingOutcome:
    """One stage processing outcome for one subject inside one matching run."""

    stage_outcome_id: uuid.UUID
    matching_run_id: uuid.UUID
    stage_name: StageName
    subject_target_id: uuid.UUID
    processing_outcome: ProcessingOutcome
    reason_code: str | None
    unresolved_marker: str | None
    recorded_at: datetime

    def __post_init__(self) -> None:
        _require_uuid(self.stage_outcome_id, "stage_outcome_id")
        _require_uuid(self.matching_run_id, "matching_run_id")
        _require_uuid(self.subject_target_id, "subject_target_id")
        _require(
            isinstance(self.stage_name, StageName),
            f"unsupported stage name: {self.stage_name!r}",
        )
        _require(
            isinstance(self.processing_outcome, ProcessingOutcome),
            f"unsupported processing outcome: {self.processing_outcome!r}",
        )
        _require_optional_text(self.reason_code, "reason_code")
        _require_optional_text(self.unresolved_marker, "unresolved_marker")
        _require(
            not (self.reason_code is not None and self.unresolved_marker is not None),
            "a stage outcome carries either a reason code or an unresolved marker, not both",
        )
        if self.processing_outcome in (
            ProcessingOutcome.REJECTED,
            ProcessingOutcome.LIMITED_NOT_EXECUTED,
        ):
            _require(
                self.reason_code is not None or self.unresolved_marker is not None,
                "rejected or limited stage outcomes require a reason code or unresolved marker",
            )
        _require_timezone(self.recorded_at, "recorded_at")


@dataclass(frozen=True)
class TechnicalProcessingCondition:
    """One technical condition linked to one real subject target in one run."""

    condition_id: uuid.UUID
    matching_run_id: uuid.UUID
    subject_target_id: uuid.UUID
    scope_kind: TechnicalScopeKind
    condition_code: str | None
    unresolved_marker: str | None
    recorded_at: datetime

    def __post_init__(self) -> None:
        _require_uuid(self.condition_id, "condition_id")
        _require_uuid(self.matching_run_id, "matching_run_id")
        _require_uuid(self.subject_target_id, "subject_target_id")
        _require(
            isinstance(self.scope_kind, TechnicalScopeKind),
            f"unsupported technical scope kind: {self.scope_kind!r}",
        )
        _require_optional_text(self.condition_code, "condition_code")
        _require_optional_text(self.unresolved_marker, "unresolved_marker")
        _require(
            (self.condition_code is not None) != (self.unresolved_marker is not None),
            "a technical condition requires exactly one of condition_code or " "unresolved_marker",
        )
        _require_timezone(self.recorded_at, "recorded_at")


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
