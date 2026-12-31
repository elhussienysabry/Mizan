# MIZAN — Reconciliation Execution Design

## 1. Document Purpose and Status

### 1.1 Document Metadata

| Attribute | Value |
| :--- | :--- |
| **Document Title** | MIZAN — Reconciliation Execution Design |
| **Document Path** | `docs/06-technical-design/reconciliation-execution-design.md` |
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
| **Governing Technical Design Documents** | [technical-design-overview.md](./technical-design-overview.md), [data-contracts-and-schemas.md](./data-contracts-and-schemas.md), [ingestion-and-validation-design.md](./ingestion-and-validation-design.md), [canonical-processing-design.md](./canonical-processing-design.md), [matching-engine-design.md](./matching-engine-design.md) (`Approved`) |
| **Primary Upstream Sources** | Architecture, Domain, Data Architecture, Product, and Business documents listed in §8 |

This document is `Approved`. It defines proposed execution coordination and run-level behavior, not an orchestration framework, run-state enumeration, interface design, or implementation. PostgreSQL persistence and Python/Polars processing are accepted directions (`ADR-006`, `ADR-007`, `2026-12-29`); explicit run identity and controlled reprocessing remain **Proposed** under `ADR-010`. Phase 8.13 (End-to-End Integration) is formally approved under `ADR-013`.

### 1.2 Purpose and Scope

`[Verified Fact]` This document explains how MIZAN coordinates reconciliation across its three adjacent financial boundaries and manages the execution flow of a reconciliation run. It relies on the dedicated designs for ingestion and validation, canonical processing, and matching rather than repeating their internal behavior.

`[Project Decision]` MIZAN runs as a local developer tool with synthetic CSV inputs, `EGP` only, and Online Card Payments only. Execution is read-only toward source systems, performs no financial actions, and applies Conservative Matching at every boundary. Financial and technical outcomes remain separate.

`[Project Decision]` Each recorded boundary outcome states its `disposition_provenance` (`ADR-011`). This document coordinates execution, and execution produces `engine_evaluated` outcomes at §2 step 7. A `caller_declared` outcome is recorded outside this flow and is not an execution result.

`[Out of Scope]` Python implementation, final orchestration framework, API or CLI commands, scheduling infrastructure, matching algorithms, database DDL, performance targets, run-state enumerations, and synthetic datasets. Interface interaction remains provisional under `OQ-006`.

---

## 2. Execution Flow

`[Assumption]` Execution follows the sequence below. The diagram shows coordination order; it does not imply that matching must run strictly in boundary order or that stages restart automatically.

```mermaid
flowchart TB
    A["1. Start run<br/>assign run identity"] --> B["2. Bind one fixed input snapshot<br/>and one rule/configuration version"]
    B --> C["3. Ingestion and validation"]
    C -->|"valid preserved records"| D["4. Canonical processing"]
    C -.-> X["Technical conditions and<br/>preserved evidence retained"]
    D --> E["5. Prepare eligible comparison units<br/>per boundary"]
    E --> F["6. Execute matching at each boundary"]
    F --> G["7. Record boundary outcomes<br/>and evidence packets"]
    G --> H["8. Complete run with execution status,<br/>evaluated coverage, and explicit limitations"]
    D -.-> X
    F -.-> X
```

| Step | Execution Responsibility | Primary Reference |
| :--- | :--- | :--- |
| **1. Start a reconciliation run** | Assign a unique run identity and bind execution to one declared scope, including the boundary set and period context where supplied. | `ADR-010`; [reconciliation-domain-model.md](../02-domain/reconciliation-domain-model.md) §6.4.1 |
| **2. Bind snapshot and rule version** | Fix the run to one immutable input snapshot and one rule/configuration version. Adding files or changing either input is a new run, never an edit to an existing run. | `ADR-010`; [ingestion-and-validation-design.md](./ingestion-and-validation-design.md) §2 |
| **3. Execute ingestion and validation** | Preserve supplied CSV files and raw records, extract records, and validate files and records. Valid preserved records advance; invalid, rejected, and unreadable inputs remain preserved with technical conditions. | [ingestion-and-validation-design.md](./ingestion-and-validation-design.md) §2–§5 |
| **4. Process canonical records** | Transform each valid preserved record under its declared source-to-canonical mapping and contract version. Unmappable records receive a technical condition and are not forced forward. | [canonical-processing-design.md](./canonical-processing-design.md) §2–§3 |
| **5. Prepare eligible comparison units** | Form the eligible comparison units for each boundary, including composition where supported and eligibility basis where available. Units with undetermined eligibility are marked explicitly. | `OQ-004`, `OQ-010`, `OQ-024`; [matching-engine-design.md](./matching-engine-design.md) §2 |
| **6. Execute matching at each boundary** | Evaluate each eligible unit at its own boundary under the bound rule version, using Conservative Matching with declared rule support and available evidence. | [matching-engine-design.md](./matching-engine-design.md) §2–§5 |
| **7. Record outcomes and evidence** | Record one boundary disposition per evaluated eligible unit with `disposition_provenance = engine_evaluated`, its evidence packet, and its links to the run, boundary, unit, and member canonical records. Declared outcomes are not recorded here. | [matching-engine-design.md](./matching-engine-design.md) §4, §4.1, §6; `ADR-011` |
| **8. Complete the run** | Record the execution status achieved, incomplete stages, processing coverage, and every limitation, technical condition, and partial result. Run completion never hides or changes recorded outcomes and must not present partial execution as full success. | `PR-062`; [data-flow-and-processing-architecture.md](../04-architecture/data-flow-and-processing-architecture.md) §3.K |

`[Verified Fact]` A run's completion status is a statement about execution, not a statement about financial correctness. Reprocessing the same snapshot and rule version creates a distinct run and preserves prior run history. This document ends at recorded outcomes. Comparing two runs is a separate declared operation defined in [run-comparison-design.md](./run-comparison-design.md); execution neither triggers it automatically nor depends on it.

### 2.1 Phase 8.13 implemented workflow

`[Project Decision]` Phase 8.13 (End-to-End Integration) is approved (`ADR-013`). The implemented application path composes existing use cases. It does not introduce a workflow engine, public API, CLI, or dashboard.

`[Verified Fact]` The PostgreSQL end-to-end tests execute the following order:

1. Synthetic CSV inputs are written for the five source files.
2. `RegisterMatchingRuleVersionUseCase` registers one immutable matching rule version.
3. Ingestion and validation preserve the files and produce one input snapshot.
4. Canonicalization produces canonical records from valid preserved records.
5. Matching run start binds snapshot, ingestion run, canonicalization run, rule version, and declared boundaries.
6. Matching execution evaluates eligible units and, by default, finalizes the matching run.
7. Financial discrepancy analysis records conditions for engine-evaluated outcomes.
8. Financial exception creation records exceptions against those conditions.
9. Technical processing records are written only when a caller explicitly records a stage outcome or technical condition.
10. Run comparison is requested explicitly after both runs are finalized.
11. `GetMatchingRunResultUseCase` retrieves the matching-run result view. Comparison results are retrieved through the existing comparison query.

`[Verified Fact]` Matching rule version registration is independent of ingestion. The end-to-end tests register the rule version before ingestion. Matching run start requires the registered rule version, the snapshot, the ingestion run, and the canonicalization run.

`[Verified Fact]` Stage-outcome recording is not automatic. Matching execution, discrepancy analysis, and exception creation do not write `run_stage_outcome` or `technical_processing_condition` rows. Those rows appear in the result view only after explicit recording.

`[Verified Fact]` The coherent result view is `MatchingRunResult`. It is read-only. It keeps these dimensions separate: run status and lifecycle fields; comparison units by boundary and eligibility; boundary outcomes and provenance; financial discrepancy conditions and typed amount roles; technical stage outcomes and technical conditions; and financial exception records. It computes no KPI, score, or financial conclusion. Immutable exception history remains on the existing exception-detail query. Run comparison results remain on the existing comparison query.

---

## 3. Reconciliation Boundaries

`[Verified Fact]` Execution coordinates three adjacent boundaries. Each boundary has its own population of eligible comparison units and its own boundary dispositions; outcomes are never blended into one cross-boundary score.

| Boundary | Execution Scope | Own Unit and Outcome Basis |
| :--- | :--- | :--- |
| **Orders ↔ Payments** | Eligible order units evaluated against captured payment evidence, respecting event distinctions and available eligibility context. | Separate comparison units and dispositions based on order and payment evidence only; does not establish settlement or bank receipt. |
| **Payments ↔ Gateway Settlements** | Eligible capture units evaluated against settlement batch evidence, including batch membership and documented gross-to-net components where supplied. Refund-related records and financial context remain structurally representable, but refund participation at this boundary remains subject to `OQ-012`. | Separate comparison units and dispositions; documented components remain distinct from unexplained residuals; does not establish bank receipt. |
| **Gateway Settlements ↔ Bank Transactions** | Eligible settlement payout units evaluated against bank credit evidence, including supported `1:1`, `1:N` split, and `N:1` grouped composition. | Separate comparison units and dispositions; does not establish order correctness or underlying capture correctness. |

`[Verified Fact]` Shared intermediate records may participate in two adjacent boundaries, so an execution can record multiple boundary outcomes referencing the same canonical record without contradiction (`BR-001`, `ASM-014`). Each boundary's disposition applies only to that boundary and unit. A boundary outcome is never promoted to another boundary's result or overwritten by it.

`[Open Question]` Refund-related records and financial context remain structurally representable, but refund matching or participation in reconciliation execution is not approved as initial MVP scope and remains subject to `OQ-012`. This document does not resolve `OQ-012` or imply that refund matching is mandatory.

---

## 4. Execution Dependencies

Each stage consumes the declared outputs of the previous stages and records its own results. Execution does not repair upstream evidence or fabricate missing outputs to keep later stages running.

| Execution Condition | Coordinated Behavior |
| :--- | :--- |
| **Stage succeeds** | Its outputs, outcomes, and evidence are recorded complete for the inputs it accepted. Downstream stages proceed for the records, units, and boundaries those outputs support. |
| **Stage partially succeeds** | Successfully processed inputs and units continue with full provenance where their required outputs are available. Failed or skipped items remain traceable through stage processing outcomes and technical processing conditions. Incomplete stages and processing coverage remain visible on the stage, affected boundary outcomes, and run-level completion; no partial success is reported as full success. |
| **Stage fails** | The stage records a failure condition with its context and the inputs affected. Dependent stages do not pretend to process missing outputs; they record that they were not executed or not evaluated for the affected items, with stage processing outcomes or technical conditions preserving traceability. Unaffected inputs may still proceed where their required outputs are available. |
| **Some records cannot continue** | Invalid, rejected, or uncanonicalizable records stay preserved and receive explicit technical or stage-level outcomes. They are excluded from the affected boundary unit population, and this exclusion is visible; absence from a boundary outcome never implies a financial conclusion. |
| **One boundary has exceptions while others continue** | `Unmatched / Exception` or `Ambiguous Candidate` dispositions are normal boundary results, not execution failures. Execution continues for other units and other boundaries under their own evidence; exceptions remain for human review and never block or alter unaffected boundary outcomes. |

`[Verified Fact]` A technical failure at ingestion, canonicalization, or unit preparation does not produce a boundary disposition by itself, and a boundary exception does not imply a technical failure. Partial failures, incomplete stages, and processing coverage limitations are always surfaced in run-level completion reporting rather than suppressed. Unaffected inputs may continue when their required outputs are available, while failed or skipped items remain traceable through stage processing outcomes and technical processing conditions. Run status, stage processing outcomes, unit eligibility, and boundary dispositions remain distinct.

---

## 5. Run Results

The five result dimensions below are distinct and must never be treated as interchangeable (`ADR-008`).

| Dimension | What It Describes | Where It Applies | Must Not Be Read As |
| :--- | :--- | :--- | :--- |
| **Run status** | The execution state and completion level of the run as a whole, including partial completion and declared limitations. | One reconciliation run. | A match result, a correctness claim, or a replacement for boundary outcomes. |
| **Stage processing outcomes** | Per relevant processing subject for each stage—depending on the stage, a source file, raw record, canonical record, comparison unit, or run-level operation: processed successfully, rejected, not applicable, or limited/not executed with reason or unresolved marker. | Each stage's relevant subject, not only source records. | A boundary disposition, technical processing condition, or financial discrepancy condition. |
| **Boundary dispositions** | Per eligible comparison unit at one boundary: `Confirmed Match`, `Ambiguous Candidate`, or `Unmatched / Exception`, with `disposition_provenance` stating whether the engine evaluated the unit or an external caller declared the disposition. | Each eligible comparison unit at one boundary. | Proof of financial correctness, bank receipt, loss, or fraud. A declared disposition must not be read as an evaluated result. |
| **Financial discrepancy conditions** | Observable financial differences or inconsistencies surfaced for review under proposed taxonomy categories where applicable. | Boundary outcomes and financial analysis only. | Technical input defects, root causes, confirmed loss, or automatic closure. |
| **Technical processing conditions** | Validation, extraction, canonicalization, unit-preparation, or execution failures with reason and source context. | Files, records, stages, and run operations. | Financial discrepancies, loss, or boundary dispositions. |

`[Verified Fact]` A completed run can carry `Unmatched / Exception` and `Ambiguous Candidate` boundary dispositions alongside technical conditions and partial stage coverage. These coexist as separate records; the run status must not mask them, and no automatic closure, write-off, or financial action follows from any combination.

`[Project Decision]` Phase 8.12 (Technical Processing Path) is approved (`ADR-012`). The stage processing outcomes and stage-level technical conditions defined here are stored in `run_stage_outcome` and `technical_processing_condition`, referencing `matching_run` through `matching_run_id`. The approved stage names, processing outcomes, scope kinds, and compatibility map are in [physical-database-design.md](./physical-database-design.md) §3.2.5. Comparison-scoped technical conditions, such as an `Identical Condition` difference between runs, are recorded in the Phase 8.11 comparison table `run_comparison_technical_condition`. They belong to one comparison and have a comparison-specific ownership and lifecycle; they are not stage-level processing conditions and must not be stored in `technical_processing_condition`. The two models are not merged.

`[Project Decision]` Phase 8.13 (End-to-End Integration) is approved (`ADR-013`). `GetMatchingRunResultUseCase` reads the stored dimensions above for one matching run and returns them as separate fields. The query writes nothing. Boundary outcomes remain distinct from stage processing outcomes. Financial discrepancy conditions remain distinct from technical processing conditions.

---

## 6. Traceability

Every execution result is stored as a MIZAN-derived record linked to its execution context and preserved source evidence.

| Connection | Traceability Requirement |
| :--- | :--- |
| **Run ID** | Every stage result, technical condition, unit, boundary outcome, and evidence packet references the run that produced it. |
| **Input snapshot** | Each run binds to one fixed snapshot; every raw record, source file, and canonical record traces to that snapshot and is not shared silently with a different snapshot. |
| **Rule/configuration version** | Each run binds to one immutable rule/configuration version. Matching and technical processing records inherit their rule-version context through their `matching_run_id` relationship to `matching_run`; no duplicated `rule_version_id` column is required on every derived table. Applied rules carry provisional labeling where applicable. |
| **Source evidence** | Canonical records trace to preserved raw records, source files, and source locations where available; boundary evidence packets trace through participating canonical records to the same preserved evidence. |
| **Comparison units** | Every boundary disposition links to the exact unit evaluated, including its member canonical records and composition (`1:1`, `1:N`, `N:1`). |
| **Boundary outcomes** | Outcomes, evidence packets, and any derived discrepancy conditions link back to their unit, boundary, and run, and every outcome records its producing path as `disposition_provenance`. Conditions never replace the outcome record. |

`[Verified Fact]` Missing or unavailable evidence is represented explicitly rather than by fabricated links. Historical runs and their outcomes are retained unchanged, and reprocessing creates a distinct run. Comparison reads the retained outcomes and never writes them back ([run-comparison-design.md](./run-comparison-design.md)).

**Upstream traceability.** No new identifier is introduced.

| This Document | Product Requirement | Business Requirement | Capability | Decision |
| :--- | :--- | :--- | :--- | :--- |
| §2 Execution flow | `PR-006`, `PR-044`, `PR-045` | `BR-001`, `BR-015` | `CAP-024` | — |
| §3 Reconciliation boundaries | `PR-018`, `PR-019`, `PR-025` | `BR-001`, `BR-006`, `BR-013` | `CAP-021`, `CAP-022` | `ADR-005` (Recorded) |
| §4 Execution dependencies and supplied period context | `PR-038`, `PR-056`, `PR-059` | `BR-012`, `BR-018` | `CAP-036`, `CAP-038` | `ADR-010` (Proposed) |
| §5 Boundary dispositions and run-status separation | `PR-021`, `PR-024`, `PR-062` | `BR-001`, `BR-018` | `CAP-014`, `CAP-029` | `ADR-008` (Proposed) |
| §5 Run results | `PR-062`, `PR-064` | `BR-001`, `BR-018` | `CAP-029`, `CAP-032` | `ADR-008` (Proposed) |
| §6 Traceability | `PR-047`, `PR-051` | `BR-002`, `BR-017` | `CAP-026`, `CAP-029` | `ADR-009` (Proposed) |

---

## 7. Dependencies and Open Questions

`[Open Question]` No existing Open Question is resolved by this document. `ADR-011` adds a provenance value to each recorded outcome. It changes no execution rule and resolves no Open Question, including `OQ-004` and `OQ-006`.

| Open Question | Effect on Execution Design | What Can Proceed Now |
| :--- | :--- | :--- |
| `OQ-004` | Final matching rules, comparison-unit definitions, candidate/ambiguity criteria, tolerances, and therefore the identity component list used by Run Comparison remain open. | Execution sequencing, boundary separation, unit intake, rule-version binding, outcome recording, and evidence linkage. Comparison semantics are defined separately in [run-comparison-design.md](./run-comparison-design.md). |
| `OQ-010`, `OQ-024` | Order eligibility milestone and confirmation-versus-capture sequence rules remain open. | Carry eligibility basis and lifecycle context; mark undetermined eligibility explicitly without encoding a rule. |
| `OQ-011` | Number of gateways and corporate bank accounts affects grouping and account context at the second and third boundaries. | Preserve gateway/account context and keep units and grouping extensible. |
| `OQ-012` | Refund, partial-capture, chargeback, and adjustment scope and whether refunds participate in reconciliation execution remain open. | Preserve refund-related records and financial context as structurally representable; do not treat refund matching as approved or mandatory. |
| `OQ-023` | Period cutoff and in-flight handling affect a run's declared scope and period context. | Record supplied period context and limitations; do not infer cutoff rules or treat in-flight records as missing. |
| `OQ-006` | User interaction and the execution interface remain open. | Interface-neutral execution capabilities, run context, and output separation; no API or CLI surface is defined here. |

---

## 8. References

Governing and technical:
- [DOCUMENTATION_STANDARDS.md](../DOCUMENTATION_STANDARDS.md)
- [technical-design-overview.md](./technical-design-overview.md)
- [run-comparison-design.md](./run-comparison-design.md)
- [data-contracts-and-schemas.md](./data-contracts-and-schemas.md)
- [ingestion-and-validation-design.md](./ingestion-and-validation-design.md)
- [canonical-processing-design.md](./canonical-processing-design.md)
- [matching-engine-design.md](./matching-engine-design.md)
- [physical-database-design.md](./physical-database-design.md)

Architecture, domain, and data architecture:
- [data-flow-and-processing-architecture.md](../04-architecture/data-flow-and-processing-architecture.md)
- [reconciliation-domain-model.md](../02-domain/reconciliation-domain-model.md)
- [conservative-matching-rules.md](../02-domain/conservative-matching-rules.md)
- [discrepancy-and-exception-taxonomy.md](../02-domain/discrepancy-and-exception-taxonomy.md)
- [data-lineage-and-provenance.md](../05-data-architecture/data-lineage-and-provenance.md)
- [architecture-decisions.md](../04-architecture/architecture-decisions.md)

Product and business:
- [product-requirements.md](../03-product/product-requirements.md)
- [business-requirements.md](../01-business/business-requirements.md)
- [assumptions-and-constraints.md](../01-business/assumptions-and-constraints.md)

---

## 9. Change History

| Date | Status | Author | Summary |
| :--- | :--- | :--- | :--- |
| `2026-12-19` | `Draft / Pending Review` | Documentation / Coding Agent | Initial creation of the proposed Reconciliation Execution Design. |
| `2026-12-19` | `Draft / Pending Review` | Documentation / Coding Agent | Clarified partial execution and processing-coverage reporting, including traceability of failed/skipped items and no fabricated outcomes; clarified refund participation at Payments ↔ Gateway Settlements remains subject to `OQ-012`; distinguished run history retention and comparison structures from outcome comparison semantics under `OQ-004`; clarified rule-version inheritance through `run_id`; broadened Stage Processing Outcomes to the relevant subject per stage in alignment with `run_stage_outcome`. No Open Question or status changed. |
| `2026-12-19` | `Approved` | Project Owner | Approved this document on `2026-12-19`. No technical content, decisions, assumptions, or Open Questions changed. |
| `2026-12-19` | `Approved` *(revision pending re-review)* | Documentation / Coding Agent | Consistency remediation after the Cross-Document Consistency Review, including upstream traceability added to existing identifiers. Stated that execution ends at recorded outcomes and that comparison is the separate operation in `run-comparison-design.md`; narrowed the `OQ-004` effect to the identity component list and tolerances. No decision, ADR status, Open Question, or approval status changed. Project Owner re-review required. |
| `2026-12-28` | `Approved` *(revision pending re-review)* | Documentation / Coding Agent | Recorded the `ADR-011` provenance model: §1.2 scope note, §2 step 7 and completion-diagram wording, the §5 boundary-disposition row, and the §6 outcome traceability row. Evaluated coverage is separated from declared outcomes. No execution rule, matching rule, or Open Question changed. Project Owner re-review required. |
| `2026-12-29` | `Approved` *(revision pending re-review)* | Documentation / Coding Agent | Phase 8.8 consistency sweep. Corrected active `ADR-006` and `ADR-007` status references to Accepted. No decision, rule, Open Question, or approval status changed. |
| `2026-12-31` | `Approved` *(revision pending re-review)* | Documentation / Coding Agent | Recorded `ADR-012` Phase 8.12 directions: run-scoped matching and technical processing records reference `matching_run_id` to `matching_run`; comparison-scoped technical conditions stay in `run_comparison_technical_condition` and are separate from stage-level `technical_processing_condition`. No execution rule, Open Question, or approval status changed; Project Owner re-review is required. |
| `2026-12-31` | `Approved` *(revision pending re-review)* | Project Owner | Formal approval of Phase 8.12 and `ADR-012`, including the exact controlled vocabularies and compatibility map in physical database design §3.2.5. Confirmed the separate ownership and lifecycle of stage-level `technical_processing_condition` and comparison-scoped `run_comparison_technical_condition`. No execution rule or Open Question changed. |
| `2026-12-31` | `Approved` *(revision pending re-review)* | Documentation / Coding Agent | Recorded the approved Phase 8.13 implemented workflow, the read-only `MatchingRunResult` view, explicit stage-outcome recording, and the separate retrieval of exception history and run comparison. No execution rule, Open Question, or approval status changed; Project Owner re-review is required. |
| `2026-12-31` | `Approved` *(revision pending re-review)* | Project Owner | Formal approval of Phase 8.13 and `ADR-013`. Confirmed end-to-end integration of the existing workflow and the read-only result view. No execution rule or Open Question changed. |
