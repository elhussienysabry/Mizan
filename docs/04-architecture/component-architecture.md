# MIZAN — Component Architecture

## 1. Document Metadata

| Attribute | Value |
| :--- | :--- |
| **Document Title** | MIZAN — Component Architecture |
| **Document Path** | `docs/04-architecture/component-architecture.md` |
| **Product Name** | **MIZAN** |
| **Product Category** | **Financial Reconciliation & Investigation Engine** |
| **Case Study Context** | **Northstar Commerce** — fictional mid-sized Egyptian B2C e-commerce company (`PD-02`, `ASM-002`) |
| **Project Phase** | **`Architecture & System Design`** |
| **Document Status** | `Draft / Pending Review` |
| **Approval State** | Pending Review |
| **Last Updated** | `2026-12-28` |
| **Authoring Role** | Documentation / Coding Agent (Draft) |
| **Approval Authority** | Project Owner only (Pending Review) |
| **Governing Standards** | [DOCUMENTATION_STANDARDS.md](../DOCUMENTATION_STANDARDS.md) (`Approved`) |
| **Source Documents** | [architecture-overview.md](./architecture-overview.md); [system-context-and-boundaries.md](./system-context-and-boundaries.md); [architecture-decisions.md](./architecture-decisions.md); [assumptions-and-constraints.md](../01-business/assumptions-and-constraints.md); [business-requirements.md](../01-business/business-requirements.md); [reconciliation-domain-model.md](../02-domain/reconciliation-domain-model.md); [conservative-matching-rules.md](../02-domain/conservative-matching-rules.md); [discrepancy-and-exception-taxonomy.md](../02-domain/discrepancy-and-exception-taxonomy.md); [product-scope-and-mvp.md](../03-product/product-scope-and-mvp.md); [product-requirements.md](../03-product/product-requirements.md) |

This document is **not** `Approved`. The Coding / Documentation Agent must not mark it `Approved` or approve its contents on behalf of the Project Owner.

`[Verified Fact]` MIZAN is not implemented. No application code, package, database schema, API, or measured result exists at the time of this draft. This document defines a **logical component architecture**, not a code or package design.

---

## 2. Purpose and Scope

### 2.1 Purpose of Component Architecture

This document defines the internal logical component architecture of MIZAN. It explains which logical components make up MIZAN, what each owns and does not own, how they collaborate, which dependencies are allowed or discouraged, and how business and technical responsibilities remain separate.

### 2.2 In Scope

- Logical component principles applied from the existing baseline.
- A 16-component logical inventory grouped into areas.
- A component responsibility matrix with explicit ownership and exclusions.
- Allowed component interaction and dependency rules.
- A conceptual Mermaid architecture diagram.
- Business versus technical responsibility separation.
- Cross-cutting conceptual responsibilities.
- Component-level quality attributes.
- Deferred component design questions tied to existing Open Questions.
- Component traceability.

### 2.3 Out of Scope

- `[Out of Scope]` Concrete classes, functions, files, packages, modules, endpoints, and database objects.
- `[Out of Scope]` Database schema, migrations, and detailed persistence design (subject to `ADR-006` and later technical design).
- `[Out of Scope]` API contracts, CLI commands, UI design, and interaction formats (`OQ-006`).
- `[Out of Scope]` Concrete Polars/PostgreSQL implementation roles beyond the current proposed ADR status.
- `[Out of Scope]` Matching algorithms, tolerances, thresholds, scoring, or timing rules (`OQ-004`, `OQ-022`).
- `[Out of Scope]` Deployment topology and runtime infrastructure.
- `[Out of Scope]` Resolving, renumbering, or reinterpreting any Open Question or identifier.
- `[Out of Scope]` New business or product capabilities.

### 2.4 Relationship to Other Architecture Documents

| Document | Relationship |
| :--- | :--- |
| [architecture-overview.md](./architecture-overview.md) | Gives the high-level areas, style, and quality attributes. This document defines the logical components inside those areas. |
| [system-context-and-boundaries.md](./system-context-and-boundaries.md) | Defines external actors, source systems, system boundary, and conceptual boundary contracts. Components operate inside that boundary. |
| [architecture-decisions.md](./architecture-decisions.md) | Records `ADR-001`–`ADR-010`. This document reflects those decisions without changing their status. |
| [data-flow-and-processing-architecture.md](./data-flow-and-processing-architecture.md) | Details data movement and processing flow across these components. This document defines logical ownership and dependency rules; the data-flow document describes processing stages, lineage, and guardrails. |

---

## 3. Component Architecture Principles

| Principle | Meaning in This Document | Status |
| :--- | :--- | :--- |
| **Separation of concerns** | Each component owns one logical responsibility and explicitly excludes adjacent responsibilities. | `[Assumption]` proposed design interpretation, grounded in `PD-12` and `BR-021`. |
| **High cohesion and controlled coupling** | Related responsibilities stay inside one component; components depend on explicit logical interfaces, not every other component. | `[Assumption]` proposed design interpretation, grounded in `PD-12`. |
| **Explicit ownership of business rules** | Reconciliation policy, outcome recording, and discrepancy classification are separate ownership areas; orchestration does not own detailed matching rules. | `[Assumption]` proposed design interpretation, grounded in `BR-001`, `BR-013`, `BR-021`. |
| **Domain-first design** | Components reflect domain concepts (Orders, Payment Attempts, Captures, Settlements, Bank Transactions, comparison units, evidence) rather than technical artifacts. | `[Project Decision]` domain foundation in `02-domain/`; component mapping is proposed. |
| **Dependency direction** | Higher-level workflow components consume lower-level owned responsibilities; persistence supports components that need durable state. | `[Assumption]` proposed design interpretation. |
| **Traceability and provenance** | Source data preservation and evidence management preserve source values, references, and run context across components. | `[Project Decision]` `PD-11`; requirements `BR-002`, `BR-017`, `BR-022`. |
| **Testability** | Components can be logically tested in isolation for validation, matching outcomes, discrepancy handling, evidence assembly, and reprocessing comparison. | `[Project Decision]` `PD-13` (Pytest, Hypothesis direction). |
| **Read-only source integrity** | No component has a write or financial-execution path to source systems or source records. | `[Project Decision]` `PD-11`, `CN-05`, `CN-06`; `BR-020`. |
| **Separation between technical failures and financial discrepancies** | Technical input and processing conditions stay distinct from financial discrepancies across component ownership and outputs. | `[Project Decision]` `BR-015`, `BR-021`, `BR-022`; `ADR-008` proposed. |

`[Verified Fact]` Established principles come from existing Project Decisions and requirements. The component decomposition itself is a proposed design interpretation pending Project Owner review.

---

## 4. Logical Component Inventory

`[Assumption]` Component names, grouping, and decomposition are proposed logical interpretations. They are not approved module names, package names, or class names.

### A. Input and Data Readiness

#### 1. Input Management

- **Owns:** Receiving synthetic CSV files; identifying input category and file/run context.
- **Responsible for:** Accepting the four source categories, recording source category and file reference, associating inputs with a run context, and handing categorized raw supplied records to Source Data Preservation before validation.
- **Explicitly does not own:** Interpreting financial matches; classifying technical input defects as financial discrepancies; deciding validation outcomes; repairing or deleting supplied records.
- **Source:** `BR-001`, `BR-015`; `PR-001`; `CAP-001`.

#### 2. Data Validation

- **Owns:** File-level and record-level validation evaluated against the preserved source input, and technical input condition detection.
- **Responsible for:** Evaluating the preserved source input supplied by Source Data Preservation; checking readability, structure, required fields, `EGP` amount format, and parseable timestamps; identifying missing, malformed, duplicate, or structurally invalid input conditions with reasons; releasing valid preserved records for canonical representation with references to preserved source evidence; reporting validation results to the user-facing boundary.
- **Explicitly does not own:** Classifying technical input defects as financial discrepancies; deleting, repairing, or replacing preserved source records; deciding matching outcomes.
- **Source:** `BR-015`, `BR-016`, `BR-021`; `PR-002`–`PR-004`, `PR-007`; `CAP-002`–`CAP-005`.

#### 3. Source Data Preservation

- **Owns:** Preservation of all supplied raw source records and original values before or independently of validation outcomes; source references, source locations, provenance, and explicit unavailable/absent field tracking.
- **Responsible for:** Preserving all supplied records, including records later found invalid or rejected; keeping original values, file/snapshot references, source locations, and provenance traceable; supplying preserved source input to Data Validation; marking absent fields as unavailable; supplying preserved values and provenance for valid records to Canonical Domain Model.
- **Explicitly does not own:** Deciding validation or matching outcomes; silently repairing, substituting, or deleting source records; removing invalid or rejected records; financial decisions.
- **Source:** `BR-002`, `BR-020`; `PR-005`, `PR-008`–`PR-016`; `CAP-006`.

### B. Canonical Domain Representation

#### 4. Canonical Domain Model

- **Owns:** Source-faithful representation of valid records across the four stages.
- **Responsible for:** Representing only valid records released from preserved source input; representing Orders, Payment Attempts, Authorizations, Captures, Refunds, Gateway Settlements, and Bank Transactions separately; preserving lifecycle, source distinctions, and provenance.
- **Explicitly does not own:** Confirming matches; modifying source values; inventing absent fields; treating invalid or rejected records as canonical valid records.
- **Source:** `BR-001`, `BR-002`, `BR-023`; `PR-008`–`PR-016`; `CAP-007`–`CAP-012`.

#### 5. Comparison Unit and Match Group Representation

- **Owns:** Representation of eligible comparison units and grouped relationships.
- **Responsible for:** Structuring units and match groups for supported `1:1`, `1:N`, and `N:1` patterns where the domain permits, with composition and provenance.
- **Explicitly does not own:** Deciding whether a relationship is confirmed; selecting candidates; defining matching thresholds.
- **Source:** `BR-001`, `BR-010`, `BR-023`; `PR-016`, `PR-023`; `CAP-012`, `CAP-017`.

### C. Reconciliation and Matching

#### 6. Reconciliation Orchestration

- **Owns:** Coordinating evaluation across the three adjacent boundaries and tracking stage/boundary execution context.
- **Responsible for:** Invoking boundary evaluation in the context of a run and recording stage/boundary context; coordinating the workflow between components.
- **Explicitly does not own:** Every detailed matching rule; discrepancy closure; financial adjustment.
- **Source:** `BR-001`; `PR-017`–`PR-020`; `CAP-013`–`CAP-015`.

#### 7. Matching Policy

- **Owns:** Declared Conservative Matching semantics and evidence-based relationship evaluation.
- **Responsible for:** Evaluating evidence under approved rules; preserving ambiguity and unmatched outcomes; preserving multi-record relationships where evidence supports them.
- **Explicitly does not own:** Inventing missing identifiers; selecting arbitrary candidates; defining approval authority; performing financial actions.
- **Source:** `PD-10`, `CN-07`; `BR-013`, `BR-014`, `BR-023`; `PR-021`–`PR-034`; `CAP-016`–`CAP-019`.

#### 8. Boundary Outcome Management

- **Owns:** Recording boundary dispositions and keeping outcomes tied to their boundary and comparison unit, together with each outcome's `disposition_provenance` (`ADR-011`).
- **Responsible for:** Recording `Confirmed Match`, `Ambiguous Candidate`, or `Unmatched / Exception` with `engine_evaluated` or `caller_declared` provenance; maintaining the boundary/disposition association; preserving every recorded disposition as outcome evidence; keeping declared outcomes apart from evaluated coverage; passing only outcomes with applicable observable financial conditions to Discrepancy Classification.
- **Explicitly does not own:** Investigation closure; financial adjustment; approval; classifying technical processing failures; classifying every boundary disposition as a financial discrepancy; inferring provenance from a disposition, a child row, or an insertion method.
- **Source:** `BR-001`, `BR-014`; `PR-021`, `PR-028`; `CAP-012`, `CAP-019`.

### D. Discrepancy and Exception Management

#### 9. Discrepancy Classification

- **Owns:** Classification of observable financial differences and conditions where an applicable observable financial condition is present.
- **Responsible for:** Receiving only outcomes with applicable observable financial conditions; categorizing financial conditions, separating documented components from unexplained residuals, and separating symptoms from causes without asserting unsupported root causes.
- **Explicitly does not own:** Technical validation conditions; root-cause claims; automatic closure; financial corrections; treating every boundary disposition as a discrepancy; treating `Confirmed Match` as automatically a discrepancy, `Ambiguous Candidate` as automatically a confirmed financial error, or `Unmatched / Exception` as proof of loss, fraud, or root cause.
- **Source:** `BR-005`, `BR-008`, `BR-011`, `BR-012`, `BR-014`; `PR-027`, `PR-035`–`PR-043`, `PR-046`; `CAP-020`–`CAP-023`, `CAP-025`.

#### 10. Technical Exception Management

- **Owns:** Representation of technical validation and processing conditions.
- **Responsible for:** Receiving technical validation and processing conditions from Data Validation and other processing components; keeping technical conditions separate from financial discrepancies; recording technical reason categories, source locations, and references to preserved source evidence.
- **Explicitly does not own:** Turning failed input or failed runs into financial exceptions; matching outcomes; deleting defective records.
- **Source:** `BR-015`, `BR-016`, `BR-021`; `PR-004`, `PR-044`, `PR-045`; `CAP-024`.

### E. Evidence and Investigation

#### 11. Evidence Management

- **Owns:** Collecting and preserving evidence supporting outcomes and tracking available versus missing evidence.
- **Responsible for:** Assembling evidence packets, preserving traceability to source records and run/rule context, and distinguishing packet completeness from evidence sufficiency.
- **Explicitly does not own:** Declaring completeness as sign-off; deciding investigation closure; replacing source records.
- **Source:** `BR-002`, `BR-017`, `BR-022`; `PR-047`–`PR-051`; `CAP-026`–`CAP-030`.

#### 12. Investigation Support

- **Owns:** Presenting investigation context for Finance Operations and supporting human review of unresolved cases.
- **Responsible for:** Organizing outcomes, evidence, and unresolved conditions for review; supporting transparency without automatic decisions.
- **Explicitly does not own:** Assuming formal approval or closure authority; asserting root cause; executing corrections or adjustments.
- **Source:** `BR-019`; `PR-052`, `PR-053`; `CAP-031`, `CAP-033`.

### F. Run Management and Persistence

#### 13. Run Management

- **Owns:** Run identity, run context, and run lifecycle coordination.
- **Responsible for:** Creating and tracking run identity tied to snapshot/period/rule version; distinguishing a new input snapshot from reprocessing.
- **Explicitly does not own:** Matching rules; financial classification; deleting historical runs.
- **Source:** `BR-018`; `PR-056`–`PR-062`; `CAP-029`, `CAP-035`.

#### 14. Reprocessing and Comparison

- **Owns:** Comparing outcomes across runs and identifying changes.
- **Responsible for:** Identifying added, dropped, changed, and regrouped outcomes; preserving historical run results.
- **Explicitly does not own:** Overwriting historical run results; deciding correctness; financial adjustments.
- **Source:** `BR-018`; `PR-058`–`PR-061`, `PR-068`; `CAP-036`–`CAP-039`.

#### 15. Persistence

- **Owns:** Durable storage support required by the application.
- **Responsible for:** Supporting source provenance, reconciliation outcomes, evidence, run history, and reprocessing context as a supporting component; durable-state consumers depend on Persistence. Detailed schema and persistence design remain subject to `ADR-006` (Accepted) and later technical design.
- **Explicitly does not own:** Business rule decisions; initiating or owning business flow; schema definition in this document; source-system writes.
- **Source:** `BR-002`, `BR-017`, `BR-018`; `PR-005`, `PR-051`, `PR-056`–`PR-060`; `ADR-006`.

### G. User Interaction

#### 16. User Interaction Boundary

- **Owns:** Exposing relevant capabilities to Finance Operations and the Data Team.
- **Responsible for:** Submitting permitted input and requests to the relevant components; presenting validation results from Data Validation, technical outputs from Technical Exception Management, business outcomes and evidence from Evidence Management and Investigation Support, and run context and comparison results from Run Management and Reprocessing and Comparison; separating business-facing investigation information from technical validation and run information.
- **Explicitly does not own:** Assuming a final CLI, UI, or API surface (`OQ-006`); owning matching, evidence, validation, or persistence logic.
- **Source:** `PD-03`, `PD-04`; `OQ-006`; `BR-021`; `PR-063`–`PR-070`; `CAP-032`.

### Cross-Cutting Responsibilities (Not Additional Domain Components)

`[Assumption]` Conceptual shared responsibilities apply across components without creating a new business component:

- configuration and rule/configuration versioning;
- logging and observability concepts;
- error handling and error categories;
- provenance preservation;
- data integrity guardrails;
- repeatability context;
- testability support.

Specific libraries and configurations are out of scope (§9).

---

## 5. Component Responsibility Matrix

`[Assumption]` Ownership below is proposed logical ownership. Identifiers list the most relevant links, not every applicable requirement.

| Component | Primary Responsibility | Inputs | Outputs | Owns | Explicitly Does Not Own | Main Collaborators | Related BR / PR / CAP |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **1. Input Management** | Receive synthetic CSV inputs and identify category/file/run context. | Synthetic CSV files; run request context. | Categorized raw supplied records with file/run references handed to Source Data Preservation before validation. | Input intake and source category/file reference. | Financial matching; deciding validation outcomes; technical classification of defects; source repair or deletion. | Source Data Preservation; Run Management; User Interaction Boundary. | `BR-001`, `BR-015`; `PR-001`; `CAP-001` |
| **2. Data Validation** | Evaluate preserved source input and detect technical input conditions. | Preserved source input from Source Data Preservation; run context. | Validation pass/fail results sent to User Interaction Boundary; technical conditions with reasons/locations; valid-record release references to Canonical Domain Model. | File-level and record-level validation against preserved input. | Financial discrepancy classification; deleting, repairing, or replacing preserved records. | Source Data Preservation; Canonical Domain Model; Technical Exception Management; User Interaction Boundary. | `BR-015`, `BR-016`, `BR-021`; `PR-002`–`PR-004`, `PR-007`; `CAP-002`–`CAP-005` |
| **3. Source Data Preservation** | Preserve all supplied raw records, original values, references, source locations, and provenance before or independently of validation outcomes. | Categorized raw supplied records and file/snapshot references from Input Management. | Preserved source input for validation; preserved records with original values, file/snapshot references, source locations, and provenance for valid, invalid, and rejected records; unavailable-field markers. | Raw source preservation and traceability before validation; absent-field marking. | Deciding validity; silent repair or substitution; deleting invalid or rejected records; financial decisions. | Input Management; Data Validation; Canonical Domain Model; Evidence Management; Persistence. | `BR-002`, `BR-020`; `PR-005`, `PR-008`–`PR-016`; `CAP-006` |
| **4. Canonical Domain Model** | Represent source-faithful valid records across the four stages. | Valid records released by Data Validation; preserved source values and provenance from Source Data Preservation. | Canonical orders, payment events, settlements, bank transactions. | Stage record concepts and source/lifecycle distinctions for valid records. | Confirming matches; inventing absent fields; modifying sources; treating invalid or rejected records as canonical valid records. | Source Data Preservation; Data Validation; Comparison Unit Representation; Reconciliation Orchestration. | `BR-001`, `BR-002`, `BR-023`; `PR-008`–`PR-016`; `CAP-007`–`CAP-012` |
| **5. Comparison Unit and Match Group Representation** | Represent eligible units and grouped relationships. | Canonical records; declared boundary/eligibility context. | Comparison units and match groups with composition/provenance. | Unit and group structure representation. | Deciding confirmed relationships; threshold rules. | Canonical Domain Model; Reconciliation Orchestration; Matching Policy. | `BR-001`, `BR-010`, `BR-023`; `PR-016`, `PR-023`; `CAP-012`, `CAP-017` |
| **6. Reconciliation Orchestration** | Coordinate boundary evaluation and track stage/boundary context. | Run context; canonical records; comparison units. | Boundary evaluation coordination and stage/boundary context. | Workflow coordination across three boundaries. | Detailed matching rules; closure; adjustments. | Run Management; Matching Policy; Boundary Outcome Management. | `BR-001`; `PR-017`–`PR-020`; `CAP-013`–`CAP-015` |
| **7. Matching Policy** | Apply declared Conservative Matching and evaluate evidence. | Comparison units; evidence; declared rules/rule version. | Supported relationships, ambiguity, unmatched outcomes, rule context. | Matching semantics and evidence evaluation. | Inventing identifiers; arbitrary selection; financial actions. | Reconciliation Orchestration; Boundary Outcome Management; Evidence Management. | `PD-10`, `BR-013`, `BR-014`, `BR-023`; `PR-021`–`PR-034`; `CAP-016`–`CAP-019` |
| **8. Boundary Outcome Management** | Record boundary dispositions tied to boundary and comparison unit, with the origin of each disposition. | Matching evaluations; explicit caller declarations; boundary/unit context. | All recorded dispositions (`Confirmed Match`, `Ambiguous Candidate`, `Unmatched / Exception`) with `caller_declared` or `engine_evaluated` provenance; outcome evidence; qualified outcomes with applicable observable financial conditions for classification. | Disposition recording and association; provenance recording; outcome evidence preservation handoff; qualification of outcomes for financial classification. | Closure; adjustment; technical failure classification; classifying every disposition as a financial discrepancy; inferring provenance. | Matching Policy; Evidence Management; Discrepancy Classification; Reprocessing; Persistence. | `BR-001`, `BR-014`; `PR-021`, `PR-028`; `CAP-012`, `CAP-019` |
| **9. Discrepancy Classification** | Classify observable financial differences and conditions only where applicable observable financial conditions exist. | Outcomes with applicable observable financial conditions; available financial evidence; documented components. | Financial condition categories; residual visibility; unresolved markers. | Financial classification and residual separation. | Technical input failures; root-cause claims; closure; correction; classifying every boundary disposition as a discrepancy. | Boundary Outcome Management; Evidence Management. | `BR-005`, `BR-008`, `BR-011`, `BR-012`, `BR-014`; `PR-027`, `PR-035`–`PR-043`, `PR-046`; `CAP-020`–`CAP-023`, `CAP-025` |
| **10. Technical Exception Management** | Represent technical validation and processing conditions. | Technical validation and processing conditions from Data Validation and other processing components. | Technical conditions, reason categories, source locations, and preserved source references; separate from financial outcomes. | Technical condition representation. | Financial discrepancy classification; deleting inputs; failing run as financial exception. | Data Validation; Evidence Management; User Interaction Boundary. | `BR-015`, `BR-016`, `BR-021`; `PR-004`, `PR-044`, `PR-045`; `CAP-024` |
| **11. Evidence Management** | Preserve supporting evidence and track available/missing evidence. | Outcomes; financial and technical conditions; source provenance; run/rule context. | Evidence packets; available/missing evidence markers; context. | Evidence assembly, traceability, and completeness/sufficiency distinction. | Formal sign-off; closure; replacing source records. | Source Data Preservation; Matching Policy; Boundary Outcome Management; Discrepancy Classification; Investigation Support; Persistence. | `BR-002`, `BR-017`, `BR-022`; `PR-047`–`PR-051`; `CAP-026`–`CAP-030` |
| **12. Investigation Support** | Present investigation context and support human review. | Evidence packets; boundary outcomes; unresolved conditions. | Investigation views/context; unresolved-case transparency. | Human review support; unresolved-case presentation. | Approval/closure authority; root-cause assertion; financial correction. | Evidence Management; User Interaction Boundary; Finance Operations (actor). | `BR-019`; `PR-052`, `PR-053`; `CAP-031`, `CAP-033` |
| **13. Run Management** | Create and track run identity, context, and lifecycle. | Input snapshot/period context; rule/configuration version. | Run identity and run context; lifecycle coordination. | Run identity, snapshot/rule binding, lifecycle. | Matching rules; financial classification; overwriting history. | Input Management; Reconciliation Orchestration; Reprocessing and Comparison; Persistence. | `BR-018`; `PR-056`–`PR-062`; `CAP-029`, `CAP-035` |
| **14. Reprocessing and Comparison** | Compare outcomes across runs and identify changes. Behavior is specified in [run-comparison-design.md](../06-technical-design/run-comparison-design.md): preconditions, comparability states, stable outcome identity, four non-overlapping classifications, insert-once comparison results, and no writes to historical runs. | Prior run outcomes; current run outcomes; run context; declared identity definition. | Added/dropped/changed/regrouped comparison results; comparison-scoped technical conditions. | Cross-run comparison. | Overwriting historical results; correctness judgement; adjustments; resolving exceptions; identity guessing. | Run Management; Boundary Outcome Management; Evidence Management; Persistence. | `BR-018`; `PR-058`–`PR-061`, `PR-068`; `CAP-036`–`CAP-039` |
| **15. Persistence** | Supporting component providing durable storage for components that require retained state. | Durable-state data and context from Source Data Preservation, Canonical Domain Model, Boundary Outcome Management, Evidence Management, Run Management, and Reprocessing and Comparison. | Stored/retrieved source provenance, outcomes, evidence, run history, and reprocessing context. | Durable storage support. | Business rules; initiating or owning business flow; schema definition here; source-system writes. | Source Data Preservation; Canonical Domain Model; Boundary Outcome Management; Evidence Management; Run Management; Reprocessing and Comparison. | `BR-002`, `BR-017`, `BR-018`; `PR-005`, `PR-051`, `PR-056`–`PR-060`; `ADR-006` |
| **16. User Interaction Boundary** | Expose capabilities to Finance Operations and Data Team. | Permitted user input and requests; validation results; technical outputs; business outcomes and evidence; run context and comparison results. | User-facing inputs/requests to relevant components and separated business/technical outputs. | Interaction boundary and audience separation. | Final CLI/UI/API decision (`OQ-006`); domain rules; matching, validation, evidence, or persistence logic. | Finance Operations (actor); Data Team (actor); Input Management; Data Validation; Technical Exception Management; Evidence Management; Investigation Support; Run Management; Reprocessing and Comparison. | `PD-03`, `PD-04`; `BR-021`; `PR-063`–`PR-070`; `CAP-032` |

---

## 6. Component Interaction and Dependency Rules

`[Assumption]` The flow rules below are proposed logical rules. The dependency-direction principles in §6.4 and §11.3 are approved in principle on `2026-12-29`; package and module mapping is deferred. These rules do not define concrete interfaces, calls, events, or methods.

### 6.1 Allowed Logical Data and Request Flows (Data-Flow Direction)

`[Assumption]` Rows below show **data or request flow direction** (`sender → receiver`), not component dependency direction. They do not define concrete interfaces. Explicit dependency direction, including durable-state consumers depending on Persistence, is stated in §6.4.

| From | To | Purpose | Constraint |
| :--- | :--- | :--- | :--- |
| Input Management | Source Data Preservation | Pass categorized raw supplied records and file/snapshot references for preservation before validation. | Preservation happens before or independently of validation outcomes; no silent repair or deletion. |
| Source Data Preservation | Data Validation | Supply preserved source input and provenance for evaluation. | Validation evaluates preserved source input; original values remain intact. |
| Data Validation | Canonical Domain Model | Release valid preserved records with references to preserved source evidence. | Only valid records proceed to canonical representation; invalid or rejected records remain preserved and traceable. |
| Data Validation | Technical Exception Management | Report technical input conditions and stage-level rejected outcomes with source locations and references to preserved source evidence. | Technical conditions are never financial discrepancies; rejected records are not silently removed. |
| Source Data Preservation | Canonical Domain Model | Supply preserved source values, provenance, and unavailable-field markers for valid records released by validation. | Original values remain unchanged. |
| Source Data Preservation | Evidence Management | Supply preserved source references, original values, file/snapshot references, and source locations for traceability where relevant. | Preservation covers valid, invalid, and rejected records; evidence does not replace preserved source records. |
| Canonical Domain Model | Comparison Unit and Match Group Representation | Provide canonical records for unit/group structuring. | Unit representation does not confirm relationships. |
| Reconciliation Orchestration | Matching Policy | Invoke evidence-based matching for boundary/unit context. | Orchestration does not own the detailed rules. |
| Matching Policy | Boundary Outcome Management | Pass supported, ambiguous, or unmatched assessments. | Ambiguity is never resolved arbitrarily. |
| Boundary Outcome Management | Discrepancy Classification | Pass only outcomes with applicable observable financial conditions. | Not every boundary disposition is a financial discrepancy; every eligible unit still receives its disposition. |
| Boundary Outcome Management | Evidence Management | Supply every recorded boundary outcome and its context for evidence preservation. | All recorded outcomes are preserved; classification is not required to preserve outcome evidence. |
| Matching Policy, Discrepancy Classification, Technical Exception Management | Evidence Management | Supply matching rationale, applicable financial conditions, and technical context for evidence assembly. | Evidence keeps business and technical context separate and preserves available/missing evidence. |
| Evidence Management | Investigation Support | Supply evidence packets and context for human review. | Support does not assume closure authority. |
| Run Management | Reconciliation Orchestration | Provide run identity/context and coordinate execution lifecycle. | Run identity stays bound to snapshot/rules. |
| Run Management | Reprocessing and Comparison | Provide run context and coordinate reprocessing. | New snapshot processing differs from reprocessing. |
| Source Data Preservation, Canonical Domain Model, Boundary Outcome Management, Evidence Management, Run Management | Persistence | Send and retrieve durable context for preservation, representation, outcomes, evidence, and run history. | Persistence is a supporting component; it does not own business rules. |
| Reprocessing and Comparison | Persistence | Read prior and current outcomes and retain comparison context. | Does not overwrite historical results; Persistence owns no business rules. |
| User Interaction Boundary | Input Management | Submit permitted synthetic CSV inputs and run request context. | Surface remains unresolved (`OQ-006`); no dashboard, CLI, or API is assumed. |
| User Interaction Boundary | Run Management | Submit permitted run and reprocessing requests. | Surface remains unresolved (`OQ-006`). |
| User Interaction Boundary | Investigation Support | Submit permitted investigation context where defined. | `OQ-006`, `OQ-025`; no automatic closure or approval. |
| Data Validation | User Interaction Boundary | Send validation results, including file/record pass-fail results, completeness observations, and limitations. | Consumed through the unresolved interface (`OQ-006`); technical results stay separate from financial outcomes. |
| Technical Exception Management | User Interaction Boundary | Expose technical conditions and validation limitations to the appropriate user-facing boundary. | `OQ-006`; technical outputs are never financial discrepancies. |
| Boundary Outcome Management, Evidence Management, Investigation Support | User Interaction Boundary | Provide business-facing outcomes, evidence packets, and investigation context. | Audience separation (`BR-021`); no closure or approval authority. |
| Run Management | User Interaction Boundary | Provide run context and run history. | `OQ-006`. |
| Reprocessing and Comparison | User Interaction Boundary | Provide run comparison results. | `OQ-006`. |

### 6.2 Discouraged or Disallowed Dependencies

- `[Assumption]` Discouraged: Data Validation depending on Matching Policy or Boundary Outcome Management.
- `[Assumption]` Discouraged: deleting or overwriting preserved source records before validation outcomes are recorded.
- `[Assumption]` Discouraged: Investigation Support depending directly on source files instead of Evidence Management.
- `[Assumption]` Discouraged: Technical Exception Management depending on Discrepancy Classification to create financial outcomes.
- `[Assumption]` Discouraged: Discrepancy Classification receiving every boundary disposition automatically instead of only outcomes with applicable observable financial conditions.
- `[Assumption]` Disallowed: any component depending on a source system for writing, or performing financial execution (`PD-11`, `CN-05`, `CN-06`).
- `[Assumption]` Disallowed: Reprocessing and Comparison overwriting historical run results (`BR-018`).
- `[Assumption]` Disallowed: Persistence initiating or owning business flow or business rules.
- `[Assumption]` Discouraged: every component depending directly on every other component. Dependencies stay purposeful.

### 6.3 Orchestration vs. Ownership of Business Rules

`[Assumption]` Proposed interpretation: Reconciliation Orchestration and Run Management coordinate workflow and lifecycle. They do not own detailed matching rules, classification rules, evidence semantics, or disposition meaning. Matching Policy owns matching semantics; Boundary Outcome Management owns disposition recording; Discrepancy Classification owns financial condition categorization; Evidence Management owns evidence traceability.

### 6.4 Component Dependency Direction

`[Project Decision]` Component dependency direction is approved in principle on `2026-12-29` (§11.3). It is separate from the data/request flow in §6.1. In the table below, `dependent → provider` means the dependent component needs a capability or retained context owned by the provider. The component diagram in §7 shows data/request interaction direction; durable-state links point from consumers to Persistence so handoff and dependency direction are both explicit. Package and module mapping is deferred.

| Dependent Component | Depends On | Reason |
| :--- | :--- | :--- |
| Input Management | Source Data Preservation | Preserve supplied raw records before validation. |
| Data Validation | Source Data Preservation | Evaluate preserved source input instead of post-validation filtered data. |
| Data Validation | Technical Exception Management | Record technical input conditions and rejected-record traceability separately from financial outcomes. |
| Canonical Domain Model | Source Data Preservation; Data Validation | Consume preserved values/provenance and valid-record release. |
| Discrepancy Classification | Boundary Outcome Management; Evidence Management | Receive only qualified outcomes with applicable observable financial conditions and supporting evidence. |
| Evidence Management | Source Data Preservation; Persistence | Reference preserved source evidence and retain evidence context. |
| Source Data Preservation | Persistence | Retain preserved raw records, original values, references, and provenance. |
| Boundary Outcome Management | Persistence | Retain recorded outcomes and outcome context. |
| Run Management | Persistence | Retain run identity, context, and history. |
| Reprocessing and Comparison | Run Management; Persistence | Compare using run context and retained outcomes without overwriting history. |
| Persistence | None (no business component) | Supporting component; it does not depend on business components and does not own business rules. |
| User Interaction Boundary | Input Management; Data Validation; Technical Exception Management; Evidence Management; Investigation Support; Run Management; Reprocessing and Comparison | Submit permitted inputs/requests and present their outputs. Domain components do not depend on a selected interaction surface (`OQ-006`). |

`[Verified Fact]` Source Data Preservation, Canonical Domain Model, Boundary Outcome Management, Evidence Management, Run Management, and Reprocessing and Comparison are durable-state consumers. They depend on Persistence; Persistence supports them without owning business rules.

### 6.5 Boundary Outcome Qualification for Financial Classification

`[Verified Fact]` Boundary dispositions and financial discrepancies are different dimensions:

- Every eligible comparison unit receives its boundary disposition.
- Every recorded outcome states whether the engine evaluated it or an external caller declared it. Only evaluated outcomes count as evaluated coverage.
- Every recorded outcome is preserved in Evidence Management.
- Only outcomes with applicable observable financial conditions proceed to Discrepancy Classification.
- `Confirmed Match` is not automatically a discrepancy.
- `Ambiguous Candidate` is not automatically a confirmed financial error.
- `Unmatched / Exception` does not prove loss, fraud, or root cause.
- Classification preserves the proposed taxonomy and domain semantics and does not assert unsupported causes.

---

## 7. Component Architecture Diagram

`[Assumption]` This is a logical diagram. It shows proposed component relationships. It does not show classes, files, endpoints, or infrastructure.

```mermaid
flowchart TB
    subgraph UI["User Interaction"]
        C16["16 · User Interaction Boundary"]
    end

    subgraph A["A · Input and Data Readiness"]
        C1["1 · Input Management"]
        C2["2 · Data Validation"]
        C3["3 · Source Data Preservation"]
    end

    subgraph B["B · Canonical Domain Representation"]
        C4["4 · Canonical Domain Model"]
        C5["5 · Comparison Unit and Match Group Representation"]
    end

    subgraph C["C · Reconciliation and Matching"]
        C6["6 · Reconciliation Orchestration"]
        C7["7 · Matching Policy"]
        C8["8 · Boundary Outcome Management"]
    end

    subgraph D["D · Discrepancy and Exception Management"]
        C9["9 · Discrepancy Classification"]
        C10["10 · Technical Exception Management"]
    end

    subgraph E["E · Evidence and Investigation"]
        C11["11 · Evidence Management"]
        C12["12 · Investigation Support"]
    end

    subgraph F["F · Run Management and Persistence"]
        C13["13 · Run Management"]
        C14["14 · Reprocessing and Comparison"]
        C15[("15 · Persistence")]
    end

    subgraph X["Cross-cutting responsibilities"]
        XC["Configuration & rule versioning · logging · error handling\nprovenance · data integrity · repeatability · testability"]
    end

    C16 -->|"synthetic CSV inputs / run request"| C1
    C16 -->|"permitted run and reprocessing requests"| C13
    C16 -.->|"permitted investigation context where defined (OQ-025)"| C12
    C1 -->|"categorized raw supplied records for preservation before validation"| C3
    C3 -->|"preserved source input for evaluation"| C2
    C2 -->|"valid records with preserved source references"| C4
    C3 -->|"preserved source values and provenance for valid records"| C4
    C2 -->|"technical input conditions and rejected-record references"| C10
    C3 -.->|"preserved source values, file references, and locations for rejected records"| C10
    C4 --> C5

    C13 -->|"run context"| C6
    C6 --> C7
    C7 --> C8
    C5 --> C6

    C8 -->|"outcomes with applicable observable financial conditions"| C9
    C8 -->|"all recorded outcomes and evidence context"| C11
    C9 --> C11
    C10 -->|"technical context only"| C11
    C3 -.->|"preserved source references and provenance where relevant"| C11

    C11 --> C12
    C11 -->|"business outcomes and evidence packets"| C16
    C12 -->|"investigation support and unresolved-case context"| C16
    C2 -->|"validation results"| C16
    C10 -->|"technical conditions and validation limitations"| C16

    C13 -->|"run context and history"| C16
    C13 --> C14
    C8 -->|"current outcomes"| C14
    C14 -->|"comparison results"| C16

    C3 -.->|"durable-state dependency"| C15
    C4 -.->|"durable-state dependency"| C15
    C8 -.->|"durable-state dependency"| C15
    C11 -.->|"durable-state dependency"| C15
    C13 -.->|"durable-state dependency"| C15
    C14 -.->|"durable-state dependency"| C15
```

### 7.1 Diagram Notes

- Arrows show conceptual data/request interaction direction. Durable-state arrows point from consuming components to Persistence, which matches the dependency direction in §6.4.
- Source inputs enter through the User Interaction Boundary to Input Management as synthetic CSV files (`PD-08`, `PR-001`).
- Source Data Preservation preserves supplied raw records and original values before or independently of validation outcomes. Data Validation evaluates preserved source input. Valid records proceed to Canonical Domain Model; invalid or rejected records remain preserved and traceable through original values, file/snapshot reference, and source location. They are not silently removed.
- Technical input conditions go to Technical Exception Management; they do not pass through Discrepancy Classification as financial outcomes (`BR-021`, `ADR-008`).
- User Interaction Boundary submits permitted input and requests to relevant components. Data Validation sends validation results to User Interaction Boundary; Technical Exception Management exposes technical outputs; Evidence Management and Investigation Support provide business outcomes and evidence; Run Management and Reprocessing and Comparison provide run context, history, and comparison results.
- Every eligible comparison unit receives its boundary disposition, and every recorded outcome is preserved in Evidence Management. Only outcomes with applicable observable financial conditions go to Discrepancy Classification. `Confirmed Match` is not automatically a discrepancy, `Ambiguous Candidate` is not automatically a confirmed financial error, and `Unmatched / Exception` does not prove loss, fraud, or root cause.
- Boundary outcomes go to Discrepancy Classification only when qualified and to Evidence Management for all outcomes; classification and evidence remain separately owned.
- Persistence is a supporting component. Durable-state consumers depend on Persistence; it owns no business rules. No schema or storage design is defined (`ADR-006` Accepted).
- User Interaction Boundary separates business-facing investigation information from technical validation/run information (`BR-021`).
- No component path writes to source systems or performs a financial action (`PD-11`, `CN-05`, `CN-06`).
- The diagram does not decide the interaction surface (`OQ-006`).

---

## 8. Business and Technical Responsibility Separation

| Responsibility Area | Owning Component / Actor | Outside Its Ownership |
| :--- | :--- | :--- |
| Technical input conditions | **Data Validation** and **Technical Exception Management** own technical validation and processing conditions. | Not financial discrepancy classification. |
| Boundary evaluation | **Reconciliation Orchestration** and **Matching Policy** own boundary evaluation and evidence-based matching. | Not investigation closure or financial adjustment. |
| Boundary disposition recording | **Boundary Outcome Management** owns recording dispositions tied to boundary/comparison unit, with their provenance, and preserving every outcome as evidence context. | Not closure authority or adjustment; not automatic financial classification; not inference of provenance. |
| Boundary outcome qualification | **Boundary Outcome Management** records every disposition; **Discrepancy Classification** handles only outcomes with applicable observable financial conditions. | Not every disposition is a discrepancy; `Confirmed Match` is not automatically a discrepancy; `Ambiguous Candidate` is not automatically a confirmed financial error; `Unmatched / Exception` is not proof of loss, fraud, or root cause. |
| Financial discrepancy categorization | **Discrepancy Classification** owns financial discrepancy categorization and residual visibility. | Not root-cause claims, correction, or closure. |
| Evidence traceability | **Evidence Management** owns evidence assembly, source traceability, and available/missing evidence tracking. | Not evidence sufficiency guarantees or formal sign-off. |
| Human review | **Investigation Support** enables human review and unresolved-case presentation. | Not approval or closure authority. |
| Run identity and lifecycle | **Run Management** owns run identity, snapshot/rule binding, lifecycle, and reprocessing coordination. | Not matching rules or outcome correctness. |
| Business investigation | **Finance Operations** owns business review and initial investigation, subject to unresolved governance authority (`OQ-016`–`OQ-021`). | MIZAN does not replace this responsibility. |
| Technical input preparation and troubleshooting | **Data Team** owns technical input preparation, file validation support, local run execution/support, and technical troubleshooting. | Not financial decisions or accounting judgment. |

### 8.1 Why the Separation Matters

- `[Verified Fact]` A technical validation failure is **not** a financial discrepancy. A malformed file, missing required field, or duplicate export row is a data-quality condition, not evidence of a financial anomaly (`BR-015`, `BR-021`, `PR-004`).
- `[Verified Fact]` A financial discrepancy is **not** automatically a technical failure. Valid records can still differ for timing, batching, documented components, or an unexplained residual (`BR-008`, `BR-011`, `BR-021`).
- `[Verified Fact]` A failed run is not proof of a financial discrepancy. Run status and boundary disposition are distinct (`PR-062`).
- `[Verified Fact]` The separation supports correct routing between the Data Team and Finance Operations without assigning unresolved approval authority (`OQ-017`, `OQ-016`).

---

## 9. Cross-Cutting Concerns

`[Assumption]` The responsibilities below are conceptual. No specific libraries, logging formats, or configurations are selected.

| Concern | Conceptual Responsibility | Status / Guardrail |
| :--- | :--- | :--- |
| **Logging and observability** | Record run activity, validation outcomes, processing conditions, and errors sufficiently to understand what happened. | `[Assumption]` Proposed; no production observability target is invented. |
| **Configuration and rule versioning** | Bind runs and outcomes to declared rule/configuration versions so outcomes can be interpreted and compared. | `[Verified Fact]` `BR-018`, `PR-051`, `PR-056`; exact versioning design is deferred. |
| **Error handling** | Distinguish technical errors from financial outcomes; record explicit reasons; do not convert errors into financial discrepancies. | `[Verified Fact]` `BR-015`, `BR-021`; detailed error contracts are deferred. |
| **Provenance** | Preserve source references, original values, file/snapshot references, and run context with outcomes. | `[Verified Fact]` `BR-002`, `BR-017`, `PD-11`. |
| **Data integrity** | Keep source records unchanged; preserve values; support explicit unavailable markers; avoid silent repair. | `[Verified Fact]` `PD-11`, `CN-05`, `CN-06`, `BR-020`. |
| **Repeatability** | Keep run identity tied to snapshot and rule version; support controlled reprocessing and comparison. | `[Verified Fact]` `BR-018`, `PR-056`–`PR-062`. |
| **Testability** | Keep validation, matching policy, classification, evidence, and comparison separable for testing. | `[Project Decision]` `PD-13` (Pytest, Hypothesis direction); test design is later. |

---

## 10. Component-Level Quality Attributes

| Quality Attribute | How the Component Structure Supports It |
| :--- | :--- |
| **Maintainability** | Each concern has one logical owner; detailed matching rules stay in Matching Policy, validation stays in Data Validation, and evidence stays in Evidence Management. |
| **Testability** | Components can be tested separately for validation, matching outcomes, discrepancy classification, evidence assembly, and run comparison. |
| **Traceability** | Source Data Preservation, Evidence Management, and Persistence keep source references, provenance, and run context attached to outcomes. |
| **Explainability** | Evidence Management, Investigation Support, and Discrepancy Classification separate documented components from residuals and expose available/missing evidence. |
| **Repeatability** | Run Management and Reprocessing and Comparison bind runs to snapshots/rules and preserve history without overwriting it. |
| **Modifiability** | Input handling, matching policy, classification, and interaction boundary can change within their ownership areas without rewriting the whole system. |
| **Controlled coupling** | Dependency rules limit direct links; orchestration coordinates without owning every rule; persistence supports without owning business logic. |

`[Verified Fact]` No quantitative target or benchmark claim is made.

---

## 11. Deferred Component Design Questions

### 11.1 Preserved Open Questions

All remain `[Open Question]` and unresolved.

| OQ | Preserved Meaning | Component Design Effect |
| :--- | :--- | :--- |
| `OQ-004` | Exact Conservative Matching rules, tolerance boundaries, ambiguity criteria | Affects Matching Policy and Boundary Outcome Management behavior. |
| `OQ-005` | Synthetic dataset volume, schema shapes, discrepancy patterns | Affects Input Management and Data Validation depth. |
| `OQ-006` | Finance Operations interaction model | Affects User Interaction Boundary surface and capabilities. |
| `OQ-012` | Refund and adjustment event scope | Affects Canonical Domain Model and Discrepancy Classification scope. |
| `OQ-015` | Order source of truth system | Affects whether an additional Orders source exists for input/representation. |
| `OQ-022` | Business-approved timing tolerances and delay thresholds | Affects timing-related classification in Discrepancy Classification only. |
| `OQ-023` | Period cutoff and in-flight handling | Affects Input Management, Data Validation, and run context. |
| `OQ-025` | Investigation status and evidence retention scope | Affects Investigation Support and Persistence retention scope. |

Other Open Questions (`OQ-001`–`OQ-003`, `OQ-007`–`OQ-011`, `OQ-013`, `OQ-014`, `OQ-016`–`OQ-021`, `OQ-024`, `OQ-026`, `OQ-027`) also remain preserved and unresolved.

### 11.2 Detailed Design Items Remaining Open

- Exact module/package structure.
- Component interfaces and contracts.
- Database schema and migrations (subject to later technical design; `ADR-006` is Accepted).
- Transaction boundaries.
- Dependency injection strategy.
- Detailed error contracts.
- Exact processing flow and orchestration sequencing (`data-flow-and-processing-architecture.md`).

`[Verified Fact]` No Open Question is resolved by this document.

### 11.3 Module Boundaries and Dependency Direction (Approved in Principle; Package Mapping Deferred)

`[Project Decision]` On `2026-12-29`, the Project Owner approved the dependency-direction principles in this subsection in principle. Persistence remains the lowest-level supporting component and owns no business rules. Durable-state consumers depend on Persistence, never the reverse. Domain components must not depend on User Interaction Boundary. Dependencies must not form cycles. The documented component relationships and expected orchestration flow are preserved.

`[Verified Fact]` The detailed mapping of the 16 logical components into Python packages or modules is deferred. This document does not approve a package structure. Implementation-level dependency choices stay visible and open.

**Accepted dependency direction:**

- Persistence is the lowest-level supporting component. It depends on no business component and owns no business rules.
- Durable-state consumers depend on Persistence, not the reverse: Source Data Preservation, Canonical Domain Model, Boundary Outcome Management, Evidence Management, Run Management, and Reprocessing and Comparison.
- Input Management depends on Source Data Preservation. Data Validation depends on Source Data Preservation and Technical Exception Management. Canonical Domain Model depends on Source Data Preservation and Data Validation.
- Evidence Management depends on Source Data Preservation and Persistence. Discrepancy Classification depends on Boundary Outcome Management and Evidence Management.
- Run Management depends on Persistence. Reprocessing and Comparison depends on Run Management and Persistence.
- The expected call flow is Reconciliation Orchestration -> Matching Policy -> Boundary Outcome Management. This flow is preserved as the documented orchestration direction.
- User Interaction Boundary may depend on domain capabilities. Domain components must not depend on a selected interaction surface (`OQ-006`).
- Dependencies must not form cycles. A business component must not import Persistence internals or bypass an owning component.

**Remaining unresolved architecture choices:**

1. The exact package or module boundaries in code, and the mapping from the 16 logical components to code modules. This mapping is deferred.
2. Dependency rows missing from §6.4 for Reconciliation Orchestration, Matching Policy, Technical Exception Management, and Investigation Support.
3. Whether the Data Validation -> Technical Exception Management direction is intended as a dependency or as a report flow.
4. Ownership of shared contracts, types, and domain objects, and the import rules that prevent cycles and duplicate models.
5. Whether enforcement uses package layout, an import rule, an architecture test, or review only.
6. Whether User Interaction Boundary is one adapter module or several modules.
7. Whether to register this gap as an Open Question. Assigning a new identifier is a Project Owner decision; no identifier is invented here.
8. How the Phase 8.8 matching implementation fits inside Matching Policy and which components it may depend on.

`[Verified Fact]` The approval is in principle only. It does not approve a Python package structure, implementation-level dependency choices, or Phase 8.8 start.

---

## 12. Traceability

`[Assumption]` The mappings below link each logical component to relevant source identifiers. They do not claim that every component implements every requirement.

| Component | Business Requirements | Product Requirements | Capabilities | ADRs |
| :--- | :--- | :--- | :--- | :--- |
| **1. Input Management** | `BR-001`, `BR-015` | `PR-001` | `CAP-001` | `ADR-003` |
| **2. Data Validation** | `BR-015`, `BR-016`, `BR-021` | `PR-002`–`PR-004`, `PR-007` | `CAP-002`–`CAP-005` | `ADR-003`, `ADR-008` |
| **3. Source Data Preservation** | `BR-002`, `BR-020` | `PR-005`, `PR-008`–`PR-016` | `CAP-006` | `ADR-004`, `ADR-009` |
| **4. Canonical Domain Model** | `BR-001`, `BR-002`, `BR-023` | `PR-008`–`PR-016` | `CAP-007`–`CAP-012` | `ADR-003`, `ADR-008` |
| **5. Comparison Unit and Match Group Representation** | `BR-001`, `BR-010`, `BR-023` | `PR-016`, `PR-023` | `CAP-012`, `CAP-017` | `ADR-005` |
| **6. Reconciliation Orchestration** | `BR-001` | `PR-017`–`PR-020` | `CAP-013`–`CAP-015` | `ADR-001`, `ADR-010` |
| **7. Matching Policy** | `BR-013`, `BR-014`, `BR-023` | `PR-021`–`PR-034` | `CAP-016`–`CAP-019` | `ADR-005`, `ADR-008`, `ADR-009` |
| **8. Boundary Outcome Management** | `BR-001`, `BR-014` | `PR-021`, `PR-028` | `CAP-012`, `CAP-019` | `ADR-008`, `ADR-011` |
| **9. Discrepancy Classification** | `BR-005`, `BR-008`, `BR-011`, `BR-012`, `BR-014` | `PR-027`, `PR-035`–`PR-043`, `PR-046` | `CAP-020`–`CAP-023`, `CAP-025` | `ADR-005`, `ADR-008` |
| **10. Technical Exception Management** | `BR-015`, `BR-016`, `BR-021` | `PR-004`, `PR-044`, `PR-045` | `CAP-024` | `ADR-008` |
| **11. Evidence Management** | `BR-002`, `BR-017`, `BR-022` | `PR-047`–`PR-051` | `CAP-026`–`CAP-030` | `ADR-009` |
| **12. Investigation Support** | `BR-019` | `PR-052`, `PR-053` | `CAP-031`, `CAP-033` | `ADR-009` |
| **13. Run Management** | `BR-018` | `PR-056`–`PR-062` | `CAP-029`, `CAP-035` | `ADR-010` |
| **14. Reprocessing and Comparison** | `BR-018` | `PR-058`–`PR-061`, `PR-068` | `CAP-036`–`CAP-039` | `ADR-010` |
| **15. Persistence** | `BR-002`, `BR-017`, `BR-018` | `PR-005`, `PR-051`, `PR-056`–`PR-060` | `CAP-026`–`CAP-030`, `CAP-035`–`CAP-039` | `ADR-006` |
| **16. User Interaction Boundary** | `BR-021` | `PR-063`–`PR-070` | `CAP-032` | `ADR-002`, `ADR-008` |

---

## 13. References

### Technical Design

- [run-comparison-design.md](../06-technical-design/run-comparison-design.md) — Component 14 behavior

### Business Documentation

- [DOCUMENTATION_INDEX.md](../DOCUMENTATION_INDEX.md)
- [company-profile.md](../01-business/company-profile.md)
- [business-context-and-operating-model.md](../01-business/business-context-and-operating-model.md)
- [stakeholders-and-responsibilities.md](../01-business/stakeholders-and-responsibilities.md)
- [current-state-financial-workflow.md](../01-business/current-state-financial-workflow.md)
- [pain-points-and-business-problems.md](../01-business/pain-points-and-business-problems.md)
- [business-goals-and-kpis.md](../01-business/business-goals-and-kpis.md)
- [business-requirements.md](../01-business/business-requirements.md)
- [assumptions-and-constraints.md](../01-business/assumptions-and-constraints.md)

### Domain Documentation

- [domain-glossary.md](../02-domain/domain-glossary.md)
- [reconciliation-domain-model.md](../02-domain/reconciliation-domain-model.md)
- [conservative-matching-rules.md](../02-domain/conservative-matching-rules.md)
- [discrepancy-and-exception-taxonomy.md](../02-domain/discrepancy-and-exception-taxonomy.md)

### Product Documentation

- [product-vision-and-principles.md](../03-product/product-vision-and-principles.md)
- [user-personas-and-journeys.md](../03-product/user-personas-and-journeys.md)
- [product-scope-and-mvp.md](../03-product/product-scope-and-mvp.md)
- [product-requirements.md](../03-product/product-requirements.md)

### Architecture Documentation

- [architecture-overview.md](./architecture-overview.md)
- [system-context-and-boundaries.md](./system-context-and-boundaries.md)
- [architecture-decisions.md](./architecture-decisions.md)
- [data-flow-and-processing-architecture.md](./data-flow-and-processing-architecture.md)

### Governing Standards

- [DOCUMENTATION_STANDARDS.md](../DOCUMENTATION_STANDARDS.md)

---

## 14. Change History

| Date | Version / Status | Author | Summary |
| :--- | :--- | :--- | :--- |
| `2026-12-17` | `Draft / Pending Review` | Documentation / Coding Agent | Initial creation of `docs/04-architecture/component-architecture.md` covering document metadata, purpose and scope, component architecture principles, 16 logical components, component responsibility matrix, dependency rules, Mermaid component diagram, business/technical separation, cross-cutting concerns, component quality attributes, deferred component questions, and traceability. |
| `2026-12-19` | `Draft / Pending Review` | Documentation / Coding Agent | Consistency remediation after the Cross-Document Consistency Review: component 14 (Reprocessing and Comparison) now points at the defined comparison design, declares its inputs and outputs, and adds identity guessing and exception resolution to its prohibited behavior. No Open Question resolved and no status changed. |
| `2026-12-17` | `Draft / Pending Review` | Documentation / Coding Agent | Corrected raw source preservation before validation, invalid/rejected-record traceability, User Interaction output directions, Persistence dependency direction, and qualification of boundary outcomes for financial classification. Aligned component responsibilities, matrix, interaction table, diagram, and notes. No identifiers or statuses changed. |
| `2026-12-28` | `Draft / Pending Review` | Documentation / Coding Agent | Recorded the `ADR-011` provenance model for Boundary Outcome Management: component §8, the responsibility matrix row, §6.5, the separation table, and the traceability row. Declared outcomes are kept apart from evaluated coverage. No component, dependency rule, Open Question, or status changed. |
| `2026-12-29` | `Draft / Pending Review` | Documentation / Coding Agent | Phase 8.8 consistency sweep. Registered the unregistered module-boundary and dependency-direction gap in §11.3, with expected dependency direction and unresolved choices. Updated active ADR status references to `ADR-006` and `ADR-007` as Accepted. No `OQ` identifier, dependency rule, or approval status was created. |
| `2026-12-29` | `Draft / Pending Review` | Documentation / Coding Agent | Recorded the Project Owner decision on `2026-12-29`: dependency-direction principles approved in principle, including Persistence as lowest supporting component, consumer-to-Persistence direction, no domain dependency on User Interaction Boundary, and no cycles. Detailed mapping of the 16 logical components into Python packages or modules is deferred; no package structure is approved. |
