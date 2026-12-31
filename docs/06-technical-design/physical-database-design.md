# MIZAN — Physical Database Design

## 1. Document Purpose and Status

### 1.1 Document Metadata

| Attribute | Value |
| :--- | :--- |
| **Document Title** | MIZAN — Physical Database Design |
| **Document Path** | `docs/06-technical-design/physical-database-design.md` |
| **Product Name** | **MIZAN** — Financial Reconciliation & Investigation Engine (`PD-01`) |
| **Case Study Context** | **Northstar Commerce** — fictional mid-sized Egyptian B2C e-commerce company (`PD-02`, `ASM-002`) |
| **Project Phase** | **`Technical Design`** (continuation of `Architecture & System Design`; baseline phase in `PD-01` / `CN-11` remains `Documentation and Discovery Phase`) |
| **Document Status** | `Approved` |
| **Approval State** | Approved |
| **Document Owner** | Project Owner |
| **Authoring Role** | Documentation / Coding Agent (Draft) |
| **Approval Authority** | Project Owner |
| **Last Updated** | `2026-12-31` |
| **Governing Standards** | [DOCUMENTATION_STANDARDS.md](../DOCUMENTATION_STANDARDS.md) (`Approved`) |
| **Governing Technical Design Document** | [technical-design-overview.md](./technical-design-overview.md) (`Approved`) |
| **Primary Upstream Sources** | Data Architecture, Architecture, Domain, Product, and Business documents listed in §11 |

This document is `Approved`. It defines a PostgreSQL physical design direction. All relation names, keys, column specifications, constraints, indexes, and storage choices are proposals, not final schema or executable DDL. The column specifications in §3.2 are implementation-planning proposals; unresolved source-specific fields remain marked provisional. `ADR-006` (PostgreSQL persistence) is **Accepted** on `2026-12-29`.

### 1.2 Approval Scope: Design Document Versus Technology Decision

`[Verified Fact]` Two different approvals exist and must not be treated as one:

| Approval | Scope | Current State | What It Does Not Do |
| :--- | :--- | :--- | :--- |
| **Approval of this document** | The structure, relations, keys, constraints, and reasoning recorded here. | `Approved` by the Project Owner on `2026-12-19`. | Does not approve schema changes or migrations. |
| **Approval of a technology decision** | The decision records that authorize the technology and the operating model. | `ADR-006` and `ADR-007` are **Accepted** on `2026-12-29`. `ADR-008`, `ADR-009`, and `ADR-010` remain **Proposed**. | A design document cannot record an ADR decision. Only the Project Owner can record it. |

`[Project Decision]` This document is **approved as a design proposal**. The persistence structure rests on accepted `ADR-006`, and processing rests on accepted `ADR-007`. The separation, evidence, and run structures remain conditional on proposed `ADR-008`, `ADR-009`, and `ADR-010`. If any remaining proposal is rejected, this document must be revised before implementation. Schema and migration changes remain separately unauthorized.

`[Project Decision]` One dependency is settled. `ADR-011` (Boundary Outcome Provenance) is `Accepted`, approved by the Project Owner on `2026-12-28`. It adds `boundary_outcome.disposition_provenance` with the values `caller_declared` and `engine_evaluated`. That single decision is approved; the persistence structure that stores it remains conditional on `ADR-006`.

### 1.3 Purpose and Approach

`[Verified Fact]` This document translates the conceptual model, persistence responsibilities, and lineage rules in the Data Architecture into a workable PostgreSQL design direction. It focuses on structural integrity, immutable source evidence, exact financial representation, reproducible runs, and clear separation of financial and technical outcomes.

`[Assumption]` The design assumes one local PostgreSQL database for the local developer tool (`PD-09`). Illustrative namespaces (`source_evidence`, `validation_canonical`, `run_history`, `reconciliation`, `investigation_evidence`) organize responsibilities; they are not separate databases or security boundaries. Table and namespace names are local proposals, not approved object names or new global identifiers.

`[Verified Fact]` This document does not define final SQL, migrations, ORM models, matching rules, thresholds, fee formulas, period-cutoff rules, or retention periods. It does not create a path to write to source systems or perform financial actions. The index is not modified, and existing path/naming differences remain unresolved (`OQ-027`; see [technical-design-overview.md](./technical-design-overview.md) §1.3).

---

## 2. Design Principles

The physical model must preserve the following upstream decisions. Details that depend on unresolved questions remain provisional.

| Principle | Physical Design Meaning |
| :--- | :--- |
| **Source evidence is immutable** | Preserve supplied files, raw records, original values, locations, and snapshot context insert-once. Validation and canonicalization write separate derived rows; they never repair or overwrite source evidence (`PD-11`, `BR-002`, `BR-020`, `PR-003`–`PR-006`). |
| **Source facts and derived assessments remain separate** | Keep source evidence distinct from validation, canonical, comparison, outcome, condition, and evidence structures. Derived records link to provenance; they do not replace it. |
| **Run-bound history is retained** | Bind each run to one snapshot and one rule/configuration version. Retain prior runs and outcomes; reprocessing creates a new run rather than overwriting history (`BR-018`, `ADR-010` Proposed). |
| **Financial amounts are exact decimals** | Use exact decimal (`NUMERIC`) semantics for `EGP` amounts, never binary floating point or locale money types. Preserve original source text separately; no silent rounding or zero substitution (`PD-06`, `PD-11`). |
| **Financial and technical results stay separate** | Store financial discrepancy conditions and technical processing conditions in separate relations and paths. No constraint or key converts one into the other (`ADR-008` Proposed, `BR-015`, `BR-021`). |
| **Ambiguity remains ambiguous** | Candidate sets exist only for `Ambiguous Candidate`; match groups only for `Confirmed Match`. Store no rank, score, or automatic selection column (`PD-10`, `CN-07`, `BR-013`). |
| **Constraints enforce structure, not business logic** | Use primary keys, foreign keys, uniqueness, checks, and schema shape for integrity. Do not encode matching rules, eligibility, thresholds, fee formulas, or cutoff logic in constraints or triggers. |
| **Traceability is structural and explicit** | Use real references and run context; mark missing, unavailable, contradictory, or unresolved evidence explicitly rather than fabricating links. |
| **Proposals do not imply approval** | The PostgreSQL store is accepted (`ADR-006`). Namespaces, precise data types, precision/scale/rounding, and retention remain proposals until approved. |

---

## 3. Proposed Physical Entities

### 3.1 Entity Inventory

`[Assumption]` The model does not map every conceptual entity to a separate table. Source-domain entities are preserved as raw records and represented canonically through a typed `canonical_record` plus explicit `canonical_amount` rows. Table names below are illustrative.

| Proposed Relation(s) | Responsibility | Content Class |
| :--- | :--- | :--- |
| `input_snapshot` | Declares one fixed input set and optional period context used by runs. | Derived input context |
| `source_file` | Preserves exact supplied file bytes, category, name, and snapshot membership, including unreadable files. | Source evidence plus recorded context |
| `raw_source_record` | Preserves every extractable source record, original payload, location, and file reference, including invalid or rejected records. | Immutable source facts |
| `validation_result` | Records a run-scoped file-level or record-level technical validation outcome and reason. | Derived technical assessment |
| `canonical_record` | Represents one valid raw source record in source-faithful canonical form; run-scoped and traceable to raw evidence. Non-amount fields remain provisional until source contracts are settled. | Derived from source facts |
| `canonical_amount` | Stores typed exact-decimal lifecycle amounts (for example order value, captured, refunded, settlement gross, component, net payout, bank credit) with availability. | Derived exact values |
| `rule_configuration_version` | Preserves an immutable declared rule/configuration version applied by runs, including provisional labeling where applicable. | Derived configuration context |
| `reconciliation_run` | Records one execution bound to exactly one snapshot and rule version, with lifecycle status and scope context. | Derived run context |
| `run_stage_outcome` | Records per-record stage processing outcomes, separate from boundary dispositions. | Derived technical outcome |
| `run_comparison`, `run_comparison_item` | Records baseline/target run comparison: comparability state, declared identity definition, and added, dropped, changed, or regrouped outcomes under a declared stable identity. | Derived comparison result |
| `comparison_unit`, `comparison_unit_member` | Records one item evaluated at a boundary and its canonical-record composition, supporting `1:1`, `1:N`, and `N:1` relationships. | Derived analytical construct |
| `boundary_outcome` | Records exactly one disposition per eligible unit: `Confirmed Match`, `Ambiguous Candidate`, or `Unmatched / Exception`, with reason or explicit unresolved marker. | Derived assessment |
| `match_group`, `match_group_member` | Records the confirmed composition associated with a `Confirmed Match` outcome only. | Derived composition |
| `candidate_set`, `candidate_set_member` | Records plausible candidates associated with an `Ambiguous Candidate` outcome only; no ranking or selection. | Derived unresolved candidates |
| `financial_discrepancy_condition` | Records an observable financial condition associated with an outcome, without asserting loss, fraud, or root cause. | Derived financial assessment |
| `financial_condition_amount` | Stores compared amounts, documented settlement components, and unexplained residuals as exact decimals, keeping each role distinct. | Derived financial values |
| `technical_processing_condition` | Records stage-level technical conditions scoped to a file, record, validation result, canonical record, comparison unit, or matching run, separately from boundary outcomes and financial conditions. Comparison-scoped conditions remain in `run_comparison_technical_condition` (`ADR-012`). | Derived technical assessment |
| `evidence_packet` | Preserves the evidence artifact assembled for one boundary outcome. | Derived evidence artifact |
| `reference_target` | Shared reference-target row used to point explicitly to exactly one existing source or derived target. | Reference target registry |
| `evidence_reference` | Links a packet to a real preserved or derived target through explicit references. | Reference to source/derived evidence |
| `evidence_marker` | Makes available, missing, unavailable, contradictory, or unresolved evidence explicit. | Derived evidence context |

`[Open Question]` Investigation status and notes structures are deliberately not proposed. Their retention scope and behavior depend on `OQ-025`; no retention period or closure workflow is invented. Evidence packets and unresolved markers can proceed without that decision.

### 3.2 Proposed Table Specifications

`[Assumption]` The specifications below are compact implementation-planning proposals, not executable DDL. Notation: `PK` primary key, `FK` foreign key, `NN` required, `NULL` optional, `UQ` unique constraint, `CK` check constraint. Proposed `UUID` surrogate keys, `TIMESTAMPTZ`, `JSONB`, `BYTEA`, and unconstrained `NUMERIC` are local implementation choices pending review; precision, scale, and rounding remain open (§6). Every run-scoped relation carries `run_id` and a proposed `UQ (run_id, <pk>)` so that composite foreign keys can enforce same-run relationships. Fields marked *provisional* depend on unresolved source contracts or controlled vocabularies (`OQ-003`, `OQ-005`, `OQ-012`, `OQ-014`).

`[Project Decision]` **Run reference (Phase 8.12).** The implementation separates three run identities: `processing_run.run_id`, `canonicalization_run.canonicalization_run_id`, and `matching_run.matching_run_id`. The existing `matching_run` aggregate is the run reference for matching, exception, comparison, and technical processing records. The Phase 8.12 relations `run_stage_outcome` and `technical_processing_condition` therefore reference `matching_run.matching_run_id`. No separate `reconciliation_run` relation is introduced; where earlier rows in this document keep the conceptual `reconciliation_run` / `run_id` wording, they do not override this reference (`ADR-012`). `reconciliation_run` is a reference-target token only: it resolves to an existing `matching_run` row and does not represent a separate aggregate or database entity.

#### 3.2.1 Input, preservation, and validation

| Relation.column | Proposed type | Key / null | Purpose and proposed constraints |
| :--- | :--- | :--- | :--- |
| `input_snapshot.snapshot_id` | `UUID` | `PK`, `NN` | Declared fixed input set. |
| `input_snapshot.declared_at` | `TIMESTAMPTZ` | `NN` | Declaration time; declaration is insert-once. |
| `input_snapshot.period_context` | `JSONB` | `NULL` | Optional declared period context; shape and semantics are provisional (`OQ-023`); no cutoff logic is encoded. |
| `source_file.file_id` | `UUID` | `PK`, `NN` | Preserved supplied file. |
| `source_file.snapshot_id` | `UUID` | `FK` → `input_snapshot`, `NN` | Snapshot membership. `UQ (snapshot_id, file_id)` supports composite membership references. |
| `source_file.file_ordinal` | `INTEGER` | `NN` | File position within snapshot; `CK (file_ordinal > 0)`; `UQ (snapshot_id, file_ordinal)`. |
| `source_file.source_category` | `TEXT` | `NN` | One of the four supported categories; `CK` against the approved category vocabulary. |
| `source_file.supplied_file_name` | `TEXT` | `NULL` | Supplied name where available; absence is not fabricated. |
| `source_file.file_content` | `BYTEA` | `NN` | Exact original supplied file bytes, including unreadable files; authoritative byte-preserving source representation. |
| `source_file.ingestion_context` | `JSONB` | `NULL` | Submission/ingestion context; shape provisional. |
| `source_file.period_context` | `JSONB` | `NULL` | Period context where supplied; shape provisional (`OQ-023`). |
| `source_file.structural_expectation_ref` | `TEXT` | `NULL` | Reference to a declared structural expectation where one exists; provisional. |
| `raw_source_record.record_id` | `UUID` | `PK`, `NN` | One preserved extracted record. |
| `raw_source_record.snapshot_id`, `.file_id` | `UUID` | `FK`, `NN` | Composite `FK (snapshot_id, file_id)` → `source_file (snapshot_id, file_id)` enforces snapshot/file membership. |
| `raw_source_record.record_ordinal` | `BIGINT` | `NN` | Record position within file; `CK (record_ordinal > 0)`; `UQ (file_id, record_ordinal)`. |
| `raw_source_record.source_category` | `TEXT` | `NN` | Declared category; `CK` against the same approved vocabulary. |
| `raw_source_record.source_location` | `TEXT` | `NULL` | Row/record location where available. |
| `raw_source_record.original_payload` | `JSONB` | `NN` | Extracted structured representation of supplied field names and original text values; never repaired or replaced. It is not a byte-for-byte or formatting-preserving copy; exact original bytes remain in `source_file.file_content`. |
| `raw_source_record.unavailable_markers` | `JSONB` | `NULL` | Explicit supplied-unavailable markers where recorded; shape provisional. |
| `raw_source_record.preservation_context` | `JSONB` | `NULL` | Preservation provenance context; shape provisional. |
| `validation_result.validation_result_id` | `UUID` | `PK`, `NN` | One subject-level technical validation outcome. |
| `validation_result.run_id` | `UUID` | `FK` → `reconciliation_run`, `NN` | Run scope. `UQ (run_id, validation_result_id)` supports same-run composite references. |
| `validation_result.validation_level` | `TEXT` | `NN` | Proposed values `file` / `record`; controlled vocabulary provisional. |
| `validation_result.subject_file_id` | `UUID` | `FK` → `source_file`, `NULL` | File subject; required only for file-level results. |
| `validation_result.subject_record_id` | `UUID` | `FK` → `raw_source_record`, `NULL` | Record subject; required only for record-level results. |
| `validation_result.outcome` | `TEXT` | `NN` | Pass/fail outcome; proposed labels and approved vocabulary remain provisional. |
| `validation_result.reason_code` | `TEXT` | `NULL` | Reason/technical condition code for a non-passing result. |
| `validation_result.unresolved_marker` | `TEXT` | `NULL` | Explicit unresolved marker when no approved reason code applies. |
| `validation_result.source_location` | `TEXT` | `NULL` | Source location where available. |
| `validation_result.stage_context` | `TEXT` | `NULL` | Processing-stage context; provisional. |
| `validation_result.completeness_observations` | `JSONB` | `NULL` | Completeness observations where recorded; shape provisional. |
| `validation_result.recorded_at` | `TIMESTAMPTZ` | `NN` | Record creation time. |

`[Assumption]` Proposed constraints for this group: `CK` that exactly one of `subject_file_id` / `subject_record_id` is present and matches `validation_level`; `CK` that a non-passing result carries `reason_code` or `unresolved_marker`; partial unique indexes on `(run_id, subject_file_id)` and `(run_id, subject_record_id)` enforce at most one subject-level result per run. §4.3 explains why this is one subject-level outcome, not an aggregate findings collection.

`[Verified Fact]` `source_file.file_content` preserves the exact original file bytes. `raw_source_record.original_payload` is only an extracted structured representation: JSONB does not guarantee preservation of original field ordering, duplicate field names, or lexical formatting. Those byte-level and formatting details remain preserved only in the original file content; `original_payload` must not be treated as a formatting-preserving copy.

#### 3.2.2 Canonical data, run context, and comparisons

| Relation.column | Proposed type | Key / null | Purpose and proposed constraints |
| :--- | :--- | :--- | :--- |
| `canonical_record.canonical_record_id` | `UUID` | `PK`, `NN` | Derived source-faithful record. |
| `canonical_record.run_id` | `UUID` | `FK` → `reconciliation_run`, `NN` | Run scope; `UQ (run_id, canonical_record_id)` for composite references. |
| `canonical_record.raw_record_id` | `UUID` | `FK` → `raw_source_record`, `NN` | Provenance to preserved raw evidence; `UQ (run_id, raw_record_id)` allows at most one canonical record per raw record per run. |
| `canonical_record.validation_result_id` | `UUID` | `FK`, `NN` | Composite `FK (run_id, validation_result_id)` → `validation_result (run_id, validation_result_id)`. |
| `canonical_record.represented_entity_type` | `TEXT` | `NN` | Canonical entity type; values remain provisional (`OQ-003`, `OQ-005`). |
| `canonical_record.contract_version` | `TEXT` | `NN` | Canonical contract version used; contract versioning remains provisional. |
| `canonical_record.supplied_identifiers` | `JSONB` | `NULL` | Supplied identifiers preserved as supplied; provisional shape. |
| `canonical_record.supplied_references` | `JSONB` | `NULL` | Supplied references preserved as supplied; provisional shape. |
| `canonical_record.source_status_context` | `TEXT` | `NULL` | Supplied status/lifecycle context; vocabulary provisional. |
| `canonical_record.source_date_context` | `JSONB` | `NULL` | Distinct supplied dates/timestamps; provisional shape. |
| `canonical_amount.amount_id` | `UUID` | `PK`, `NN` | Typed exact-decimal amount row. |
| `canonical_amount.run_id`, `.canonical_record_id` | `UUID` | `FK`, `NN` | Composite `FK (run_id, canonical_record_id)` → `canonical_record (run_id, canonical_record_id)`. |
| `canonical_amount.concept` | `TEXT` | `NN` | Financial meaning (for example order value, captured, refunded, settlement gross, documented component, net payout, bank credit); controlled list provisional. |
| `canonical_amount.amount_value` | `NUMERIC` | `NULL` | Exact decimal value; unconstrained pending precision/scale approval; no floating point, default zero, or database rounding. |
| `canonical_amount.currency` | `TEXT` | `NN` | `CK (currency = 'EGP')`. |
| `canonical_amount.availability` | `TEXT` | `NN` | Availability state; controlled labels provisional. `CK` requires a non-null value for the available state and `NULL` for unavailable/missing states. |
| `rule_configuration_version.rule_version_id` | `UUID` | `PK`, `NN` | Immutable declared rule/configuration version. |
| `rule_configuration_version.version_label` | `TEXT` | `NN`, `UQ` | Human-readable version identity. |
| `rule_configuration_version.configuration_format_version` | `TEXT` | `NN` | Shape version of the stored definition. |
| `rule_configuration_version.definition_payload` | `JSONB` | `NN` | Declared rule content; shape provisional; no rule semantics are encoded by the schema. |
| `rule_configuration_version.provisional_label` | `TEXT` | `NULL` | Marks a provisional rule set where applicable. |
| `rule_configuration_version.declared_at` | `TIMESTAMPTZ` | `NN` | Declaration time. |
| `reconciliation_run.run_id` | `UUID` | `PK`, `NN` | One execution. |
| `reconciliation_run.snapshot_id` | `UUID` | `FK` → `input_snapshot`, `NN` | Exactly one snapshot per run. |
| `reconciliation_run.rule_version_id` | `UUID` | `FK` → `rule_configuration_version`, `NN` | Exactly one rule/configuration version per run. |
| `reconciliation_run.declared_scope` | `JSONB` | `NN` | Declared stages and boundaries; shape provisional. |
| `reconciliation_run.run_status` | `TEXT` | `NN` | Lifecycle status; approved vocabulary provisional. |
| `reconciliation_run.started_at` | `TIMESTAMPTZ` | `NN` | Start time. |
| `reconciliation_run.completed_at` | `TIMESTAMPTZ` | `NULL` | Terminal completion time where reached. |
| `reconciliation_run.limitation_context` | `JSONB` | `NULL` | Declared limitations/partial completion context; shape provisional. |
| `run_stage_outcome.stage_outcome_id` | `UUID` | `PK`, `NN` | Per-subject stage processing outcome, separate from boundary disposition. |
| `run_stage_outcome.matching_run_id` | `UUID` | `FK` → `matching_run`, `NN` | Run scope. References the existing `matching_run` aggregate (`ADR-012`). |
| `run_stage_outcome.stage_name` | `TEXT` | `NN` | Declared stage; controlled vocabulary provisional. |
| `run_stage_outcome.subject_target_id` | `UUID` | `FK` → `reference_target`, `NN` | Subject (for example raw record, canonical record, unit, or run). Subject-kind compatibility with the stage and run is transactionally validated. |
| `run_stage_outcome.processing_outcome` | `TEXT` | `NN` | Processed/rejected/not-applicable/limitation outcome; controlled vocabulary provisional. |
| `run_stage_outcome.reason_code` | `TEXT` | `NULL` | Reason code where applicable. |
| `run_stage_outcome.unresolved_marker` | `TEXT` | `NULL` | Explicit unresolved marker where no reason code applies. |
| `run_stage_outcome.recorded_at` | `TIMESTAMPTZ` | `NN` | Record creation time. |
| `run_comparison.comparison_id` | `UUID` | `PK`, `NN` | One baseline/target comparison. |
| `run_comparison.baseline_run_id` | `UUID` | `FK` → `reconciliation_run`, `NN` | Baseline run. |
| `run_comparison.target_run_id` | `UUID` | `FK` → `reconciliation_run`, `NN` | Target run; `UQ (baseline_run_id, target_run_id)`. |
| `run_comparison.baseline_identity_definition_ref` | `TEXT` | `NN` | Identity definition declared by the baseline run's rule/configuration version; component list limited by `OQ-004`. |
| `run_comparison.target_identity_definition_ref` | `TEXT` | `NN` | Identity definition declared by the target run. Must equal the baseline reference; equality is enforced because comparison is refused on mismatch ([run-comparison-design.md](./run-comparison-design.md) §3.1). |
| `run_comparison.comparability_state` | `TEXT` | `NN` | `CK` in `Identical Condition`, `Different Declared Condition`, `Not Comparable`. |
| `run_comparison.completion_state` | `TEXT` | `NN` | `CK` in proposed values `Complete`, `Partial`, `Refused`; a refused comparison holds no items. |
| `run_comparison.limitations` | `TEXT` | `NULL` | Explicit statement of boundaries excluded, unidentifiable outcomes, identity collisions, and unavailable evidence. |
| `run_comparison.created_at` | `TIMESTAMPTZ` | `NN` | Record creation time. |
| `run_comparison_item.comparison_item_id` | `UUID` | `PK`, `NN` | One comparison difference. |
| `run_comparison_item.comparison_id` | `UUID` | `FK` → `run_comparison`, `NN` | Owning comparison. |
| `run_comparison_item.baseline_run_id`, `.baseline_outcome_id` | `UUID` | `NULL` | Both present or both absent; composite `FK (baseline_run_id, baseline_outcome_id)` → `boundary_outcome (run_id, boundary_outcome_id)`. |
| `run_comparison_item.target_run_id`, `.target_outcome_id` | `UUID` | `NULL` | Both present or both absent; composite `FK (target_run_id, target_outcome_id)` → `boundary_outcome (run_id, boundary_outcome_id)`. |
| `run_comparison_item.category` | `TEXT` | `NN` | `CK` in proposed values `added`, `dropped`, `changed`, `regrouped`, `unchanged`; `CK` also enforces their baseline/target presence shape. One item per identity per comparison. |
| `run_comparison_item.comparison_unit_identity_key` | `TEXT` | `NN` | Declared identity key for the boundary, derived from declared identity components only. Never a generated surrogate ([run-comparison-design.md](./run-comparison-design.md) §3.2). |
| `run_comparison_item.boundary` | `TEXT` | `NN` | Boundary of the compared identity; both sides must share it. |
| `run_comparison_item.identity_state` | `TEXT` | `NN` | `CK` in `Resolved`, `Unidentifiable`, `Collision`. Only `Resolved` items carry a classification and paired outcome references. |
| `run_comparison_item.difference_detail` | `JSONB` | `NULL` | Per-attribute differences with both values and explicit unavailable markers; populated for `changed` and `regrouped` items. |

`[Assumption]` The baseline/target run identifiers on each comparison item must equal the owning comparison's runs; this is transactionally validated because nullable comparison shapes and ordinary foreign keys cannot express the whole rule. §7.2 keeps the comparison structure distinct from the open identity component list (`OQ-004`).

#### 3.2.3 Comparison units, outcomes, and composition

| Relation.column | Proposed type | Key / null | Purpose and proposed constraints |
| :--- | :--- | :--- | :--- |
| `comparison_unit.comparison_unit_id` | `UUID` | `PK`, `NN` | One derived item evaluated at one boundary. |
| `comparison_unit.run_id` | `UUID` | `FK` → `reconciliation_run`, `NN` | Run scope; `UQ (run_id, comparison_unit_id)` for composite references. |
| `comparison_unit.boundary` | `TEXT` | `NN` | Declared boundary; approved boundary vocabulary provisional. |
| `comparison_unit.composition` | `TEXT` | `NN` | `CK` in `1:1`, `1:N`, `N:1`. |
| `comparison_unit.eligibility_state` | `TEXT` | `NN` | `CK` in proposed values `Eligible`, `Ineligible`, `Undetermined`; no eligibility rule is encoded. |
| `comparison_unit.eligibility_basis` | `TEXT` | `NULL` | Declared eligibility basis or provisional rule reference; content remains open (`OQ-004`, `OQ-010`, `OQ-024`). |
| `comparison_unit.recorded_at` | `TIMESTAMPTZ` | `NN` | Record creation time. |
| `comparison_unit_member.run_id` | `UUID` | `NN` | Run scope. |
| `comparison_unit_member.comparison_unit_id` | `UUID` | `NN` | Member unit. |
| `comparison_unit_member.canonical_record_id` | `UUID` | `NN` | Member canonical record. |
| `comparison_unit_member` key and references | — | `PK (comparison_unit_id, canonical_record_id)` | Composite `FK (run_id, comparison_unit_id)` → `comparison_unit (run_id, comparison_unit_id)` and `FK (run_id, canonical_record_id)` → `canonical_record (run_id, canonical_record_id)`; at least one member per unit is transactionally validated. |
| `boundary_outcome.boundary_outcome_id` | `UUID` | `PK`, `NN` | One boundary disposition. |
| `boundary_outcome.run_id` | `UUID` | `FK` → `reconciliation_run`, `NN` | Run scope; `UQ (run_id, boundary_outcome_id)` for comparison references. |
| `boundary_outcome.comparison_unit_id` | `UUID` | `NN` | Evaluated unit; composite `FK (run_id, comparison_unit_id)` → `comparison_unit (run_id, comparison_unit_id)`; `UQ (run_id, comparison_unit_id)` enforces at most one outcome per unit. |
| `boundary_outcome.boundary` | `TEXT` | `NN` | Boundary of the outcome; must match the unit's boundary transactionally. |
| `boundary_outcome.disposition` | `TEXT` | `NN` | `CK` in `Confirmed Match`, `Ambiguous Candidate`, `Unmatched / Exception`; no rank, score, or selection column exists. |
| `boundary_outcome.disposition_provenance` | `TEXT` | `NN` | `CK` in `caller_declared`, `engine_evaluated` (`ADR-011`). Non-null with no server default. States the producing code path. Never derived from `disposition`, `reason_code`, `unresolved_marker`, child rows, or the rule version. |
| `boundary_outcome.reason_code` | `TEXT` | `NULL` | Reason category where available; taxonomy remains provisional. |
| `boundary_outcome.unresolved_marker` | `TEXT` | `NULL` | Explicit unresolved marker; `CK` requires `reason_code` or `unresolved_marker`. |
| `boundary_outcome.recorded_at` | `TIMESTAMPTZ` | `NN` | Record creation time. |
| `match_group.match_group_id` | `UUID` | `PK`, `NN` | Confirmed composition only. |
| `match_group.run_id` | `UUID` | `FK` → `reconciliation_run`, `NN` | Run scope; `UQ (run_id, match_group_id)`. |
| `match_group.boundary_outcome_id` | `UUID` | `NN`, `UQ` | Composite `FK (run_id, boundary_outcome_id)` → `boundary_outcome (run_id, boundary_outcome_id)`; at most one group per outcome. |
| `match_group_member.run_id` | `UUID` | `NN` | Run scope. |
| `match_group_member.match_group_id` | `UUID` | `NN` | Owning group; composite `FK (run_id, match_group_id)` → `match_group (run_id, match_group_id)`. |
| `match_group_member.canonical_record_id` | `UUID` | `NN` | Member record; composite `FK (run_id, canonical_record_id)` → `canonical_record (run_id, canonical_record_id)`. |
| `match_group_member` key | — | `PK (match_group_id, canonical_record_id)` | Membership in the outcome's unit is transactionally validated; at least one member per group is transactionally validated. |
| `candidate_set.candidate_set_id` | `UUID` | `PK`, `NN` | Unresolved candidate composition only. |
| `candidate_set.run_id` | `UUID` | `FK` → `reconciliation_run`, `NN` | Run scope; `UQ (run_id, candidate_set_id)`. |
| `candidate_set.boundary_outcome_id` | `UUID` | `NN`, `UQ` | Composite `FK (run_id, boundary_outcome_id)` → `boundary_outcome (run_id, boundary_outcome_id)`; at most one candidate set per outcome. |
| `candidate_set_member.run_id` | `UUID` | `NN` | Run scope. |
| `candidate_set_member.candidate_set_id` | `UUID` | `NN` | Owning set; composite `FK (run_id, candidate_set_id)` → `candidate_set (run_id, candidate_set_id)`. |
| `candidate_set_member.canonical_record_id` | `UUID` | `NN` | Candidate record; composite `FK (run_id, canonical_record_id)` → `canonical_record (run_id, canonical_record_id)`. |
| `candidate_set_member` key | — | `PK (candidate_set_id, canonical_record_id)` | No rank, score, preference, or selected-candidate column; membership in the outcome's run is enforced, while unit relevance is transactionally validated. |

`[Assumption]` Proposed constraints for this group: unit creation, eligibility, processing, and outcome are distinct (see §4.2). A `boundary_outcome` row is permitted only for an eligible unit that is either recorded by the declared-recording path or reaches boundary evaluation. An `engine_evaluated` row requires a completed evaluation of that unit under the bound rule/configuration version. A `caller_declared` row requires an explicit caller declaration and implies no evaluation. When boundary evaluation completes, exactly one `engine_evaluated` outcome is required for every eligible unit that reached it; a `caller_declared` row never satisfies that requirement. Eligible units not evaluated because a run failed or stopped early receive no fabricated `engine_evaluated` outcome, and absence of an outcome never means a declared one. The database enforces at most one outcome per unit, while required-outcome, forbidden-outcome, and provenance cases are transaction/completion invariants. Match groups and candidate sets are append-only and cannot both apply to one outcome; disposition-kind alignment is cross-table and transactionally validated. A `caller_declared` outcome may carry a disposition-aligned group or candidate set; that composition is declared, and it does not establish evaluation or evidence sufficiency.

#### 3.2.4 Conditions, evidence, and shared reference targets

| Relation.column | Proposed type | Key / null | Purpose and proposed constraints |
| :--- | :--- | :--- | :--- |
| `financial_discrepancy_condition.condition_id` | `UUID` | `PK`, `NN` | One observable financial condition, not a root-cause or loss finding. |
| `financial_discrepancy_condition.run_id` | `UUID` | `FK` → `reconciliation_run`, `NN` | Run scope; `UQ (run_id, condition_id)`. |
| `financial_discrepancy_condition.boundary_outcome_id` | `UUID` | `NN` | Composite `FK (run_id, boundary_outcome_id)` → `boundary_outcome (run_id, boundary_outcome_id)`. |
| `financial_discrepancy_condition.category_code` | `TEXT` | `NN` | Proposed taxonomy code/label; taxonomy remains provisional (`discrepancy-and-exception-taxonomy.md`). |
| `financial_discrepancy_condition.unresolved_marker` | `TEXT` | `NULL` | Explicit unresolved marker where classification is incomplete. |
| `financial_discrepancy_condition.recorded_at` | `TIMESTAMPTZ` | `NN` | Record creation time. |
| `financial_condition_amount.amount_id` | `UUID` | `PK`, `NN` | One typed amount associated with a financial condition. |
| `financial_condition_amount.run_id`, `.condition_id` | `UUID` | `FK`, `NN` | Composite `FK (run_id, condition_id)` → `financial_discrepancy_condition (run_id, condition_id)`. |
| `financial_condition_amount.amount_role` | `TEXT` | `NN` | Distinct role such as compared amount, documented component, or unexplained residual; controlled roles provisional (`OQ-012`, `OQ-014`). |
| `financial_condition_amount.component_kind` | `TEXT` | `NULL` | Optional documented-component kind where approved; values provisional. |
| `financial_condition_amount.amount_value` | `NUMERIC` | `NULL` | Exact decimal value; unconstrained pending precision/scale approval; no database rounding or derived values. |
| `financial_condition_amount.currency` | `TEXT` | `NN` | `CK (currency = 'EGP')`. |
| `financial_condition_amount.availability` | `TEXT` | `NN` | Controlled availability state; `CK` pairs available state with non-null value and unavailable/missing state with `NULL`. |
| `technical_processing_condition.condition_id` | `UUID` | `PK`, `NN` | One technical condition, kept separate from financial conditions and boundary dispositions. |
| `technical_processing_condition.matching_run_id` | `UUID` | `FK` → `matching_run`, `NN` | Run scope. References the existing `matching_run` aggregate (`ADR-012`). |
| `technical_processing_condition.subject_target_id` | `UUID` | `FK` → `reference_target`, `NN` | Exactly one real subject target; kind-to-scope and run alignment are transactionally validated. |
| `technical_processing_condition.scope_kind` | `TEXT` | `NN` | Stage-level subject scope: `source_file`, `raw_source_record`, `validation_result`, `canonical_record`, `comparison_unit`, or `reconciliation_run` (the existing reference-target token for a `matching_run` row). These exact tokens are approved (§3.2.5). Comparison-scoped conditions stay in `run_comparison_technical_condition` (`ADR-012`). |
| `technical_processing_condition.condition_code` | `TEXT` | `NULL` | Technical condition code where available. |
| `technical_processing_condition.unresolved_marker` | `TEXT` | `NULL` | Explicit unresolved marker; `CK` requires `condition_code` or `unresolved_marker`. |
| `technical_processing_condition.recorded_at` | `TIMESTAMPTZ` | `NN` | Record creation time. |
| `evidence_packet.evidence_packet_id` | `UUID` | `PK`, `NN` | Evidence artifact for one boundary outcome. |
| `evidence_packet.run_id` | `UUID` | `FK` → `reconciliation_run`, `NN` | Run scope; `UQ (run_id, evidence_packet_id)`. |
| `evidence_packet.boundary_outcome_id` | `UUID` | `NN`, `UQ` | Composite `FK (run_id, boundary_outcome_id)` → `boundary_outcome (run_id, boundary_outcome_id)`; at most one packet per outcome. |
| `evidence_packet.assembled_at` | `TIMESTAMPTZ` | `NN` | Assembly time. |
| `evidence_reference.evidence_reference_id` | `UUID` | `PK`, `NN` | Link from a packet to one existing target. |
| `evidence_reference.run_id`, `.evidence_packet_id` | `UUID` | `FK`, `NN` | Composite `FK (run_id, evidence_packet_id)` → `evidence_packet (run_id, evidence_packet_id)`. `UQ (run_id, evidence_packet_id, evidence_reference_id)` supports marker links. |
| `evidence_reference.target_id` | `UUID` | `FK` → `reference_target`, `NN` | Single reference to a target row; target existence and exactly-one-target shape are enforced by `reference_target`. |
| `evidence_reference.cited_location` | `TEXT` | `NULL` | Cited source location/context where useful. |
| `evidence_reference.cited_value_context` | `TEXT` | `NULL` | Cited value context where useful; provisional. |
| `evidence_marker.evidence_marker_id` | `UUID` | `PK`, `NN` | Explicit marker when evidence is missing, unavailable, contradictory, or unresolved. |
| `evidence_marker.run_id`, `.evidence_packet_id` | `UUID` | `FK`, `NN` | Composite `FK (run_id, evidence_packet_id)` → `evidence_packet (run_id, evidence_packet_id)`. |
| `evidence_marker.marker_kind` | `TEXT` | `NN` | `CK` in proposed marker kinds (available, missing, unavailable, contradictory, unresolved); vocabulary provisional. |
| `evidence_marker.marker_context` | `TEXT` | `NULL` | Supporting marker context without a fabricated target link. |
| `evidence_marker.related_reference_id` | `UUID` | `NULL` | Optional same-packet reference; composite `FK (run_id, evidence_packet_id, related_reference_id)` → `evidence_reference`; null when the target is missing. |
| `reference_target.target_id` | `UUID` | `PK`, `NN` | Shared target row for polymorphic references. |
| `reference_target.target_kind` | `TEXT` | `NN` | `CK` in proposed kinds: `source_file`, `raw_source_record`, `validation_result`, `canonical_record`, `comparison_unit`, `financial_discrepancy_condition`, `reconciliation_run`, `run_comparison`. |
| `reference_target.source_file_id` | `UUID` | `FK` → `source_file`, `NULL` | Target column for `source_file`. |
| `reference_target.raw_source_record_id` | `UUID` | `FK` → `raw_source_record`, `NULL` | Target column for `raw_source_record`. |
| `reference_target.validation_result_id` | `UUID` | `FK` → `validation_result`, `NULL` | Target column for `validation_result`. |
| `reference_target.canonical_record_id` | `UUID` | `FK` → `canonical_record`, `NULL` | Target column for `canonical_record`. |
| `reference_target.comparison_unit_id` | `UUID` | `FK` → `comparison_unit`, `NULL` | Target column for `comparison_unit`. |
| `reference_target.financial_discrepancy_condition_id` | `UUID` | `FK` → `financial_discrepancy_condition`, `NULL` | Target column for `financial_discrepancy_condition`. |
| `reference_target.reconciliation_run_id` | `UUID` | `FK` → `reconciliation_run`, `NULL` | Target column for `reconciliation_run`. |
| `reference_target.run_comparison_id` | `UUID` | `FK` → `run_comparison`, `NULL` | Target column for `run_comparison`. |
| `reference_target` exact-one constraint | — | `CK` | Exactly one of the eight target columns is non-null, and it matches `target_kind`. Every referenced row must exist through its real foreign key; updates/deletes are restricted. |

`[Assumption]` Proposed constraints for this group: all condition and packet child rows are same-run through composite foreign keys; foreign keys default to restrict-on-update/delete. `financial_discrepancy_condition` and `technical_processing_condition` remain separate relations with no conversion path. `reference_target` is the provisional shared-target direction; its limitations are described in §4.4.

#### 3.2.5 Technical processing vocabulary — approved (Phase 8.12)

`[Project Decision]` On `2026-12-31`, the Project Owner formally approved Phase 8.12 (Technical Processing Path) and approved the exact token values and `STAGE_SCOPE_KINDS` compatibility map below (`ADR-012`). The tokens match the implemented domain contracts, database check constraints, and migration. No runtime behavior changed. `reconciliation_run` is a reference-target token only; it resolves to an existing `matching_run` database row and does not represent a separate aggregate or database entity.

**Stage names (`run_stage_outcome.stage_name`)**

| Exact token | Meaning | Applicable subject scope | Why required | Grounding |
| :--- | :--- | :--- | :--- | :--- |
| `ingestion_and_validation` | Ingestion and validation stage result for a subject. | `source_file`, `raw_source_record`, `validation_result`, `reconciliation_run` | Records stage results for execution step 3. | Design semantics (step 3); snake_case token is an engineering choice. |
| `canonical_processing` | Canonical processing stage result for a subject. | `raw_source_record`, `validation_result`, `canonical_record`, `reconciliation_run` | Records stage results for execution step 4. | Design semantics (step 4); token is an engineering choice. |
| `comparison_unit_preparation` | Comparison unit preparation stage result for a subject. | `canonical_record`, `comparison_unit`, `reconciliation_run` | Records stage results for execution step 5. | Design semantics (step 5); token is an engineering choice. |
| `matching_evaluation` | Boundary matching evaluation stage result for a subject. | `comparison_unit`, `reconciliation_run` | Records stage results for execution step 6. | Design semantics (step 6); token is an engineering choice. |
| `run_completion` | Run completion stage result for the run subject. | `reconciliation_run` | Records stage results for execution step 8. | Design semantics (step 8); token is an engineering choice. |

**Processing outcomes (`run_stage_outcome.processing_outcome`)**

| Exact token | Meaning | Applicable stage or scope | Why required | Grounding |
| :--- | :--- | :--- | :--- | :--- |
| `processed` | The subject was processed successfully at the stage. | Any stage, for its applicable scopes | Reports completed stage processing. | Design semantics (processed successfully); token is an engineering choice. |
| `rejected` | The subject was rejected at the stage; requires a `reason_code` or `unresolved_marker`. | Any stage that can reject a subject | Keeps rejection distinct from a financial disposition. | Design semantics (rejected with reason or unresolved marker); token is an engineering choice. |
| `not_applicable` | The stage does not apply to the subject. | Any stage, for its applicable scopes | Prevents a missing result from being read as processed or rejected. | Design semantics (not applicable); token is an engineering choice. |
| `limited_not_executed` | The stage was limited or not executed; requires a `reason_code` or `unresolved_marker`. | Any stage where execution is limited or skipped | Makes partial coverage explicit. | Design semantics (limited/not executed with reason or unresolved marker); token is an engineering choice. |

**Scope kinds (`technical_processing_condition.scope_kind`)**

| Exact token | Meaning | Applicable stage or scope | Why required | Grounding |
| :--- | :--- | :--- | :--- | :--- |
| `source_file` | One supplied source file. | `ingestion_and_validation` | Links a condition to preserved file evidence. | Design semantics (file scope); token matches the existing relation. |
| `raw_source_record` | One preserved raw source record. | `ingestion_and_validation`, `canonical_processing` | Links a condition to one preserved record. | Design semantics (record scope); token matches the existing relation. |
| `validation_result` | One validation result row. | `ingestion_and_validation`, `canonical_processing` | Links a condition to a recorded validation result. | Design semantics; token matches the existing relation. |
| `canonical_record` | One canonical record row. | `canonical_processing`, `comparison_unit_preparation` | Links a condition to a derived canonical record. | Design semantics (record scope); token matches the existing relation. |
| `comparison_unit` | One comparison unit row. | `comparison_unit_preparation`, `matching_evaluation` | Links a condition to the unit being processed or evaluated. | Design semantics (unit scope); token matches the existing relation. |
| `reconciliation_run` | The run-level subject, resolving to a `matching_run` row. | All five stages; the only scope for `run_completion` | Represents a run-level condition or stage result. | Existing shared reference-target token; the name is an engineering choice and does not name a separate aggregate (`ADR-012`). |

**Stage-to-subject compatibility (`STAGE_SCOPE_KINDS` in the domain contract)**

| Stage token | Allowed scope tokens | Why this compatibility |
| :--- | :--- | :--- |
| `ingestion_and_validation` | `source_file`, `raw_source_record`, `validation_result`, `reconciliation_run` | Validation results concern files, records, their results, or the run-level operation. |
| `canonical_processing` | `raw_source_record`, `validation_result`, `canonical_record`, `reconciliation_run` | Canonicalization reads raw records and validation results and writes canonical records. |
| `comparison_unit_preparation` | `canonical_record`, `comparison_unit`, `reconciliation_run` | Unit preparation consumes canonical records and produces comparison units. |
| `matching_evaluation` | `comparison_unit`, `reconciliation_run` | Matching evaluates comparison units at a boundary. |
| `run_completion` | `reconciliation_run` | Run completion is a run-level operation only. |

The database `CHECK` constraints on both tables accept exactly these approved tokens. The approved stage-to-scope map is enforced in the repository contract, not by a database constraint.

---

## 4. Relationships and Referential Integrity

### 4.1 Structural Relationships

- **Snapshot and input:** One `input_snapshot` contains zero or many `source_file` rows; one `source_file` contains zero or many `raw_source_record` rows. A file that cannot be read may have zero raw records (`PR-001`–`PR-005`). Snapshot membership is fixed once declared.
- **Run binding:** One `reconciliation_run` references exactly one `input_snapshot` and one `rule_configuration_version`. Multiple runs may reuse the same snapshot and rule version. Validation, canonical, stage, unit, outcome, condition, comparison, and evidence rows carry `run_id` so results cannot mix across runs.
- **Preserved record to derived data:** `validation_result` evaluates one source file or one raw record. Within one run, a valid raw record produces at most one `canonical_record`; invalid or rejected records remain traceable through validation and stage outcomes but produce no canonical record.
- **Composition:** One `canonical_record` has zero or many `canonical_amount` rows and may participate in zero or many `comparison_unit` rows through `comparison_unit_member`. Membership supports `1:1`, `1:N`, and `N:1` compositions without forcing pairing or resolving the preserved settlement-to-bank cardinality wording conflict ([company-profile.md](../01-business/company-profile.md) §5.4 versus `BR-010`).
- **Outcomes and composition:** A `boundary_outcome` is associated with one `comparison_unit` and its disposition is one of the three defined values. Each outcome also records `disposition_provenance`: `engine_evaluated` for an outcome the engine produced by evaluation, or `caller_declared` for a disposition supplied by an external caller (`ADR-011`). A `Confirmed Match` outcome has one `match_group` and no candidate set; an `Ambiguous Candidate` outcome has one `candidate_set` and no match group; an `Unmatched / Exception` outcome has neither. A declared outcome follows the same disposition-aligned structure; its composition is declared, not evaluated. These are cross-table invariants because a foreign key cannot test another table's disposition or child existence.
- **Conditions:** One boundary outcome may have zero or many `financial_discrepancy_condition` rows; each condition has zero or many `financial_condition_amount` rows. Documented components and unexplained residuals remain distinct. `technical_processing_condition` is separate and references a source file, raw source record, validation result, canonical record, comparison unit, or matching run according to its scope. Comparison-scoped technical conditions stay in `run_comparison_technical_condition` with the Phase 8.11 comparison tables; they are not stored in `technical_processing_condition` (`ADR-012`).
- **Evidence:** One `boundary_outcome` has one `evidence_packet` (target invariant); a packet has zero or many `evidence_reference` and `evidence_marker` rows. A missing target is represented by a marker, never by a fabricated reference. One marker may optionally relate to a reference in the same packet.

### 4.2 Eligibility and Processing State

The following states are distinct and must not be collapsed:

| State | Representation | Important limitation |
| :--- | :--- | :--- |
| **Created** | A `comparison_unit` row exists with run, boundary, composition, member rows, and provenance. | Creation alone does not mean the unit is eligible, processed, or actionable. |
| **Eligible** | `comparison_unit.eligibility_state` records `Eligible`, `Ineligible`, or `Undetermined`, with optional `eligibility_basis`. | Eligibility semantics remain open (`OQ-004`, `OQ-010`, `OQ-024`); no rule is encoded in the schema. `Undetermined` remains explicit where rules or basis are unresolved. |
| **Processed** | A `run_stage_outcome` records the stage-level processing result for the unit or other subject. | Stage processing outcome is not a boundary disposition. A unit with no completed stage outcome is not-yet-processed; a terminal run with such a gap must record a limitation rather than an outcome. |
| **Boundary outcome** | Exactly one `boundary_outcome` row for an eligible comparison unit that is recorded by the declared-recording path or reaches boundary evaluation, with its disposition, its `disposition_provenance`, and its reason/unresolved marker. | `Unmatched / Exception` exists only when explicitly recorded as that disposition. An `engine_evaluated` row exists only after evaluation completes. A `caller_declared` row states a declared disposition and implies no evaluation. Ineligible, undetermined, or not-yet-processed units have no outcome row, and an eligible unit not evaluated because the run failed or stopped early also has no `engine_evaluated` outcome row: absence is **not** `Unmatched / Exception`, and no outcome may be fabricated. |

`[Verified Fact]` Completion invariant: every eligible comparison unit that reaches boundary evaluation must have exactly one `engine_evaluated` boundary outcome when that evaluation completes. An eligible unit not evaluated because the run failed or stopped early must not receive a fabricated boundary outcome. A `caller_declared` outcome never satisfies this invariant and never counts as evaluated coverage. Run completion status, unit eligibility, processing progress, boundary disposition, and provenance remain separate; unevaluated or unprocessed units stay visible through eligibility state, run status/limitations, and stage or technical conditions.

`[Project Decision]` One outcome exists per `(run_id, comparison_unit_id)`. A `caller_declared` outcome is never replaced, mutated, or converted into an `engine_evaluated` outcome. A later evaluation of the same underlying unit requires a new Matching Run and its own `comparison_unit` row.

`[Verified Fact]` No schema constraint chooses eligibility. A failed or partial run preserves created units and any recorded outcomes; excluded or unprocessed units stay visible through eligibility state, stage outcomes, and technical conditions.

### 4.3 Validation Result Cardinality

[data-contracts-and-schemas.md](./data-contracts-and-schemas.md) §3 defines a **Validation Result** as one file-level or record-level technical validation outcome with a pass/fail result, a reason or unresolved marker, and source location where available. [ingestion-and-validation-design.md](./ingestion-and-validation-design.md) describes a validation result for an invalid or rejected record and records ingestion/validation errors as structured technical conditions or validation results. The Validation Result Contract has no findings collection or array.

`[Assumption]` The proposed design therefore keeps **one subject-level validation result per subject per run**. It represents one recorded subject-level outcome, with one reason/condition code (or unresolved marker); it is **not** an aggregate row containing multiple individual findings. Additional technical findings for the same subject, if declared validation rules produce more than one, are recorded as separate `technical_processing_condition` rows scoped to that subject and run; they do not overwrite the validation result, create extra validation-result rows, or become financial conditions. If a future contract version explicitly adopts multiple findings per result, that requires contract and schema versioning rather than reinterpreting this unique constraint.

### 4.4 Polymorphic Evidence and Condition References

`[Assumption]` Two relational approaches were evaluated for references that may target more than one relation:

| Approach | Advantages | Trade-offs |
| :--- | :--- | :--- |
| **Multiple nullable foreign-key columns + exactly-one check** on each referencing row. | Direct real foreign keys; simple lookup; no extra join. | Several sparse nullable columns on each referencing table; every new target kind alters every referencing table; target-kind compatibility checks can become repetitive. |
| **Shared reference-target row** (`reference_target`): one row has nullable real foreign keys to each possible target kind plus an exactly-one-target check, and consumers hold one foreign key to `reference_target.target_id`. | Every reference resolves through a real foreign key to exactly one existing target; a single target reference in consumers; centralized change for target kinds. | Extra join/table and migration when a target kind is added; target-kind subsets allowed for evidence versus technical conditions, run alignment, and scope compatibility still require composite or transactional checks. |

`[Assumption]` The provisional direction is the **shared `reference_target` structure** for both `evidence_reference` and `technical_processing_condition.subject_target_id`. The design does **not** use an unconstrained `target_type`/`target_id` pair and does not claim full relational integrity for such a pair. `reference_target` still needs a check that exactly one of its eight nullable target foreign keys is present and matches `target_kind`. Its limitations are: evidence references must be restricted to the evidence-target kinds and technical conditions to their allowed scope kinds, both validated transactionally unless later expressed as composite constraints; run-scoped targets must align with the referencing condition/packet run transactionally; and target rows must not be deleted while referenced (restrict). Neither `evidence_reference` nor `technical_processing_condition` stores target kind or target ID without a foreign key.

### 4.5 Same-Run Isolation and Referential Behavior

- **Composite foreign keys (ordinary relational enforcement):** run-scoped parents expose `UQ (run_id, <pk>)`; children carry `run_id` and reference parents with `(run_id, parent_id)`. This covers validation-to-canonical, canonical amounts, stage/condition/outcome/packet/evidence children, unit members, match/candidate composition, and comparison items referencing outcomes.
- **Logical composite alignment requiring validation:** comparison-item run pairs must match the owning comparison's baseline/target runs; an outcome's boundary must match its unit's boundary; match/candidate members must belong to the relevant outcome's unit; `technical_processing_condition` scope must match its subject kind and run; evidence target run/kind and marker relationships must fit the packet.
- **Invariants no ordinary foreign key can enforce:** every eligible comparison unit that reaches boundary evaluation has exactly one outcome when that evaluation completes; an eligible unit not evaluated because the run failed or stopped early has no outcome (never a fabricated one); ineligible/undetermined units never have one; a canonical record's validation result is a passing result for that same raw record; qualifying outcomes have the matching child group/candidate set and non-qualifying outcomes have neither; groups/candidate sets require at least one member; units require at least one member; every recorded outcome has an evidence packet at completion; and packet absence is a run/workflow failure rather than fabricated evidence. These are deferred transaction/completion checks and verification tests, not business rules stored in the schema.
- **Referential behavior:** retained history uses restrict-on-update/delete foreign keys by default. No relationship cascades deletion into preserved evidence, run history, outcomes, evidence packets, or reference targets.

---

## 5. Constraints and Data Integrity

| Constraint Type | Proposed Use |
| :--- | :--- |
| **Primary key** | Stable internal surrogate identity for every relation. Keys are not business identifiers or new global project identifiers. |
| **Foreign key** | Real references between preserved evidence, derived records, runs, outcomes, conditions, and evidence. Default behavior is restrict-on-update/delete; same-run children use composite `(run_id, parent_id)` foreign keys where the parent exposes `UQ (run_id, <pk>)`. |
| **Unique constraint** | Core one-only and natural uniqueness rules: one file ordinal per snapshot; one subject-level validation result per subject per run (partial unique indexes for file and record subjects); one canonical record per raw record per run; one boundary outcome per unit, which also means one provenance value per unit because an outcome is never replaced; one match group or candidate set per outcome (separate `UQ` on `boundary_outcome_id`); one evidence packet per outcome; one comparison per ordered run pair; `UQ (run_id, <pk>)` on run-scoped parents. |
| **Check constraint** | Local shapes only: positive ordinals, `currency = 'EGP'`, controlled proposed vocabulary values, `disposition_provenance` in `caller_declared` or `engine_evaluated` with no server default, exactly-one validation subject, exactly-one `reference_target` target matching `target_kind`, non-passing validation/condition reason-or-unresolved markers, required outcome reason-or-unresolved marker, available/unavailable amount-to-value pairing, comparison item category shapes, and both-or-neither comparison run/outcome pairs. Controlled vocabularies depend on unresolved taxonomy/rules and remain provisional. |
| **Nullability and availability** | Required identity, provenance, run, and context fields are non-null, including `boundary_outcome.disposition_provenance`. Optional fields are paired with explicit availability or unresolved markers; missing amounts are never stored as default zero. No blanket non-negative check is proposed because sign conventions and component rules remain unresolved. |

**Proposed constraints by integrity area:**

| Integrity Area | Proposed Relational Constraints | Cross-Table or Transactional Remainder |
| :--- | :--- | :--- |
| **Snapshot and file membership** | `source_file.snapshot_id` FK; `UQ (snapshot_id, file_ordinal)`; `raw_source_record (snapshot_id, file_id)` composite FK to `source_file (snapshot_id, file_id)`; `UQ (file_id, record_ordinal)`; files/raw records attach only at snapshot declaration. | Snapshot membership is frozen by insert-only permissions and write boundaries (§7.1); adding files requires a new snapshot. |
| **Run and rule-version binding** | `reconciliation_run.snapshot_id` and `.rule_version_id` are non-null FKs; all derived run-scoped rows carry `run_id` with composite same-run FKs. | Binding columns are immutable; only operational lifecycle fields on `reconciliation_run` may transition before terminal state, enforced by permissions/repository (§7.1). |
| **Canonical record provenance** | `canonical_record` FKs to `raw_source_record` and composite `(run_id, validation_result_id)` to `validation_result`; `UQ (run_id, raw_record_id)`. | The validation result must be passing and evaluate that same raw record; invalid/rejected records create no canonical row. |
| **Comparison unit membership** | `comparison_unit_member` composite FKs to `comparison_unit` and `canonical_record` on `run_id`; primary key `(comparison_unit_id, canonical_record_id)`. | At least one member per unit; member eligibility/composition validity; duplicate membership semantics remain rule-dependent. |
| **Match Group and Candidate Set ownership** | Each owner table has `boundary_outcome_id UQ` and composite `(run_id, boundary_outcome_id)` FK to `boundary_outcome`; member tables composite FK to owner and canonical record on `run_id`; `PK (owner_id, canonical_record_id)`. | Owner kind matches disposition, mutual exclusivity, one qualifying owner when required, non-qualifying owner absence, at least one member, and members belong to the outcome's unit. Match groups and candidate sets are append-only; candidate sets cannot become matches. |
| **Evidence packet relationships** | `evidence_packet.boundary_outcome_id UQ` with composite same-run outcome FK; `evidence_reference`/`evidence_marker` composite same-run FK to packet; marker optional same-packet reference composite FK; `evidence_reference.target_id` FK to `reference_target`; `reference_target` exact-one target check and real FKs. | One packet per outcome at completion (absence is a failure, not fabricated evidence); evidence target kind allowed subset, target run alignment, and technical-condition scope compatibility. |
| **Financial amount availability** | `currency` check `EGP`; `availability` check pairs the available state with non-null `amount_value` and unavailable/missing states with `NULL`; composite same-run FKs to canonical record or financial condition; amount role/concept required. | No default zero, no silent rounding, no sign or range assumption, no derived residual/fee formula; documented components remain separate from unexplained residuals. |

**Cross-table invariants to enforce transactionally (not by ordinary foreign keys or CHECK constraints):**

1. A `canonical_record` references a same-run passing validation result evaluating the same raw record; invalid or rejected records cannot be canonicalized.
2. Comparison-unit members belong to the unit's run and a unit has at least one member. Match-group and candidate-set members belong to the relevant outcome's unit and require at least one member.
3. Match groups and candidate sets exist only for their qualifying disposition, cannot both exist for one outcome, and cannot be converted into one another; groups/candidate sets are append-only.
4. Run-comparison items reference outcomes from the stated baseline/target runs, match the shape required for `added`, `dropped`, `changed`, or `regrouped`, and use the owning comparison's run pair.
5. An evidence reference reaches exactly one real target through `reference_target`; the target kind is allowed for evidence references, belongs to the outcome's run when run-scoped, and a marker's related reference belongs to the same packet. A technical condition's subject kind matches its declared scope and run.
6. A boundary outcome exists only for an eligible unit that is recorded by the declared-recording path or reaches boundary evaluation, and a boundary's outcome matches its unit's boundary. When boundary evaluation completes, every eligible unit that reached it has exactly one `engine_evaluated` outcome; an eligible unit not evaluated because the run failed or stopped early has no `engine_evaluated` outcome and must not receive a fabricated disposition. A row with `caller_declared` provenance requires an explicit caller declaration, is never converted to `engine_evaluated`, and never satisfies the evaluated-coverage requirement. Every recorded outcome has its evidence packet and qualifying composition child where required. Absence never implies a fabricated match, evidence packet, or financial condition.

`[Verified Fact]` The database must not decide business behavior. Matching rules, eligibility, candidate criteria, tolerances, fee calculations, discrepancy classification, period-cutoff logic, and investigation closure are outside database constraints and procedures. No schema trigger or generated column may turn a technical condition into a financial condition or convert ambiguity into a match (`BR-015`, `BR-021`, `BR-013`, `ADR-008` Proposed).

---

## 6. Financial Data Representation

`[Verified Fact]` Financial amounts use exact decimal representation as a project requirement (`PD-06`, `CN-02`). The proposed PostgreSQL representation is `NUMERIC`; binary floating point (`REAL`, `DOUBLE PRECISION`), locale-dependent `MONEY`, and formatted text are unacceptable for canonical or condition amounts. Binary floating point can introduce representation and rounding errors that distort equality, sums, and evidence amounts. Original source text remains preserved in `raw_source_record` and is never replaced by a parsed value.

- **Distinct concepts:** Keep amounts typed by meaning (order value, payment/attempt/authorized/captured/refunded, settlement gross, documented component, net payout, bank credit) instead of one generic amount field. Keep documented components separate from unexplained residuals.
- **Currency:** Current scope is `EGP` only. Amount rows carry a currency field constrained to `EGP`; no FX conversion or multi-currency rule is proposed.
- **Availability and sign:** An absent or unavailable amount is explicit, not zero. Sign conventions remain subject to source contracts and event-scope decisions (`OQ-003`, `OQ-012`, `OQ-014`); no blanket normalization is proposed.
- **No database rounding or formulas:** Rounding, residual derivation, fee calculations, and comparison logic belong to approved domain rules, not defaults, checks, triggers, or generated columns. Business comparison tolerances are not storage constraints (`OQ-004`, `OQ-022`).

### Proposed Precision, Scale, and Rounding — Not Final

`[Assumption]` The illustrative design uses unconstrained `NUMERIC` provisionally so that no source decimal is implicitly rounded or rejected before the Project Owner approves precision and scale. This is a proposal, not a final standard. Illustrative forms such as `NUMERIC(18,2)` or `NUMERIC(20,4)` are possible directions only; neither is selected. Approval must decide, per amount meaning where necessary:

- precision, scale, and maximum integer/fractional digits;
- behavior for source values outside the approved range;
- whether trailing-zero scale is preserved or normalized;
- rounding mode and when rounding may occur;
- sign and component conventions where still unresolved.

`[Open Question]` Precision, scale, and rounding depend partly on source structures (`OQ-003`, `OQ-005`) and settlement component scope (`OQ-012`, `OQ-014`). No final precision, scale, or rounding rule is approved by this document. Later implementation must not cast amounts through binary floating point.

---

## 7. Immutability, Snapshots, and Runs

### 7.1 Immutability Principle and Enforcement Mechanisms

`[Project Decision]` Source evidence (`input_snapshot`, `source_file`, `raw_source_record`) is insert-once and historical derived records are retained; no update, repair, replacement, or delete path is proposed (`PD-11`, `BR-002`, `BR-020`). This is a design requirement, not a guarantee created merely by declaring it or by PostgreSQL defaults. Enforcement is shared:

| Mechanism | Proposed Responsibility | Limits |
| :--- | :--- | :--- |
| **Database permissions** | Runtime application roles receive `SELECT`/`INSERT` on preserved evidence and append-only history relations, with `UPDATE`/`DELETE` withheld; a narrow update grant on operational lifecycle fields of `reconciliation_run` is proposed. Migration/owner roles are separate from runtime roles. | Permissions are policy and configuration, not yet implemented or tested. Owners or superusers can bypass them; schema migrations must be reviewed so grants stay aligned. |
| **Database triggers (append-only history)** | Phase 8.10, Phase 8.11, and Phase 8.12 relations reject `UPDATE`, `DELETE`, and `TRUNCATE` through `BEFORE` triggers. For Phase 8.12, `mizan_technical_processing_guard()` protects `run_stage_outcome` and `technical_processing_condition`. | Triggers protect against direct SQL mutation, but not against a migration or owner that drops or disables them. |
| **Application / repository write boundaries** | Repositories expose insert/read operations only for source evidence, outcomes, conditions, packets, and comparison history; no update/delete methods exist for those relations. Run status transitions use a bounded service that touches only operational lifecycle fields before terminal state. Derived rows always carry their `run_id` and links and are written through same-run transactions. | Application discipline can be bypassed by ad hoc scripts unless all access goes through the approved role and interfaces. No code exists yet. |
| **Transactional persistence** | Each logical write commits atomically with its required parent rows, composite foreign keys, checks, and validation of cross-table invariants; failed writes roll back without altering preserved evidence or prior history. Partial processing commits its produced records with explicit technical conditions and limitations rather than silently dropping or repairing them. | Ordinary foreign keys and checks cannot express every invariant listed in §4.5 and §5; those require explicit transaction/completion validation and tests. Long-running or multi-transaction workflows need safeguards against treating an incomplete run as complete. |

### 7.2 Run Comparison Structure and Limitations

`[Project Decision]` `run_comparison` and `run_comparison_item` store the proposed comparison structure and the categories `added`, `dropped`, `changed`, and `regrouped`. The stored structure records a baseline/target run pair, category, and linked outcomes. It does not define a final stable outcome identity algorithm, matching of outcomes across runs, or the rules that classify an item as changed or regrouped. Those remain unresolved under `OQ-004`; `declared_identity_context` is optional provisional context only and cannot be treated as a finalized identity specification.

`[Verified Fact]` Comparison never rewrites outcomes. A difference between runs under `Identical Condition` is recorded as a comparison-scoped technical condition in `run_comparison_technical_condition`, not as a financial discrepancy and not as a stage-level `technical_processing_condition` (`PR-060`, `PR-061`, `PR-068`; [run-comparison-design.md](./run-comparison-design.md) §3.4). Comparison rows are insert-once and reference both runs by composite key. The identity definition reference is stored per comparison, so a comparison remains interpretable after a later identity definition changes. The identity **component list** remains open under `OQ-004`; the storage structure does not depend on which components are declared.

`[Project Decision]` Provenance is not a classification input. A pair of outcomes whose `disposition_provenance` values differ is never classified as `changed`, because the difference describes who produced each row, not a financial change (`ADR-011`).

### 7.3 Snapshots, Run History, and Traceability

- **Fixed snapshot:** A snapshot declares a fixed input set. Files are attached at declaration; adding or changing files creates a new snapshot. Period fields are optional declared context, not an inference of cutoff semantics (`OQ-023`).
- **Run binding:** A run stores one snapshot reference and one rule/configuration version. Reproducible execution requires the same preserved evidence and declared rule context; reprocessing creates a new run and retains earlier runs (`ADR-010` Proposed, `PR-056`–`PR-062`).
- **Run-scoped history:** Validation, canonical records, units, outcomes, comparison items, conditions, and evidence are keyed to their run. A failed or partial run keeps its produced rows and records limitations through technical conditions; failure does not become a financial discrepancy.
- **Forward and backward traceability:** An outcome is traceable backward through comparison unit and members to canonical, raw record, file, and snapshot, and through run to rule version. A preserved record is traceable forward through validation, canonical data, units, outcomes, conditions, and evidence packets. Missing links are marked explicitly.
- **No invented retention:** No TTL, deletion, archival, or investigation-note retention period is proposed. Investigation status/notes remain deferred under `OQ-025`.

---

## 8. Indexing Considerations

`[Assumption]` Indexes should exist only for identified retrieval, traceability, comparison, and evidence-assembly access patterns. Primary keys and unique constraints create their own indexes; separate secondary indexes are proposed only where those do not already serve the lookup.

- **Source and validation:** Lookups by snapshot/file ordinal and file/record ordinal; validation results by run/file/outcome and by raw record for provenance tracing.
- **Canonical records and amounts:** Within-run lookup by raw record and entity type; canonical amounts by canonical record and amount concept; raw-record lookup across runs for traceability.
- **Runs and comparisons:** Comparable-run history by snapshot and rule version (and start time); comparison lookup by baseline/target pair, target run, and referenced baseline/target outcomes.
- **Outcomes and composition:** Outcomes by run and disposition; unique outcome identity within a run; comparison-unit members by canonical record for backward/forward traceability; unique keys for one disposition per unit and conditional groups per outcome.
- **Conditions and evidence:** Technical conditions by run/scope and subject target; financial conditions by outcome; condition amounts by condition; evidence references by packet and target; evidence markers by packet. `reference_target` target lookups are supported through its foreign-key columns and target kind. No partial or full index design is finalized before implementation access patterns.
- **Avoid speculative indexing:** No full-text or JSONB query indexes are proposed for provisional canonical fields; no expression, threshold, or cross-run financial indexes are justified before business rules exist. No performance or selectivity claim is made.

---

## 9. Schema Versioning and Migrations

`[Assumption]` Four version concerns should stay distinct:

1. **Database schema version** — ordered DDL changes managed by an approved migration tool and a database-owned migration-history record.
2. **Configuration format version** — shape of `rule_configuration_version` payload.
3. **Rule/configuration version** — immutable declared rule content referenced by runs.
4. **Source/canonical data contracts** — field shapes awaiting `OQ-003`, `OQ-005`, and data-contract design.

Proposed migration discipline:

- migrations are ordered, deterministic, and immutable once applied; the history records identifier, checksum, and application time;
- prefer additive changes for retained data; do not rewrite preserved evidence, historical runs, outcomes, or evidence packets to satisfy a new schema;
- schema changes are separate from reprocessing; new rules/contracts produce new declared versions and new runs as appropriate;
- changes to `NUMERIC` precision/scale, controlled values, or constraints require approved value-handling rules and must not silently round or reinterpret existing data;
- no automatic destructive down-migration of evidence-bearing history is proposed; backup and recovery architecture remain out of scope;
- no executable migration or DDL is included in this document.

---

### 9.1 Historical Data Policy for Outcome Provenance

`[Project Decision]` Historical provenance is **never inferred**. A row may be labeled `engine_evaluated` only when a completed evaluation record establishes it. A row may be labeled `caller_declared` only when an explicit declaration record establishes it. The disposition value, the presence of a reason code or unresolved marker, a match group or candidate set, an evidence packet, a table name, or a repository method never establishes provenance.

`[Verified Fact]` The inspected local databases hold no `boundary_outcome` rows. `mizan` and `mizan_test` each contain only `alembic_version`, both at `20261222_0001`, which is behind the current migration head. The matching relations are created and dropped by the integration tests. No backfill is required in these inspected environments.

`[Project Decision]` When `disposition_provenance` is added as `NOT NULL` with no server default, every existing row must already have a permitted value before the constraint is enforced. The migration therefore does one of the following for any pre-existing outcome row whose origin cannot be established from an establishing record:

- stop before enforcing the `NOT NULL` constraint, report the affected rows, and defer labeling to the Project Owner; or
- establish provenance for each affected row from an establishing record where one exists, and stop-and-report for the remainder.

`[Project Decision]` Do not infer provenance, do not add a third value, and do not silently backfill. If an environment holds no outcome rows, no backfill is needed; the column is added `NOT NULL` with no default. An existing row cannot remain unlabeled after the migration completes; retaining an unlabeled row is only a controlled pre-migration state.

### 9.2 Upstream Traceability

No new identifier is introduced. Each mapping rests on the content of the named section.

| This Document | Product Requirement | Business Requirement | Capability | Decision |
| :--- | :--- | :--- | :--- | :--- |
| §3.2.1 Input, preservation, and validation | `PR-001`–`PR-006`, `PR-044` | `BR-002`, `BR-015`, `BR-020` | `CAP-005`–`CAP-010` | `ADR-003`, `ADR-004` (Recorded) |
| §3.2.2 Canonical data, run context, and comparisons | `PR-051`, `PR-056`, `PR-060`, `PR-068` | `BR-018` | `CAP-036`, `CAP-039` | `ADR-006` (Accepted), `ADR-010` (Proposed) |
| §3.2.3 Comparison units, outcomes, and composition | `PR-023`, `PR-028`, `PR-030` | `BR-001`, `BR-010`, `BR-013`, `BR-023` | `CAP-018`, `CAP-021` | `ADR-005` (Recorded) |
| §3.2.4 Conditions, evidence, and shared reference targets | `PR-041`, `PR-045`, `PR-047`, `PR-054` | `BR-008`, `BR-017`, `BR-021` | `CAP-023`, `CAP-027`, `CAP-032` | `ADR-008`, `ADR-009` (Proposed) |
| §3.2.3 `disposition_provenance` | `PR-021`, `PR-028`, `PR-062` | `BR-001`, `BR-013` | `CAP-018`, `CAP-019` | `ADR-008` (Proposed), `ADR-011` (Accepted) |
| §7 Immutability, snapshots, and runs | `PR-003`, `PR-005`, `PR-058` | `BR-002`, `BR-018` | `CAP-007`, `CAP-037` | `ADR-004` (Recorded), `ADR-010` (Proposed) |

---

## 10. Critical Unresolved Decisions

`[Open Question]` No existing Open Question is resolved, narrowed, or closed. The proposed physical model preserves placeholders or provisional structures where final decisions are blocked.

| Dependency | Physical Design Impact | What Can Proceed |
| :--- | :--- | :--- |
| `OQ-003`, `OQ-005` | Final source/canonical columns, validation rules, source contracts, and fixture shapes remain open. | Preserve raw payloads/locations; typed amounts; provisional canonical fields. |
| `OQ-004` | Matching rules, unit definitions, candidate criteria, tolerances, and stable outcome identity remain open. | Unit/member structures, stored comparison categories, and match/candidate structures without ranking or selection; comparison rules/identity remain provisional (§7.2). |
| `OQ-010`, `OQ-024` | Order eligibility and confirmation/capture sequence rules remain open. | Record `eligibility_state` (`Eligible`/`Ineligible`/`Undetermined`) and declared eligibility basis without encoding an eligibility rule. |
| `OQ-011`, `OQ-015` | Gateway/account scope and additional Orders source remain open. | Avoid hard-coded single-gateway/account keys; keep source categories extensible. |
| `OQ-012`, `OQ-014` | Refund/chargeback/partial-capture/adjustment scope, component kinds, and fee parameters remain open. | Distinct typed amounts; keep documented components separate from residuals. |
| `OQ-022` | Timing tolerances and delay thresholds remain open and do not define matching criteria. | Record observations where supplied; no timing threshold constraints. |
| `OQ-023` | Period cutoff and in-flight treatment remain open. | Nullable declared period context; no cutoff or eligibility constraints. |
| `OQ-025` | Investigation status/notes retention scope remains open. | Evidence packets, references, and explicit unresolved markers. |
| `ADR-006`; precision/scale/rounding | PostgreSQL persistence is accepted. Namespaces, exact column precision, rounding rules, and storage choices remain proposals. | Structural PostgreSQL design pending review. |
| Historical outcome provenance | No inspected environment holds outcome rows, so no backfill is required there. Any environment that does hold them needs a Project Owner review before labeling (§9.1). | Add the column `NOT NULL` with no default, and label nothing without an establishing record. |

`[Open Question]` `OQ-001` leaves domain-rule identifiers unresolved, so no new domain-rule prefix is introduced. `OQ-016`–`OQ-021` leave governance and investigation authorities open, so no approval, closure, or root-cause fields are invented. `OQ-026` keeps `BG`/`KPI` labels provisional; `OQ-027` leaves path alignment unresolved. This document makes no directory or index change.

---

## 11. References

Governing and technical:
- [DOCUMENTATION_STANDARDS.md](../DOCUMENTATION_STANDARDS.md)
- [technical-design-overview.md](./technical-design-overview.md)
- [run-comparison-design.md](./run-comparison-design.md)

Data Architecture:
- [data-architecture-overview.md](../05-data-architecture/data-architecture-overview.md)
- [canonical-data-model.md](../05-data-architecture/canonical-data-model.md)
- [source-data-and-ingestion-model.md](../05-data-architecture/source-data-and-ingestion-model.md)
- [persistence-and-storage-design.md](../05-data-architecture/persistence-and-storage-design.md)
- [data-lineage-and-provenance.md](../05-data-architecture/data-lineage-and-provenance.md)

Architecture, domain, product, and business:
- [architecture-decisions.md](../04-architecture/architecture-decisions.md)
- [component-architecture.md](../04-architecture/component-architecture.md)
- [data-flow-and-processing-architecture.md](../04-architecture/data-flow-and-processing-architecture.md)
- [reconciliation-domain-model.md](../02-domain/reconciliation-domain-model.md)
- [conservative-matching-rules.md](../02-domain/conservative-matching-rules.md)
- [discrepancy-and-exception-taxonomy.md](../02-domain/discrepancy-and-exception-taxonomy.md)
- [product-requirements.md](../03-product/product-requirements.md)
- [business-requirements.md](../01-business/business-requirements.md)
- [assumptions-and-constraints.md](../01-business/assumptions-and-constraints.md)
- [company-profile.md](../01-business/company-profile.md)
- [DOCUMENTATION_INDEX.md](../DOCUMENTATION_INDEX.md)

`[Verified Fact]` Upstream statuses vary (`Approved`, `Draft`, and `Draft / Pending Review`); this document respects their decisions without changing their status or resolving their Open Questions.

---

## 12. Change History

| Date | Status | Author | Summary |
| :--- | :--- | :--- | :--- |
| `2026-12-19` | `Draft / Pending Review` | Documentation / Coding Agent | Initial creation of the proposed physical PostgreSQL design. |
| `2026-12-19` | `Draft / Pending Review` | Documentation / Coding Agent | Simplified for readability: condensed detailed table/column catalogs into entity, relationship, constraint, precision, immutability, indexing, migration, and dependency summaries. No established decision, key constraint, unresolved question, or status changed. |
| `2026-12-19` | `Draft / Pending Review` | Documentation / Coding Agent | Clarified that `source_file.file_content` preserves exact original file bytes while `raw_source_record.original_payload` is an extracted structured JSONB representation that does not guarantee preservation of original field ordering, duplicate field names, or lexical formatting; clarified the boundary-outcome completion invariant for eligible units that reach boundary evaluation, with no fabricated outcomes for units not evaluated because a run failed or stopped early. No other changes were made. |
| `2026-12-19` | `Approved` | Project Owner | Approved this document on `2026-12-19`. No technical content, decisions, assumptions, or Open Questions changed. |
| `2026-12-19` | `Approved` *(revision pending re-review)* | Documentation / Coding Agent | Consistency remediation after the Cross-Document Consistency Review, including upstream traceability added to existing identifiers. Added comparison comparability state, completion state, limitations, per-run identity definition references, identity key, identity state, boundary, and difference detail to the existing comparison structures; added `unchanged` to the classification check; corrected §7.2 to reference the defined comparison behavior and to scope the open part to the identity component list. Added §1.2 stating the distinction between approval of this design document and approval of the Proposed ADRs it depends on (`ADR-006`–`ADR-010`). No decision, ADR status, Open Question, or approval status changed. Project Owner re-review required. |
| `2026-12-28` | `Approved` *(revision pending re-review)* | Documentation / Coding Agent | Added `boundary_outcome.disposition_provenance` (`TEXT`, non-null, no default, `CHECK` in `caller_declared`/`engine_evaluated`) per `ADR-011`; split the outcome-existence and completion rules by provenance; added one-outcome-per-unit immutability, constraint-table entries, a new §9.1 historical data policy, and an upstream traceability row. No matching rule, eligibility rule, Open Question, or other approved decision changed. Project Owner re-review required. |
| `2026-12-29` | `Approved` *(revision pending re-review)* | Documentation / Coding Agent | Phase 8.8 consistency sweep. Corrected active `ADR-006` and `ADR-007` status references to Accepted. No decision, rule, Open Question, or approval status changed. |
| `2026-12-31` | `Approved` *(revision pending re-review)* | Documentation / Coding Agent | Recorded `ADR-012` Phase 8.12 directions: `run_stage_outcome` and `technical_processing_condition` reference `matching_run.matching_run_id`; the existing `reconciliation_run` reference-target token resolves to a `matching_run` row and no separate run aggregate exists; comparison-scoped conditions stay in `run_comparison_technical_condition`. Added §3.2.5 with the exact vocabulary tokens, meanings, scope compatibility, and grounding. Documented the append-only triggers. No approval state or Open Question changed; Project Owner re-review is required. |
| `2026-12-31` | `Approved` *(revision pending re-review)* | Project Owner | Approved Phase 8.12 with the exact controlled vocabulary tokens and `STAGE_SCOPE_KINDS` compatibility map in §3.2.5 as implemented. Confirmed the `matching_run` reference and the separation of stage-level and comparison-scoped technical conditions. No runtime behavior or Open Question changed. |
