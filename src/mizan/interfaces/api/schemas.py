"""Request schemas for the Application API."""

from __future__ import annotations

from typing import Any
from uuid import UUID

from pydantic import BaseModel, Field


class IngestionRunCreate(BaseModel):
    source_directory: str = Field(min_length=1)
    snapshot_reference: str | None = None
    period_context: dict[str, Any] | None = None
    snapshot_id: UUID | None = None
    rule_version_id: UUID | None = None


class CanonicalizationRunCreate(BaseModel):
    ingestion_run_id: UUID
    mapping_version_id: UUID | None = None


class MatchingRuleScopeFile(BaseModel):
    supplied_file_name: str
    source_category: str


class MatchingRuleScopeCreate(BaseModel):
    scope_id: str
    gateway_id: str
    bank_account_reference: str
    source_files: list[MatchingRuleScopeFile]


class MatchingRuleVersionCreate(BaseModel):
    version_label: str
    scopes: list[MatchingRuleScopeCreate]
    provisional_label: str | None = None


class MatchingRunCreate(BaseModel):
    snapshot_id: UUID
    ingestion_run_id: UUID
    canonicalization_run_id: UUID
    rule_version_id: UUID
    boundaries: list[str] = Field(min_length=1)


class MatchingRunExecute(BaseModel):
    finalize: bool = True


class ComparisonUnitMemberCreate(BaseModel):
    canonical_record_id: UUID
    canonical_record_type: str
    side: str


class ComparisonUnitCreate(BaseModel):
    boundary: str
    composition: str
    eligibility: str
    members: list[ComparisonUnitMemberCreate]
    eligibility_basis: str | None = None


class ComparisonUnitsCreate(BaseModel):
    units: list[ComparisonUnitCreate] = Field(min_length=1)


class ExceptionCreate(BaseModel):
    condition_id: UUID
    matching_run_id: UUID | None = None


class ComparisonCreate(BaseModel):
    baseline_run_id: UUID
    target_run_id: UUID
    requested_boundaries: list[str] = Field(min_length=1)


class MatchingRunFinalize(BaseModel):
    execution_failure: str | None = None


class EvidenceReferenceCreate(BaseModel):
    target_kind: str
    target_id: UUID
    cited_location: str | None = None
    cited_value_context: str | None = None


class EvidenceMarkerCreate(BaseModel):
    marker_kind: str
    marker_context: str
    related_reference_index: int | None = None


class EvidencePacketCreate(BaseModel):
    boundary_outcome_id: UUID
    references: list[EvidenceReferenceCreate] = []
    markers: list[EvidenceMarkerCreate] = []


class BoundaryIdentityDeclarationCreate(BaseModel):
    boundary: str
    anchor_side: str
    anchor_member_role: str
    anchor_reference_category: str = "supplied_reference"
    anchor_reference_field: str | None = None


class IdentityDefinitionCreate(BaseModel):
    identity_definition_ref: str
    boundaries: list[BoundaryIdentityDeclarationCreate]


class BoundaryEvaluationCreate(BaseModel):
    boundary: str
    complete: bool
    reason: str | None = None


class ComparisonContextCreate(BaseModel):
    identity_definition: IdentityDefinitionCreate
    boundary_evaluations: list[BoundaryEvaluationCreate]


class StageOutcomeCreate(BaseModel):
    matching_run_id: UUID
    stage_name: str
    subject_kind: str
    subject_id: UUID
    processing_outcome: str
    reason_code: str | None = None
    unresolved_marker: str | None = None


class TechnicalConditionCreate(BaseModel):
    matching_run_id: UUID
    subject_kind: str
    subject_id: UUID
    condition_code: str | None = None
    unresolved_marker: str | None = None
    condition_id: UUID | None = None
