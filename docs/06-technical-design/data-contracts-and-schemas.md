# MIZAN — Data Contracts and Schemas

## 1. Document Purpose and Status

### 1.1 Document Metadata

| Attribute | Value |
| :--- | :--- |
| **Document Title** | MIZAN — Data Contracts and Schemas |
| **Document Path** | `docs/06-technical-design/data-contracts-and-schemas.md` |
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
| **Governing Technical Design Documents** | [technical-design-overview.md](./technical-design-overview.md), [physical-database-design.md](./physical-database-design.md) (`Approved`) |
| **Primary Upstream Sources** | Data Architecture, Domain, Architecture, Product, and Business documents listed in §7 |

This document is `Approved`. All contract names, field groups, type choices, and version identifiers are proposals pending review. They are not final JSON Schemas, SQL DDL, Python classes, or API specifications. `ADR-006` and `ADR-007` are **Accepted** on `2026-12-29`; `ADR-008`–`ADR-010` remain **Proposed**. `ADR-011` (Boundary Outcome Provenance) is **Accepted** and controls the provenance field on the Boundary Outcome Contract. `ADR-012` (Technical Processing Path and Run Reference, Phase 8.12) is **Accepted** on `2026-12-31`, including its exact controlled vocabularies and compatibility map.

### 1.2 Purpose and Scope

`[Verified Fact]` This document defines the essential contracts exchanged between MIZAN processing stages. It explains what each contract represents, what information it must carry, and how data moves between stages without losing source evidence or traceability. It follows the concepts and terminology in the Data Architecture and Domain documentation.

`[Verified Fact]` The scope is limited to the eight internal contracts in §3, their shared rules, and boundary validation. MIZAN processes synthetic CSV inputs for Online Card Payments, `EGP` only, within a Modular Monolith. Source evidence is read-only; MIZAN does not modify source systems or perform financial adjustments.

`[Out of Scope]` Complete JSON schemas, final database DDL, Python or Pydantic implementations, API request/response contracts, detailed CSV column mappings, matching algorithms, business thresholds, and synthetic datasets belong to later design or implementation work. Exact source fields depend on unresolved Open Questions (§6).

---

## 2. Contract Design Principles

| Principle | Contract Design Meaning |
| :--- | :--- |
| **Explicit and consistent structures** | Each contract has a named shape, fixed meaning, and consistent identity and reference fields across stages. Implicit fields and stage-specific reinterpretations are avoided. |
| **Source data remains distinguishable from derived data** | Supplied files, raw records, and original values are source evidence. Validation results, canonical records, comparison units, outcomes, and evidence are MIZAN-derived. Financial and technical results remain separate; ambiguity is preserved. |
| **Provenance is preserved** | Every derived contract carries or references its run context and upstream source evidence. Missing links are marked explicitly rather than inferred or fabricated. |
| **Missing values are not silently replaced** | Unavailable or missing information carries an explicit availability marker. It is not silently converted into an empty string, default, zero, or value borrowed from another source. |
| **Financial values are exact decimals** | Financial amounts use exact decimal semantics, never binary floating point. Amounts are `EGP` only, keep their financial meaning, and preserve original source text separately. |
| **Contract versions are identifiable** | Every contract declares a contract name and version. Contract version is distinct from the rule/configuration version, database schema version, and source data version. |

`[Assumption]` Proposed field labels and identifiers in this document describe contract content; they are not approved database column names or new global project identifiers.

---

## 3. Main Contracts

| Contract | Purpose | Essential Information (Proposed) | Producer / Consumer |
| :--- | :--- | :--- | :--- |
| **Source File Contract** | Represents one supplied CSV file as an immutable preserved input. | `file_id`; `snapshot_id`; declared source category (Orders, Payment Transactions, Gateway Settlements, or Bank Transactions); preserved content or immutable content reference; supplied file name/identity where available; submission and ingestion context; period context where supplied; reference to a declared structural expectation where one exists. File-level validation results are a separate contract. | Input Acquisition / Source Data Preservation → Validation, Evidence Management, Run provenance |
| **Raw Source Record Contract** | Preserves each record actually extracted from a source file exactly as supplied, before validation. | `record_id`; `file_id`; `snapshot_id`; source category; source location (row or record position where available); original values or payload as supplied, including malformed or repeated records; unavailable-field markers; preservation provenance. No record is created when extraction is impossible. | Source Data Preservation → Validation, Canonical Processing, Evidence Management |
| **Validation Result Contract** | Records a technical file-level or record-level validation outcome and reason. It is not a financial assessment. | `validation_result_id`; `run_id`; validation level (file or record); subject reference (`file_id` or `record_id`); pass/fail outcome; reason or technical condition code, or an explicit unresolved marker; source location where available; processing stage context; completeness observations where recorded. | Validation → Canonical Processing, Technical Exception Management, Evidence Management |
| **Canonical Record Contract** | Represents one valid raw record in source-faithful derived form for a run. | `canonical_record_id`; `run_id`; source record reference; valid validation-result reference; represented entity type; supplied identifiers and references preserved as supplied; source status/lifecycle context; distinct supplied dates and timestamps; typed exact-decimal amount entries with concept, value, `EGP` currency, and availability; provisional entity fields under the applicable contract version; provenance. | Canonical Processing → Comparison Unit Preparation, Evidence Management, traceability consumers |
| **Comparison Unit Contract** | Represents the derived item evaluated at one declared boundary, composed from one or more canonical records. | `comparison_unit_id`; `run_id`; boundary; member canonical-record references and composition (`1:1`, `1:N`, or `N:1`); eligibility basis including a declared provisional rule reference where used; provenance and run/rule context. It is not a confirmed relationship, and a canonical record may participate in multiple units. | Comparison Unit Preparation / Reconciliation Orchestration → Matching Engine, Boundary Outcome Management, Evidence Management |
| **Boundary Outcome Contract** | Records the single boundary-level disposition for one eligible comparison unit, with its provenance. | `boundary_outcome_id`; `run_id`; boundary; `comparison_unit_ref`; disposition exactly one of `Confirmed Match`, `Ambiguous Candidate`, or `Unmatched / Exception`; `disposition_provenance` exactly one of `caller_declared` or `engine_evaluated` (`ADR-011`); reason category or explicit unresolved marker; conditional match-group reference for `Confirmed Match` or candidate-set reference for `Ambiguous Candidate`, never both; evidence packet reference; run/rule context by reference. No rank, score, or automatic selection is carried. A `caller_declared` contract instance states a declared disposition and its declared composition; it is not an evaluated result. | Matching evaluation or the declared-recording path → Boundary Outcome Management → Evidence Management, Discrepancy Classification, reporting and run comparison |
| **Evidence Reference Contract** | Provides a traceable link from an evidence packet to a real preserved or derived target, or an explicit marker when evidence is missing or unavailable. | `evidence_reference_id`; evidence packet/outcome reference; exactly one target kind and target identifier (for example source file, raw record, validation result, canonical record, comparison unit, or financial condition); cited source location or value context where useful; evidence availability/state marker; run context. Missing or contradictory evidence uses an explicit marker, never a fabricated target. | Evidence Management / Investigation → Evidence Packet consumers, investigation, forward and backward traceability |
| **Comparison Result Contract** | Records one declared comparison of a baseline run and a target run, with the difference set per boundary and the untranslatable cases made explicit. | `comparison_id`; `baseline_run_ref`; `target_run_ref`; baseline and target snapshot and rule/configuration version references; baseline and target `identity_definition_ref`; declared boundary scope; period context per run; comparability state (`Identical Condition`, `Different Declared Condition`, `Not Comparable`); completion state (`Complete`, `Partial`, `Refused`); limitations; per-item entries carrying boundary, `comparison_unit_identity_key`, identity state (`Resolved`, `Unidentifiable`, `Collision`), classification (`Added`, `Dropped`, `Changed`, `Regrouped`, `Unchanged`), both dispositions or `Absent`, both compositions, difference detail, both evidence packet references, and both outcome references; per-boundary counts. It is not a boundary disposition, not a financial discrepancy, and never modifies a run. | Run Management / Reprocessing and Comparison → reporting, evidence consumers, run history |
| **Reconciliation Run Context Contract** | Binds one execution to a fixed input snapshot and declared rule version, and carries context to all derived outputs. | `run_id`; `snapshot_id`; immutable rule/configuration version reference, including the declared `identity_definition_ref` used for cross-run identity; declared scope (stages and boundaries); period context where supplied; run lifecycle status; completion or limitation context where applicable. Each run binds exactly one snapshot and one rule version; reprocessing creates a new run and preserves prior runs. | Reconciliation Orchestration / Run Management → all processing stages, Evidence Management, run comparison and history |

`[Verified Fact]` **Terminology note.** This document says **Raw Source Record Contract**. The Canonical Data Model says **Source Record**. They name the same concept: one record actually extracted from a supplied file, preserved with its original values before validation. The physical design calls the relation `raw_source_record`. All three refer to one concept; no second entity is implied ([canonical-data-model.md](../05-data-architecture/canonical-data-model.md) §5.1).

### 3.1 Proposed Contract-to-Relation Mapping

`[Assumption]` The mapping below links each contract to the proposed physical relation that would store it. It is a design aid, not an approved schema. Relation names are proposals ([physical-database-design.md](./physical-database-design.md) §3).

| Contract | Proposed Relation(s) |
| :--- | :--- |
| Source File Contract | `input_snapshot`, `source_file` |
| Raw Source Record Contract | `raw_source_record` |
| Validation Result Contract | `validation_result` |
| Canonical Record Contract | `canonical_record`, `canonical_amount` |
| Comparison Unit Contract | `comparison_unit`, `comparison_unit_member` |
| Boundary Outcome Contract | `boundary_outcome`, `match_group`, `candidate_set`, `boundary_outcome_member` |

`[Verified Fact]` **Separate issue recorded `2026-12-28`, not fixed here.** This row names a `boundary_outcome_member` relation. No such relation exists in [physical-database-design.md](./physical-database-design.md) §3.2.3, in the implemented matching models, or in migration `20261228_0004`. The real structure is `match_group` and `candidate_set`, each with its own member relation. The mapping is therefore inconsistent. It is outside the `ADR-011` amendment and is left unchanged for Project Owner review.
| Evidence Reference Contract | `evidence_packet`, `evidence_reference`, `reference_target` |
| Comparison Result Contract | `run_comparison`, `run_comparison_item` |
| Reconciliation Run Context Contract | `processing_run`, `canonicalization_run`, `matching_run`, `rule_configuration_version` |

`[Verified Fact]` The mapping is one-directional and does not imply that every contract field has a column, or that every relation belongs to exactly one contract. `run_stage_outcome` and `technical_processing_condition` carry stage and technical context across several contracts.

`[Verified Fact]` Run status, stage-level processing outcome, boundary-level disposition, financial conditions, and technical conditions are separate dimensions. A `Candidate Set` is never a `Match Group`, an `Ambiguous Candidate` is never a `Confirmed Match`, and a technical failure is never a financial discrepancy.

`[Project Decision]` **Run reference (Phase 8.12).** The implementation separates three run identities: `processing_run.run_id`, `canonicalization_run.canonicalization_run_id`, and `matching_run.matching_run_id`. Matching, exception, comparison, and technical processing records reference the existing `matching_run` aggregate through `matching_run_id`; no separate `reconciliation_run` relation exists. `reconciliation_run` is a reference-target token only: it resolves to an existing `matching_run` row and does not represent a separate aggregate or database entity. The older `reconciliation_run` / `run_id` wording in the contract descriptions above is conceptual run context and does not introduce a second run entity (`ADR-012`). Phase 8.12 is formally approved, including the exact controlled vocabularies and compatibility map in [physical-database-design.md](./physical-database-design.md) §3.2.5.

---

## 4. Important Data Rules

**Source fields versus canonical fields.** Source fields are the original values extracted from a supplied file and preserved unchanged in the raw record. Canonical fields are a MIZAN-derived, source-faithful representation of a valid raw record produced under a declared contract version. Canonicalization may apply a declared mapping or typing rule, but it must not repair values, invent missing ones, flatten lifecycle meanings, or replace the original payload. Differences remain traceable to the source location.

**Original values and provenance.** Raw records retain original values, source location, file reference, snapshot reference, and source category. Every derived record carries the run reference and references the upstream raw record, validation result, canonical record, or evidence packet from which it was produced. Provenance links must be real; unavailable links are explicit markers.

**Unavailable values.** Missing optional information is represented with an explicit availability state, distinguishable from a supplied value that is empty or zero. Missing required information fails validation under the declared rule. An unavailable value is never inferred from another stage or another source.

**Financial amounts and currency.** Each financial amount carries its financial concept (for example order value, captured amount, settlement gross, net payout, or bank credit), an exact decimal value, `EGP` currency, and availability state. Original source amount text remains in the raw record. Binary floating point and silent rounding are prohibited; documented components and unexplained residuals remain distinct. Final precision, scale, and rounding rules remain pending approval.

**Run and snapshot identity.** Source files and raw records reference their snapshot. The run context binds one execution to one snapshot and one rule/configuration version. Matching and technical processing records resolve to `matching_run.matching_run_id`; ingestion and canonicalization records resolve to their own run identities (`processing_run.run_id` and `canonicalization_run.canonicalization_run_id`). Every derived record carries or resolves to its run; records from different runs or snapshots must not be mixed. Reprocessing creates a new run with a new identity and retains earlier runs.

**Contract versioning.** Each contract identifies its contract name and version in proposed metadata carried at the boundary, and historical outputs remain associated with the version that produced them. Changes should be additive where practical; a breaking change requires a new contract version. Contract versions, database schema versions, rule/configuration versions, and configuration format versions are separate concerns.

---

## 5. Contract Validation

| Validation Area | What Is Checked at a Contract Boundary |
| :--- | :--- |
| **Required fields** | Required elements for the declared contract version are present. Omitted required elements fail contract validation; optional unavailable values must carry the explicit availability marker. Concrete source-required fields await `OQ-003` and `OQ-005`. |
| **Data types** | Values match the contract's structural types: text, timestamps, booleans, exact decimals, lists, or preserved content references. Dates and timestamps stay distinct and are not silently coerced. |
| **Identifiers and references** | Internal identifiers are present and unique within their scope; references resolve to existing records in the expected snapshot or run. Source identifiers and references may be absent or non-unique as supplied and are never fabricated. |
| **Allowed status values** | Values belong to the declared controlled set. Boundary dispositions are limited to the three defined values; `disposition_provenance` is limited to `caller_declared` or `engine_evaluated` and is never defaulted; validation outcomes, technical conditions, and run statuses use their own separate sets. Unknown values fail validation rather than being remapped silently. |
| **Amount representation** | Amount values are valid exact decimals of the declared financial concept, carry `EGP`, and include availability state. Binary floating-point representations and silent rounding are rejected. Invalid source amounts remain preserved in the raw record and produce a technical validation result. |
| **Cross-reference consistency** | Run to snapshot/rule binding; file to snapshot membership; raw record to source file; validation result to same-run subject; canonical record to a valid same-run raw record and validation result; comparison-unit members to same-run canonical records; exactly one outcome per eligible unit, which also fixes one provenance value per unit because an outcome is never replaced; provenance present and consistent with the producing path, and never inferred from the disposition; match/candidate references only for their matching disposition; evidence references to real targets within the same outcome/run. Contract version compatibility is also checked. |

`[Verified Fact]` Contract validation checks structural and referential integrity only. Matching rules, eligibility decisions, candidate criteria, tolerances, fee calculations, and financial classification are not contract validation rules. A validation failure routes to a technical condition, never directly to a financial discrepancy or boundary disposition.

---

### 5.1 Upstream Traceability

No new identifier is introduced. Each mapping rests on the content of the named section.

| This Document | Product Requirement | Business Requirement | Capability | Decision |
| :--- | :--- | :--- | :--- | :--- |
| §3 Source, validation, and canonical contracts | `PR-001`–`PR-005`, `PR-051` | `BR-002`, `BR-015` | `CAP-005`–`CAP-011`, `CAP-029` | `ADR-003`, `ADR-004` (Recorded) |
| §3 Comparison unit and boundary outcome contracts | `PR-023`, `PR-047`, `PR-056` | `BR-001`, `BR-023` | `CAP-021`, `CAP-027` | `ADR-005` (Recorded) |
| §3 Comparison result contract | `PR-060`, `PR-061`, `PR-068` | `BR-018`, `BR-022` | `CAP-039` | `ADR-010` (Proposed) |
| §4 Important data rules | `PR-011`, `PR-049` | `BR-020` | `CAP-012`, `CAP-028` | `ADR-009` (Proposed) |
| §5 Contract validation | `PR-050` | `BR-017`, `BR-022` | `CAP-028` | — |

---

## 6. Dependencies and Open Questions

`[Open Question]` No Open Question is resolved by this document. The following questions limit final field catalogs and rules while allowing the contract structure to proceed.

| Open Question | Effect on Contracts | What Can Proceed Now / Remains Provisional |
| :--- | :--- | :--- |
| `OQ-003`, `OQ-005` | Exact source export structures, field names, status vocabularies, validation depth, and dataset shapes remain unknown. | Preserve raw payloads, locations, provenance, and typed amount structures now. Concrete field lists, CSV mappings, and source validation rules remain provisional. |
| `OQ-004` | Comparison-unit definitions, matching behavior, candidate/ambiguity criteria, tolerances, and therefore the identity component list remain open. | Unit membership structure, boundary fields, conditional match/candidate separation, and the Comparison Result contract can proceed. Membership semantics, candidate criteria, and the identity components remain provisional. |
| `OQ-010`, `OQ-024` | Order eligibility milestone and confirmation-versus-capture sequence rules remain open. | Carry eligibility-basis and sequence context where supplied. Eligibility determination and event-sequence rules remain provisional. |
| `OQ-011` | Number of gateways and corporate bank accounts remains open. | Carry gateway/account context as supplied and keep references extensible. Fixed single-account or single-gateway assumptions and grouping rules remain provisional. |
| `OQ-012` | Refund, partial-capture, chargeback, duplicate-capture, and adjustment scope remains open. | Represent distinct lifecycle amount concepts and separate financial/technical conditions now. Final event scope and component enumerations remain provisional. |

`[Open Question]` Amount precision, scale, and rounding rules also remain pending Project Owner approval. The exact-decimal requirement and the distinction between original source text and parsed decimal values can proceed; fixed `NUMERIC` precision/scale and rounding behavior cannot be treated as final.

`[Verified Fact]` `ADR-011` adds one field, `disposition_provenance`, to the Boundary Outcome Contract. It resolves no Open Question in the table above. `OQ-004`, `OQ-006`, `OQ-010`, `OQ-012`, and `OQ-024` stay open.

---

## 7. References

Governing and technical:
- [DOCUMENTATION_STANDARDS.md](../DOCUMENTATION_STANDARDS.md)
- [technical-design-overview.md](./technical-design-overview.md)
- [physical-database-design.md](./physical-database-design.md)
- [run-comparison-design.md](./run-comparison-design.md)

Data Architecture:
- [data-architecture-overview.md](../05-data-architecture/data-architecture-overview.md)
- [canonical-data-model.md](../05-data-architecture/canonical-data-model.md)
- [source-data-and-ingestion-model.md](../05-data-architecture/source-data-and-ingestion-model.md)
- [data-lineage-and-provenance.md](../05-data-architecture/data-lineage-and-provenance.md)
- [persistence-and-storage-design.md](../05-data-architecture/persistence-and-storage-design.md)

Architecture, domain, product, and business:
- [architecture-decisions.md](../04-architecture/architecture-decisions.md)
- [reconciliation-domain-model.md](../02-domain/reconciliation-domain-model.md)
- [conservative-matching-rules.md](../02-domain/conservative-matching-rules.md)
- [discrepancy-and-exception-taxonomy.md](../02-domain/discrepancy-and-exception-taxonomy.md)
- [product-requirements.md](../03-product/product-requirements.md)
- [business-requirements.md](../01-business/business-requirements.md)
- [assumptions-and-constraints.md](../01-business/assumptions-and-constraints.md)

---

## 8. Change History

| Date | Status | Author | Summary |
| :--- | :--- | :--- | :--- |
| `2026-12-19` | `Draft / Pending Review` | Documentation / Coding Agent | Initial creation of the proposed data contracts and schema guidance. |
| `2026-12-19` | `Approved` | Project Owner | Approved this document on `2026-12-19`. No technical content, decisions, assumptions, or Open Questions changed. |
| `2026-12-19` | `Approved` *(revision pending re-review)* | Documentation / Coding Agent | Consistency remediation after the Cross-Document Consistency Review, including upstream traceability added to existing identifiers. Added the Comparison Result contract and the `identity_definition_ref` on the run context contract, referencing `run-comparison-design.md`; narrowed the `OQ-004` effect to the identity component list. No decision, ADR status, Open Question, or approval status changed. Project Owner re-review required. |
| `2026-12-22` | `Approved` *(revision pending re-review)* | Documentation / Coding Agent | Heading-level correction: raised §3.1 from `####` to `###` so it sits directly under `## 3`, without changing its content or any contract. No decision, ADR status, Open Question, identifier, or approval status changed; Project Owner re-review required. |
| `2026-12-28` | `Approved` *(revision pending re-review)* | Documentation / Coding Agent | Added `disposition_provenance` (`caller_declared` / `engine_evaluated`) to the Boundary Outcome Contract and to contract validation, per `ADR-011`. Recorded the `boundary_outcome_member` mapping inconsistency in §3.1 as a separate issue and left it unfixed. No other contract, rule, Open Question, or approval status changed; Project Owner re-review required. |
| `2026-12-29` | `Approved` *(revision pending re-review)* | Documentation / Coding Agent | Phase 8.8 consistency sweep. Corrected active `ADR-006` and `ADR-007` status references to Accepted. No decision, rule, Open Question, or approval status changed. |
| `2026-12-31` | `Approved` *(revision pending re-review)* | Documentation / Coding Agent | Recorded `ADR-012` Phase 8.12 run-reference direction: matching and technical processing records reference `matching_run` through `matching_run_id`; the run context mapping now names `processing_run`, `canonicalization_run`, and `matching_run`. No contract field, decision, Open Question, or approval status changed; Project Owner re-review is required. |
| `2026-12-31` | `Approved` *(revision pending re-review)* | Project Owner | Formal approval of Phase 8.12 and `ADR-012`, including the `matching_run` run reference, the `reconciliation_run` reference-target clarification, and the exact controlled vocabularies and compatibility map. No contract field or Open Question changed. |
