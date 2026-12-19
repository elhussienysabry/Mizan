# MIZAN — API and CLI Design

## 1. Document Purpose and Status

### 1.1 Document Metadata

| Attribute | Value |
| :--- | :--- |
| **Document Title** | MIZAN — API and CLI Design |
| **Document Path** | `docs/06-technical-design/api-and-cli-design.md` |
| **Product Name** | **MIZAN** — Financial Reconciliation & Investigation Engine (`PD-01`) |
| **Case Study Context** | **Northstar Commerce** — fictional mid-sized Egyptian B2C e-commerce company (`PD-02`, `ASM-002`) |
| **Project Phase** | **`Technical Design`** (continuation of `Architecture & System Design`; baseline phase in `PD-01` / `CN-11` remains `Documentation and Discovery Phase`) |
| **Document Status** | `Approved` |
| **Approval State** | Approved |
| **Document Owner** | Project Owner |
| **Authoring Role** | Documentation / Coding Agent (Draft) |
| **Approval Authority** | Project Owner |
| **Last Updated** | `2026-12-19` |
| **Governing Standards** | [DOCUMENTATION_STANDARDS.md](../DOCUMENTATION_STANDARDS.md) (`Approved`) |
| **Governing Technical Design Documents** | [technical-design-overview.md](./technical-design-overview.md), [data-contracts-and-schemas.md](./data-contracts-and-schemas.md), [reconciliation-execution-design.md](./reconciliation-execution-design.md), [exception-and-investigation-design.md](./exception-and-investigation-design.md), [persistence-and-run-management-design.md](./persistence-and-run-management-design.md) (`Approved`) |
| **Primary Upstream Sources** | Product, Architecture, Domain, Data Architecture, and Business documents listed in §7 |

This document is `Approved`. It defines proposed interface responsibilities and interaction boundaries, not a final user experience, API contract, or CLI specification. API and CLI are proposed interface roles, not finalized implementation commitments. FastAPI and Typer appear in the intended technology stack (`PD-13`), but their adoption, responsibilities, and whether either is used remain open under `OQ-006`.

### 1.2 Purpose and Scope

`[Verified Fact]` This document clarifies what interface capabilities MIZAN must expose, which responsibilities belong to interfaces versus the core application, and how feedback and errors should be presented without committing to a specific interaction surface. It relies on [product-requirements.md](../03-product/product-requirements.md) and the architecture documents for capability and component definitions rather than repeating them.

`[Project Decision]` MIZAN is a local developer tool with synthetic CSV inputs, `EGP` only, and Online Card Payments only. Interfaces are read-only toward source evidence and cannot perform refunds, journal entries, source corrections, or financial adjustments. Financial and technical outputs remain separate.

`[Out of Scope]` API endpoint paths, request or response schemas, CLI commands or flags, UI screens, user journeys, visual layouts, authentication mechanisms, permission models, implementation code, and detailed error-code formats.

---

## 2. Interface Direction

`[Open Question]` The Finance Operations interaction model is unresolved (`OQ-006`). No CLI use, web dashboard, or other surface for Finance Operations is assumed.

| Interface Role | Proposed Responsibility | What It Is Not |
| :--- | :--- | :--- |
| **Programmatic (API) interface** | Expose the core application's permitted capabilities to internal callers or a future user-facing surface under a clear, stable boundary. | Not a guarantee that the API is the final Finance Operations interface, and not an owner of business logic. |
| **Command-line (CLI) interface** | Support local operation and technical workflows for the Data Team and local execution, including submitted input, run requests, and technical feedback where the interaction model permits. | Not assumed to be the final interface for Finance Operations; not a substitute for business review support. |
| **Finance Operations user-facing interaction** | Present business-facing boundary outcomes, evidence, investigation support, and run context for human review in a way suited to Finance Operations' responsibilities. | Not assumed to be a CLI, not an approval or closure system, and not a decision-maker. |

`[Verified Fact]` Two distinct audiences exist: **Finance Operations** performs business review and initial exception investigation, while the **Data Team** owns technical input preparation, validation support, local run execution, and technical troubleshooting. Interfaces must keep business-facing outputs separate from technical validation and run outputs so neither audience's information is misread as the other's.

`[Assumption]` Internal technical interfaces are the controlled capabilities through which the core application's components collaborate and through which any external surface invokes them. They carry the same validation, provenance, and outcome-separation guarantees as any other interaction; they are not a second business rule path.

`[Verified Fact]` The interaction surface could be satisfied by a CLI, a local API, a lightweight local interface, or a combination. This document defines interface responsibilities and boundaries without selecting among them.

`[Open Question]` API and CLI are proposed interface roles, not finalized implementation commitments. FastAPI and Typer remain intended technology-stack candidates (`PD-13`), but their actual adoption and responsibilities remain subject to `OQ-006`. This document defines interface responsibilities and boundaries without approving a specific API or CLI implementation.

---

## 3. Core Interaction Capabilities

`[Assumption]` The following capabilities are interface-neutral. They describe what an interface must support, not how it is laid out or invoked.

| Capability | Required Interaction Support | Primary Audience |
| :--- | :--- | :--- |
| **Input file and snapshot registration** | Submitting synthetic CSV files with declared source category and submission context; registering a fixed input snapshot; reporting accepted files and recorded context. Registering inputs never implies validation success. | Data Team; Finance Operations where relevant |
| **Validation and ingestion feedback** | Reporting per-file and per-record validation results, reasons, source locations where available, extraction outcomes, and completeness observations as evidence only, without claiming completeness sign-off. | Data Team; Finance Operations where relevant |
| **Starting and tracking reconciliation runs** | Declaring run context (snapshot, rule/configuration version, scope, supplied period context) and starting a distinct run; reporting run status, limitations, and accessible run history separately from outcomes. | Data Team; Finance Operations |
| **Accessing boundary outcomes and evidence** | Retrieving boundary dispositions separately per boundary and unit (`Confirmed Match`, `Ambiguous Candidate`, `Unmatched / Exception`), with reasons or unresolved markers and their evidence packets, provenance, and rule version. | Finance Operations; Data Team where technical context applies |
| **Reviewing ambiguous and exceptional cases** | Presenting all candidate members of a Candidate Set without ranking, unmatched or unresolved outcomes, linked evidence, missing or conflicting evidence markers, and any retained human review context; recording human-recorded observations distinguished from system outcomes where supported. Recording an observation does not establish an approved finding; presenting an investigation case does not imply assignment or workflow management; reviewing an outcome does not grant closure or approval authority. | Finance Operations |
| **Accessing historical runs** | Retrieving and presenting preserved historical runs, their bindings, and their recorded outcomes. Run history access is separate from comparison. | Finance Operations; Data Team |
| **Requesting and reading a run comparison** | Requesting a comparison of a stated baseline run and target run within a stated boundary scope; reporting the comparability state before any difference; reporting added, dropped, changed, and regrouped outcomes per boundary with counts, both recorded sides, difference detail, and explicit limitations; reporting a run-level reprocessing inconsistency when identical snapshot and rules produce a difference. Interfaces must not present a comparison as a financial discrepancy, as a correctness verdict, or as a case resolution. Semantics are defined in [run-comparison-design.md](./run-comparison-design.md). | Finance Operations; Data Team |
| **Accessing technical processing conditions** | Retrieving validation, execution, canonicalization, unit-preparation, and run-level technical conditions with stage context and affected files or records, kept separate from financial outputs. | Data Team; Finance Operations where limitations affect review |

`[Verified Fact]` Interfaces must not imply that an `Ambiguous Candidate` is a confirmed match, that an `Unmatched / Exception` disposition proves loss, or that a completed run proves financial correctness. Partial results and limitations must accompany any presentation of outcomes.

`[Verified Fact]` Human review records remain separate from system-generated outcomes. Recording a human observation does not establish an approved finding, and review access does not grant closure or approval authority. Approval authority, review permissions, assignment, and closure behavior remain unresolved under the relevant Open Questions (`OQ-006`, `OQ-016`–`OQ-021`, `OQ-025`).

---

## 4. Interface Boundaries

| Layer | Owns | Must Not Own or Do |
| :--- | :--- | :--- |
| **API interface** | Exposing permitted capabilities, translating requests into core operations, and returning structured results and errors. | Matching rules, eligibility, validation rules, discrepancy classification, source-evidence modification, or financial actions. |
| **CLI interface** | Local invocation of permitted capabilities, collecting submitted input and run context, and displaying technical and run feedback for local operation. | Alternative business logic, silent repair of input files, hiding technical conditions, or assuming Finance Operations will use it as-is. |
| **Core application** | Ingestion and preservation, validation, canonical processing, execution, Conservative Matching, outcome and evidence assembly, investigation support, and persistence behavior defined in the dedicated technical designs. | Interface layout, endpoint or command shape, presentation choices, or bypassing its own validation and provenance guarantees. |
| **Finance Operations-facing interaction** | Presenting business review context and supporting human judgment where the future interaction model defines it. | Deciding financial correctness, granting closure authority, editing outcomes, or modifying source records. |

`[Verified Fact]` Business rules — matching, eligibility, validation, thresholds, classification, and financial interpretation — belong in the core application and its dedicated designs, never in interface-specific code. Interfaces must invoke declared capabilities and present their results consistently rather than reimplement or override them.

`[Verified Fact]` No interface provides a path to modify, repair, replace, or delete preserved source evidence, or to perform refunds, journal entries, adjustments, or source-system writes. Human review records, where retained, reference existing outcomes rather than altering them; a changed result requires a new reconciliation run.

---

## 5. Errors and Feedback

Feedback must distinguish what failed, where it applies, and which outcome dimension it belongs to.

| Feedback Situation | Interface Behavior |
| :--- | :--- |
| **Validation failure** | Report file-level and record-level validation failures with reason, source location where available, and preserved evidence reference as technical feedback. Show invalid or rejected records as retained, never silently removed. An unreadable file is never presented as an empty valid file. |
| **Execution failure** | Report stage and run failure context, affected scope, and any preserved partial results. Do not present missing stage outputs as completed or as boundary dispositions. |
| **Partial result** | Clearly mark partial completion, coverage limitations, and unprocessed or unevaluated items alongside whatever succeeded. Partial success is not presented as a full result, and unaffected outcomes remain accessible. |
| **Unavailable evidence** | Show unavailable, missing, limited, or conflicting evidence as explicit markers rather than blanks that imply clean data. Packet completeness is not presented as evidence sufficiency. |
| **Financial discrepancy versus technical error** | Keep technical validation, processing, and execution errors separate from financial discrepancy conditions and boundary dispositions. A technical error never appears as a financial loss, discrepancy, or `Unmatched / Exception` disposition by itself. |
| **Unresolved cases** | Present unresolved or ambiguous states as unresolved; do not force a reason, root cause, closure, or recommendation where policy and evidence are absent. |

`[Verified Fact]` Partial results, technical processing conditions, financial discrepancy conditions, and boundary dispositions remain separately represented in all feedback. A technical error must never be presented as a financial discrepancy or as an `Unmatched / Exception` disposition.

`[Verified Fact]` Error feedback must not leak or fabricate source values, silently coerce inputs, or claim that repeatability, completeness, or a completed run establishes correctness. Exact error formats, status values, and presentation details remain for later design.

---

### 5.1 Upstream Traceability

No new identifier is introduced. Each mapping rests on the content of the named section.

| This Document | Product Requirement | Business Requirement | Capability | Decision |
| :--- | :--- | :--- | :--- | :--- |
| §2 Interface direction | `PR-047`, `PR-063` | — | `CAP-027`, `CAP-030` | `OQ-006` open; `PD-03`, `PD-04` |
| §3 Input, validation, and run capabilities | `PR-001`, `PR-056`, `PR-058` | `BR-018` | `CAP-005`, `CAP-036`, `CAP-037` | `ADR-010` (Proposed) |
| §3 Outcome, evidence, and comparison capabilities | `PR-047`, `PR-066`, `PR-068` | `BR-013`, `BR-014`, `BR-017` | `CAP-027`, `CAP-030`, `CAP-039` | — |
| §4 Interface boundaries | `PR-054` | `BR-021` | `CAP-032` | `ADR-008` (Proposed) |
| §5 Errors and feedback | `PR-044`, `PR-045`, `PR-049`, `PR-067` | `BR-015`, `BR-022` | `CAP-024`, `CAP-028` | — |

---

## 6. Open Questions and Dependencies

`[Open Question]` No existing Open Question is resolved by this document.

| Open Question | Effect on Interface Design | What Can Proceed Now |
| :--- | :--- | :--- |
| `OQ-006` | Final Finance Operations interaction model, whether API and/or CLI are used, adoption and responsibilities of FastAPI and Typer candidates, permissions, assignment, and presentation of review and technical output remain open. | Interface-neutral capabilities, audience separation, boundary responsibilities, feedback principles, and Interface/API/CLI role separation without approving a specific implementation. |
| `OQ-004` | Matching rules, comparison-unit behavior, candidate criteria, tolerances, and therefore the identity component list used by Run Comparison remain open. Comparison behavior itself is defined in [run-comparison-design.md](./run-comparison-design.md) §3.7. | Present candidate sets without ranking, dispositions as recorded, preserved historical runs, and run comparison with a declared identity definition. |
| `OQ-025` | Retained investigation status, notes, review context scope, permissions, assignment, and closure behavior remain open. | Support recording human-recorded observations distinct from system outcomes where defined, without inventing statuses, assignment workflows, approved findings, closure authority, or retention. |
| `OQ-023` | Period cutoff and in-flight handling remain open. | Accept and display supplied period context and limitations without inferring cutoffs. |
| `OQ-016`–`OQ-021` | Approval, closure, correction, escalation, and completeness sign-off authority remain open. | Present conditions for human review without implying authority, approval, closure, permissions, or assignment. |

`[Verified Fact]` What can be designed now is the required capability set, audience separation, layer boundaries, and error/feedback behavior. What remains blocked is the chosen interaction surface, concrete API or CLI shapes, request and response contracts, command names, authentication, permissions, and presentation design.

---

## 7. References

Governing and technical:
- [DOCUMENTATION_STANDARDS.md](../DOCUMENTATION_STANDARDS.md)
- [technical-design-overview.md](./technical-design-overview.md)
- [run-comparison-design.md](./run-comparison-design.md)
- [data-contracts-and-schemas.md](./data-contracts-and-schemas.md)
- [ingestion-and-validation-design.md](./ingestion-and-validation-design.md)
- [canonical-processing-design.md](./canonical-processing-design.md)
- [matching-engine-design.md](./matching-engine-design.md)
- [reconciliation-execution-design.md](./reconciliation-execution-design.md)
- [exception-and-investigation-design.md](./exception-and-investigation-design.md)
- [persistence-and-run-management-design.md](./persistence-and-run-management-design.md)

Product, architecture, domain, and business:
- [product-requirements.md](../03-product/product-requirements.md)
- [product-scope-and-mvp.md](../03-product/product-scope-and-mvp.md)
- [user-personas-and-journeys.md](../03-product/user-personas-and-journeys.md)
- [architecture-overview.md](../04-architecture/architecture-overview.md)
- [component-architecture.md](../04-architecture/component-architecture.md)
- [system-context-and-boundaries.md](../04-architecture/system-context-and-boundaries.md)
- [reconciliation-domain-model.md](../02-domain/reconciliation-domain-model.md)
- [discrepancy-and-exception-taxonomy.md](../02-domain/discrepancy-and-exception-taxonomy.md)
- [business-requirements.md](../01-business/business-requirements.md)
- [assumptions-and-constraints.md](../01-business/assumptions-and-constraints.md)

---

## 8. Change History

| Date | Status | Author | Summary |
| :--- | :--- | :--- | :--- |
| `2026-12-19` | `Draft / Pending Review` | Documentation / Coding Agent | Initial creation of the proposed API and CLI Design. |
| `2026-12-19` | `Draft / Pending Review` | Documentation / Coding Agent | Aligned historical run access with `OQ-004` by separating preserved run history from provisional comparison semantics and unapproved added/dropped/changed/regrouped or reprocessing-inconsistency detection; clarified API/CLI as proposed roles and FastAPI/Typer as candidates subject to `OQ-006`; aligned human review capabilities with Exception and Investigation Design limits on approved findings, assignment, permissions, and closure authority; reinforced separate representation of partial results, technical conditions, financial conditions, and boundary dispositions. No Open Question or status changed. |
| `2026-12-19` | `Approved` | Project Owner | Approved this document on `2026-12-19`. No technical content, decisions, assumptions, or Open Questions changed. |
| `2026-12-19` | `Approved` *(revision pending re-review)* | Documentation / Coding Agent | Consistency remediation after the Cross-Document Consistency Review, including upstream traceability added to existing identifiers. Split the historical-runs capability into run history access and run comparison, and replaced the statement that added, dropped, changed, and regrouped comparison is unapproved with the defined comparison behavior in `run-comparison-design.md`. Narrowed the `OQ-004` effect to the identity component list and tolerances. No decision, ADR status, Open Question, or approval status changed. Project Owner re-review required. |
