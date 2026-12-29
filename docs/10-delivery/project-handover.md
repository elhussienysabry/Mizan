# MIZAN — Project Handover

## 1. Purpose

This document is the starting point for a developer or team that joins MIZAN. It answers four questions:

- What is MIZAN, and which problem does it address?
- What is settled, and what is still open?
- Where does the authoritative detail live?
- Where should the first implementation work start?

`[Verified Fact]` This is a handover reference, not a specification. It links to the owning document for every detail, and it repeats none of them.

## 2. Scope

**In Scope:**

- The product, the fictional scenario, the MVP scope, and the non-goals.
- Users, the financial workflow, and the architecture in brief.
- The domain invariants that implementation must not weaken.
- Entry points into the technical design, reliability, security, and verification documents.
- The decision and approval state, the Open Questions that matter, and the known risks.
- A suggested first implementation step.

**Out of Scope:**

- Implementation instructions, code, schema, or commands. No implementation exists.
- Approved delivery commitments, dates, or estimates.
- New identifiers, requirements, decisions, or Open Questions.
- Resolving an Open Question or approving a Proposed Decision.

## 3. Status

| Attribute | Value |
| :--- | :--- |
| **Document Title** | MIZAN — Project Handover |
| **Document Path** | `docs/10-delivery/project-handover.md` |
| **Document Status** | `Approved` |
| **Approval State** | Approved |
| **Project Phase** | `Documentation and Discovery Phase` (`PD-01`, `CN-11`) |
| **Review Workstream** | Delivery planning, the final documentation layer. This is an activity inside the current phase, not a new project phase. |
| **Last Updated** | `2026-12-29` |
| **Revision Review** | Approved by Project Owner on `2026-12-29` |
| **Authoring Role** | Documentation / Coding Agent (Draft) |
| **Approval Authority** | Project Owner (Approved) |
| **Governing Standards** | [DOCUMENTATION_STANDARDS.md](../DOCUMENTATION_STANDARDS.md) (`Approved`) |

This document is `Approved` by the Project Owner. Approval applies to the document: it approves no `[Proposed Decision]`, no `ADR`, and no Open Question inside it. It does not authorize implementation.

`[Verified Fact]` **MIZAN is not implemented.** No code, schema, interface, test, dataset, or deployment exists. Nothing in this handover describes running software.

## 4. Context

`[Verified Fact]` MIZAN is a **Financial Reconciliation & Investigation Engine**. It compares financial records across four stages of a payment lifecycle, records what it can prove, and keeps what it cannot prove visible for a human investigator.

`[Verified Fact]` The problem it addresses is recorded in [pain-points-and-business-problems.md](../01-business/pain-points-and-business-problems.md) as `BP-001` to `BP-017`. The goals and measures are `BG-001` to `BG-006` and `KPI-001` to `KPI-012`. The business needs the engine must satisfy are `BR-001` to `BR-023`.

`[Verified Fact]` **The scenario is fictional.** Northstar Commerce is a fictional mid-sized Egyptian B2C e-commerce company (`PD-02`, `ASM-002`). All data is synthetic (`PD-08`). No real company, incident, loss, or performance figure is claimed anywhere in the documentation (`CN-03`, `CN-09`).

---

## 5. Main Content

### 5.1 What MIZAN is

| Aspect | Statement | Source |
| :--- | :--- | :--- |
| Category | Financial Reconciliation & Investigation Engine | `PD-01` |
| Purpose | Show which financial records belong together, which do not, and which cannot be decided from the evidence | `BR-001`, `BR-013`, `BR-014` |
| Method | Conservative Matching: evidence first, ambiguity preserved, no arbitrary choice | `PD-10`, `CN-07` |
| Boundary | Read-only on source records. No refunds, journal entries, or adjustments. | `PD-11`, `CN-05`, `CN-06` |
| Form | Local Developer Tool on one machine | `PD-09`, `CN-04` |
| State | Documentation coverage is complete. Implementation is not started and not authorized. | `DOCUMENTATION_INDEX.md`, [delivery-roadmap-and-milestones.md](./delivery-roadmap-and-milestones.md) |

`[Verified Fact]` The value of the tool is not a match rate. It is a defensible record: each outcome carries its evidence, its run context, and an explicit statement of what the evidence does not prove (`BR-017`, `BR-022`, invariants 7 to 10).

### 5.2 The Northstar Commerce scenario and its limits

| Element | Statement | Source |
| :--- | :--- | :--- |
| Company | Fictional Egyptian B2C e-commerce company | `PD-02`, `ASM-002` |
| Currency | `EGP` only. No FX, no multi-currency. | `PD-06`, `CN-02` |
| Payment channel | Online card payments only. COD and direct bank transfers are deferred. | `PD-07`, `CN-01` |
| Inputs | Synthetic CSV exports for four source categories | `PD-08` |
| Workflow | Orders → Payments → Gateway Settlements → Bank Transactions | `PD-05` |
| Deployment | Local Developer Tool. No cloud, no production integration. | `PD-09`, `CN-04` |

`[Verified Fact]` **Limits a newcomer must respect:**

- The scenario parameters (frequency, severity, financial impact) are not measured facts. They are designed for demonstration (`OQ-007`, `OQ-013`).
- A designed scenario is not evidence that the tool solves a real reconciliation problem (`RISK-12`).
- The tool must never present an unmatched record as a loss, or a technical condition as a discrepancy (invariants 7 and 11).

### 5.3 MVP scope and non-goals

`[Verified Fact]` The MVP is defined by 13 objectives, six capability groups (`CAP-001` to `CAP-039`), a four-level priority model, and 14 explicit exclusions. The authoritative statement is [product-scope-and-mvp.md](../03-product/product-scope-and-mvp.md).

| Scope area | MVP position |
| :--- | :--- |
| Input and data readiness | Accept, preserve, and validate the four synthetic source categories |
| Canonical representation | Source-faithful records with provenance, no invented fields |
| Reconciliation and matching | Three boundaries, conservative outcomes, preserved ambiguity |
| Discrepancies and exceptions | Financial and technical conditions kept separate |
| Evidence and investigation | Evidence packets, unresolved cases visible |
| Run management | Run identity, history, controlled reprocessing |

`[Verified Fact]` **Non-goals, stated as exclusions.** MIZAN does not: support COD or bank transfers; support multi-currency; integrate with real banking or gateway systems; issue refunds; post journal entries; adjust or mutate balances; close discrepancies automatically; assert root causes without evidence; use AI or machine learning for matching; serve multiple companies; provide enterprise user management or permissions; promise production deployment or service levels; replace the source systems. Each exclusion is not a future promise.

### 5.4 Users

| User | Role | Notes |
| :--- | :--- | :--- |
| **Finance Operations** | Primary business user (`PD-03`) | Reviews reconciliation outcomes and investigates exceptions. This is the audience of the business and domain documents. |
| **Data Team** | Secondary technical user (`PD-04`) | Prepares inputs, runs the tool, and supports technical conditions. |

`[Verified Fact]` **The interaction model is open.** `OQ-006` asks how Finance Operations reviews outputs and investigates exceptions. No interface type is decided. A CLI-only tool and a web dashboard are both unapproved assumptions, and neither is assumed anywhere in the documentation.

### 5.5 The core financial workflow

`[Verified Fact]` MIZAN compares four stages across three adjacent boundaries. The authoritative detail is [reconciliation-domain-model.md](../02-domain/reconciliation-domain-model.md).

| Boundary | Left side | Right side | Central difficulty |
| :--- | :--- | :--- | :--- |
| 1 | Orders | Payments | One order may have several payment attempts; not every authorization becomes a capture (`BR-003`, `BR-004`) |
| 2 | Payments | Gateway Settlements | Gross-to-net differences need documented components; refunds appear as deductions (`BR-006`, `BR-008`) |
| 3 | Gateway Settlements | Bank Transactions | Bank references are limited; `1:1`, `1:N`, and `N:1` patterns all occur (`BR-009`, `BR-010`) |

`[Verified Fact]` Three outcomes exist per comparison unit: `Confirmed Match`, `Ambiguous Candidate`, and `Unmatched / Exception`. A missing counterpart is not a loss, and a timing difference is not an unexplained variance (`BR-011`, `BR-014`).

### 5.6 Architecture and technology direction

| Aspect | Direction | Status |
| :--- | :--- | :--- |
| Shape | Modular Monolith: one local application with internally separated areas | Established (`PD-12`, `ADR-001`) |
| Deployment | Local Developer Tool | Established (`PD-09`) |
| Persistence technology | PostgreSQL as the local store | **Accepted** (`ADR-006`, `2026-12-29`) |
| Processing runtime | Python with Polars for tabular processing | **Accepted** (`ADR-007`, `2026-12-29`); Polars is optional |
| Stack direction | `PD-13` names the intended stack; it does not approve the two ADRs | Established as direction only |
| Separation of outcomes | Technical processing outcomes reported separately from financial outcomes | **Proposed** (`ADR-008`), applied in the design as proposed direction |
| Evidence as a first-class concern | Evidence and provenance stored with every outcome | **Proposed** (`ADR-009`) |
| Run identity | Stable run identity bound to snapshot and rule version | **Proposed** (`ADR-010`) |

`[Verified Fact]` Do not read the approved physical database design as approval of PostgreSQL. The design is approved; the technology choice is not (`AR-07`, `RISK-13`).

### 5.7 Components and data flow

`[Verified Fact]` [component-architecture.md](../04-architecture/component-architecture.md) defines 16 logical components in seven groups. [DOCUMENTATION_INDEX.md](../DOCUMENTATION_INDEX.md) §5.D.4 now describes 16 as well; the earlier description of 15 was corrected (`AR-03`).

| Group | Components |
| :--- | :--- |
| A. Input and data readiness | 1 Input Management, 2 Data Validation, 3 Source Data Preservation |
| B. Canonical representation | 4 Canonical Domain Model, 5 Comparison Unit and Match Group Representation |
| C. Reconciliation and matching | 6 Reconciliation Orchestration, 7 Matching Policy, 8 Boundary Outcome Management |
| D. Discrepancies and exceptions | 9 Discrepancy Classification, 10 Technical Exception Management |
| E. Evidence and investigation | 11 Evidence Management, 12 Investigation Support |
| F. Run management and persistence | 13 Run Management, 14 Reprocessing and Comparison, 15 Persistence |
| G. User interaction | 16 User Interaction Boundary |

`[Verified Fact]` The data flow has twelve stages, labelled `A` to `L`: input acquisition, validation and readiness, source preservation, canonical representation, unit and match group preparation, orchestration, conservative matching, boundary outcome management, discrepancy and exception management, evidence and investigation, run management, and reporting. Stage `L` has no owning technical design area (`AR-05`).

`[Verified Fact]` Component dependency-direction principles are approved in principle on `2026-12-29` and recorded in [component-architecture.md](../04-architecture/component-architecture.md) §11.3. Persistence remains the lowest supporting component, durable-state consumers depend on Persistence, domain components do not depend on User Interaction Boundary, and dependencies must not form cycles. Detailed mapping of the 16 logical components into Python packages or modules is deferred; do not treat a package structure as approved.

### 5.8 Domain invariants and financial principles

`[Verified Fact]` Twelve invariants must not be weakened by implementation. They are stated in [reconciliation-domain-model.md](../02-domain/reconciliation-domain-model.md) §9.

| # | Invariant |
| :---: | :--- |
| 1 | No universal cross-system identifier is assumed. Missing references are marked, never fabricated. |
| 2 | Source records stay read-only. No modification, refund, journal entry, or adjustment. |
| 3 | Authorization does not prove capture. |
| 4 | Capture does not prove settlement or bank receipt. |
| 5 | Settlement does not prove bank receipt. |
| 6 | Gross-to-net differences need documented or evidenced components. Undocumented residuals stay unexplained. |
| 7 | An unmatched record does not prove financial loss. |
| 8 | Ambiguous candidates are never confirmed matches. |
| 9 | Reprocessing consistency does not prove reconciliation correctness. |
| 10 | Evidence packet completeness does not prove evidence sufficiency. |
| 11 | Stage-level processing outcomes and boundary-level dispositions stay separate. |
| 12 | The company and all data are fictional and synthetic. |

### 5.9 Key technical design entry points

`[Verified Fact]` All 14 documents in `06-technical-design/` are approved by the Project Owner. Thirteen record `Approved` in metadata; [run-comparison-design.md](../06-technical-design/run-comparison-design.md) still records `Draft / Pending Review` and its metadata conflict is preserved. Its entries `Q-1`–`Q-3` were deferred by the Project Owner on `2026-12-29` and remain pending.

| If you need to know… | Read |
| :--- | :--- |
| Which design areas exist and how they interlock | [technical-design-overview.md](../06-technical-design/technical-design-overview.md) |
| How a source file becomes a preserved and validated record | [ingestion-and-validation-design.md](../06-technical-design/ingestion-and-validation-design.md) |
| What a canonical record contains | [data-contracts-and-schemas.md](../06-technical-design/data-contracts-and-schemas.md), [canonical-processing-design.md](../06-technical-design/canonical-processing-design.md) |
| How matching is structured, and where rules enter | [matching-engine-design.md](../06-technical-design/matching-engine-design.md) |
| How the three boundaries are executed in a run | [reconciliation-execution-design.md](../06-technical-design/reconciliation-execution-design.md) |
| How discrepancies, exceptions, and evidence are recorded | [exception-and-investigation-design.md](../06-technical-design/exception-and-investigation-design.md) |
| How runs, history, and reprocessing work | [persistence-and-run-management-design.md](../06-technical-design/persistence-and-run-management-design.md) |
| What the proposed store looks like | [physical-database-design.md](../06-technical-design/physical-database-design.md) |
| How failures and duplicates are handled | [error-handling-and-idempotency-design.md](../06-technical-design/error-handling-and-idempotency-design.md) |
| Boundaries for the user-facing surface, before a surface is chosen | [api-and-cli-design.md](../06-technical-design/api-and-cli-design.md) |
| How comparison between runs is designed, and what remains pending | [run-comparison-design.md](../06-technical-design/run-comparison-design.md) |
| How synthetic data is generated | [synthetic-data-generator-design.md](../06-technical-design/synthetic-data-generator-design.md) |
| How the design will be verified | [testing-strategy-and-technical-verification.md](../06-technical-design/testing-strategy-and-technical-verification.md) |
| How the data layers, lineage, and storage responsibility are separated | [data-architecture-overview.md](../05-data-architecture/data-architecture-overview.md), [data-lineage-and-provenance.md](../05-data-architecture/data-lineage-and-provenance.md) |

### 5.10 Reliability, security, audit, and testing references

| Concern | What is designed | Document |
| :--- | :--- | :--- |
| Idempotency and repeated operations | Duplicate and repeat behaviour, with conflict handling | [error-handling-and-idempotency-design.md](../06-technical-design/error-handling-and-idempotency-design.md) |
| Recovery and failure isolation | Recovery boundaries and interrupted-run detection as proposed direction | [reliability-and-recovery-design.md](../07-reliability-security/reliability-and-recovery-design.md) |
| Audit | Audit record treatment and audit-write failure behaviour as proposed direction | [audit-and-operational-traceability-design.md](../07-reliability-security/audit-and-operational-traceability-design.md) |
| Security | One trusted local host, synthetic data only, no role model | [security-design.md](../07-reliability-security/security-design.md) |
| Verification cases | Case catalogue over the design areas | [verification-case-catalogue.md](../08-testing/verification-case-catalogue.md) |
| Failure scenarios | Negative and disruptive scenarios, including safety checks | [failure-scenario-suite.md](../08-testing/failure-scenario-suite.md) |
| Property-based checks | Invariant and property checks against the domain rules | [property-based-testing-design.md](../08-testing/property-based-testing-design.md) |
| Benchmark method | How a local run would be measured, with no result claimed | [benchmark-design.md](../08-testing/benchmark-design.md) |
| Evidence location | The reserved place for executed results, currently empty | [README.md](../08-testing/test-evidence/README.md) |

`[Verified Fact]` No test has been executed. `08-testing/test-evidence/` holds no result. The Project Owner approved the complete `08-testing/` folder; its file metadata records three `Approved` entries and two `Draft / Pending Review` entries (`benchmark-design.md`, `test-evidence/README.md`) with conflicting approval-history records preserved.

### 5.11 Established decisions versus proposed ADRs

| ADRs | Status | What it means for you |
| :--- | :--- | :--- |
| `ADR-001` Modular Monolith | Recorded — established Project Decision (`PD-12`) | Build inside one application. Do not add distributed services. |
| `ADR-002` Local Developer Tool | Recorded — established (`PD-09`) | One local machine, local persistence, no cloud. |
| `ADR-003` CSV synthetic input boundary | Recorded — established (`PD-08`) | Read CSV files. Add no production connectors. |
| `ADR-004` Read-only source integrity | Recorded — established (`PD-11`) | Never write to source records or post financial entries. |
| `ADR-005` Conservative Matching philosophy | Recorded — established (`PD-10`) | Prefer an unresolved case over an unsupported confirmation. |
| `ADR-006` PostgreSQL | **Accepted** (`2026-12-29`) | Schema and migrations still need separate design and authorization. |
| `ADR-007` Python and Polars | **Accepted** (`2026-12-29`) | Polars is optional; no performance claim is approved. |
| `ADR-008` Separate technical and financial outcomes | **Proposed** | The design already applies it, as proposed direction. |
| `ADR-009` Evidence and provenance first-class | **Proposed** | Same: designed, not decided. |
| `ADR-010` Explicit run identity and controlled reprocessing | **Proposed** | Same: designed, not decided. |

`[Verified Fact]` The five proposed ADRs are not approved by the approval of any document that rests on them. See [adr-approval-record.md](../09-decisions/adr-approval-record.md) §5.3 and §5.6.

### 5.12 Open Questions that matter most

`[Verified Fact]` Open Questions `OQ-001` to `OQ-027` remain open, except for the approved Phase 8.7 decisions: `OQ-003` (policy), `OQ-004` (partially), `OQ-010`, `OQ-011` (policy), `OQ-012`, `OQ-014`, `OQ-023`, and `OQ-024`. External source-contract limitations remain.

| Question | Subject | What it blocks |
| :--- | :--- | :--- |
| `OQ-003` | Boundary keys approved for policy; external source-contract changes remain | Complete coverage and the deferred settlements↔bank boundary |
| `OQ-004` | Six matching policy groups approved | No policy block; source availability limits remain |
| `OQ-006` | How Finance Operations interacts with MIZAN | Every user-facing surface |
| `OQ-010`, `OQ-024` | Approved eligibility and sequence rules | No policy block |
| `OQ-011` | Independent scopes approved; source scope identity absent | Complete gateway and account coverage |
| `OQ-012` | Capture-only initial scope approved | Refund, partial-capture, chargeback, and adjustment handling |
| `OQ-014` | Net-payout comparison approved; gross-to-net deferred | Fee and gross-to-net explanation |
| `OQ-022` | Timing tolerances and delay thresholds | Delay-breach classification |
| `OQ-023` | Cross-period matching deferred | Period-edge behaviour |
| `OQ-025` | Retention of investigation status and evidence | Retention behaviour |
| `OQ-016` to `OQ-021` | Closure authority, ownership, escalation, sign-off | What the tool may present as final |
| `OQ-003`, `OQ-005` | Scenario detail; synthetic dataset volume and shape | Fixture detail and validation depth |
| `OQ-011`, `OQ-015` | Gateway and bank account count; additional order source | Source inventory |

`[Verified Fact]` The full register is [assumptions-and-constraints.md](../01-business/assumptions-and-constraints.md) §9.

### 5.13 Known risks and implementation constraints

`[Verified Fact]` [risk-assessment.md](../09-decisions/risk-assessment.md) records 14 risks. The five that most constrain implementation:

| Risk | Statement | Practical constraint |
| :--- | :--- | :--- |
| `RISK-01` | A record is confirmed as matched when the evidence does not support it | Never build a "convenience" match rule. Amount or date alone is not evidence (`PR-029`). |
| `RISK-03` | An incomplete source export is treated as a complete input | Validate and record completeness before relying on outcomes (`BR-016`). |
| `RISK-05` | Implementation starts before the matching and policy rules are decided | Build structure only. Do not choose thresholds or rules. |
| `RISK-11` | No interaction surface is decided | Do not build a chosen surface. Keep the interface-neutral boundaries. |
| `RISK-14` | A proposed or stale statement is relied on as approved | Check status before you rely on a statement. Metadata and approval history can differ. |

`[Verified Fact]` **Hard constraints.**

- Read-only source: no write path to source records, ever.
- No invented policy: when a rule is missing, stop at the decision.
- One disposition per eligible comparison unit; one stage-level outcome per eligible record.
- Financial and technical conditions stay separate in storage, output, and counts.
- Every outcome carries run context. No outcome is shown without it.
- No outcome is shown without the limitations that apply to it.

### 5.14 Suggested starting point for the first implementation work

`[Verified Fact]` **This is a suggestion, not an authorization.** The slice below is technically ready: the approved design covers it, and no open policy controls it. It does not mean that implementation may begin. Implementation starts only after the Project Owner records an explicit start authorization.

`[Verified Fact]` **Three separate states apply to every task here.**

| State | Meaning | Current position |
| :--- | :--- | :--- |
| **Technically Ready** | The approved design covers a defined structural task, and no unresolved policy decision controls it. | True for the slice below |
| **Authorized to Start** | The Project Owner has explicitly authorized implementation. | **Not recorded** |
| **Technology Ready** | The technology the code depends on is decided: `ADR-007` for the runtime, `ADR-006` for the store. | **Decided.** Both ADRs are `Accepted` on `2026-12-29`. |

**Reading order, as a suggestion:**

1. Read [DOCUMENTATION_INDEX.md](../DOCUMENTATION_INDEX.md), then this document, then [implementation-readiness-assessment.md](./implementation-readiness-assessment.md) and [delivery-roadmap-and-milestones.md](./delivery-roadmap-and-milestones.md).
2. Read the established decisions: `PD-01` to `PD-13`, `CN-01` to `CN-11`, and `ADR-001` to `ADR-005`.
3. Read the invariants in [reconciliation-domain-model.md](../02-domain/reconciliation-domain-model.md) §9. They are the acceptance spine of the tool.

**The proposed structural slice, which needs no policy decision:**

- Input acceptance, source preservation, structural validation, and canonical representation, per [ingestion-and-validation-design.md](../06-technical-design/ingestion-and-validation-design.md), [data-contracts-and-schemas.md](../06-technical-design/data-contracts-and-schemas.md), and [canonical-processing-design.md](../06-technical-design/canonical-processing-design.md).
- Comparison unit and match group structure, boundary orchestration, evidence records, and the error taxonomy.

**Work that waits for a technology decision, even when it is technically ready:**

- Any code that runs still needs explicit start authorization. `ADR-007` is accepted.
- Any code that reads from or writes to the store still needs schema design and explicit start authorization. `ADR-006` is accepted.

**Work that waits for a policy decision:**

- Matching policy and boundary keys are approved. Orders↔payments and line-detail payments↔settlements can proceed within source limits.
- Settlements↔bank waits for a structured key. External source-contract changes are not implemented.
- Any user-facing surface waits for `OQ-006`.
- Delay classification waits for `OQ-022`. Retention waits for `OQ-025`. Gross-to-net explanation remains deferred.

`[Verified Fact]` The Project Owner approved the local verification route on `2026-12-29` as the first Phase 8.8 deliverable. Once Phase 8.8 is separately authorized, establish the route before implementing matching evaluation logic. The route is approved but not built or executed; its acceptance criteria are in [testing-strategy-and-technical-verification.md](../06-technical-design/testing-strategy-and-technical-verification.md) §6.2.

`[Verified Fact]` Record every result you claim. A claim without a recorded check does not count.

### 5.15 Current documentation state

`[Verified Fact]` **Coverage, metadata, and approval are three different things.** Coverage means that a document exists for the subject. Metadata is what the document says about itself. Approval is what the Project Owner accepted in the review workflow. Complete coverage does not mean that every document is approved at any one level: all ten folders are approved at folder level, while several approved folders hold file metadata that still reads `Draft` or `Draft / Pending Review`, and two approved folders contain specific metadata/approval-history conflicts (`run-comparison-design.md`, `benchmark-design.md`, `test-evidence/README.md`).

| Folder | Recorded in the file | Project Owner approval in the review workflow |
| :--- | :--- | :--- |
| `01-business/` | 1 `Approved`, 7 `Draft` | Approved at folder level |
| `02-domain/` | 4 `Draft` | Approved at folder level |
| `03-product/` | 4 `Draft / Pending Review` | Approved at folder level |
| `04-architecture/` | 5 `Draft / Pending Review` | Approved at folder level |
| `05-data-architecture/` | 5 `Draft / Pending Review` | Approved at folder level |
| `06-technical-design/` | 13 `Approved`, 1 `Draft / Pending Review` | All 14 documents approved; `run-comparison-design.md` metadata remains `Draft / Pending Review` as a recording conflict |
| `07-reliability-security/` | 3 `Approved` | Approved on `2026-12-20` |
| `08-testing/` | 3 `Approved`, 2 `Draft / Pending Review` | Approved as a complete folder; metadata and approval-history conflicts for `benchmark-design.md` and `test-evidence/README.md` preserved |
| `09-decisions/` | 4 `Draft / Pending Review` | Approved at folder level; the file metadata has not been updated |
| `10-delivery/` | 3 `Approved` documents | Approved; this folder |

### 5.16 Known inconsistencies to keep in mind

`[Verified Fact]` These are documented conflicts, not settled answers.

- The settlement-to-bank cardinality wording differs between `company-profile.md` §5.4 and the detailed statements. The domain model follows the detailed statements (`1:1`, `1:N`, `N:1`) and records the conflict.
- The component count is 16 in the component document and 16 in the index description; the earlier index description of 15 was corrected in this reconciliation (`AR-03`).
- The technical design overview says "12 primary design areas" and "twelve" in its supporting note; the earlier "eleven" was corrected (`AR-04`).
- Legacy folder-name references in `DOCUMENTATION_STANDARDS.md`, `technical-design-overview.md`, the `01-business/` references, and the five `05-data-architecture/` path notes were corrected in this reconciliation. `ASM-001` still says nine directories although ten exist, and `OQ-027` remains a register-path question; both are preserved for Project Owner decision (`AR-09`).
- `run-comparison-design.md` is approved with all 14 technical design documents, but its own metadata and text still read `Draft / Pending Review` / "approval has not been granted"; the metadata conflict is preserved. Its entries `Q-1`–`Q-3` were deferred by the Project Owner on `2026-12-29` and remain pending. The smallest resolution is recorded as a proposal in run-comparison-design §1.1 and §3.9.
- The complete `08-testing/` folder is approved, while `benchmark-design.md` and `test-evidence/README.md` still record `Draft / Pending Review`. Their approval-history entries conflict: `benchmark-design.md` carries `Approved` / Project Owner rows, and `test-evidence/README.md` states that earlier approval rows were withdrawn because approval had not been granted. The conflict is preserved.
- The product requirement traceability tables do not compose: §9.1 is not the composition of §9.2 (`TR-01`).
- Eleven product requirements have no recorded verification link: 7 structural and 4 policy-dependent (`TR-02`). A missing link does not prove missing coverage.
- `PR-037` has no technical design home (`TR-03`).
- Dependency-direction principles are approved in principle on `2026-12-29` and recorded in component-architecture §11.3. Detailed mapping of the 16 logical components into Python packages or modules is deferred, and no registered Open Question covers it (`AR-06`). Do not claim package-level architecture is approved.
- [DOCUMENTATION_INDEX.md](../DOCUMENTATION_INDEX.md) lists `09-decisions/` (four documents) and `10-delivery/` (three documents) in its inventory, and all ten folders as approved at folder level. Its current revision remains `Draft / Pending Review` awaiting Project Owner review. `OQ-027` still records a path question for the assumptions register, and that question stays open.

---

## 6. Assumptions and Open Questions

- `[Assumption]` Approval states in the review workflow are taken from the Project Owner's report. The repository does not contain the review record.
- `[Assumption]` A newcomer reads this document after [DOCUMENTATION_INDEX.md](../DOCUMENTATION_INDEX.md), which owns the folder map and the status rules.
- `[Open Question]` Open Questions `OQ-001` to `OQ-027` remain open, except for the approved Phase 8.7 decisions. §5.12 lists those that affect implementation directly.
- `[Proposed Decision]` The suggested starting point in §5.14 is advice, not an approved work item.

## 7. References

Entry points:
- [DOCUMENTATION_INDEX.md](../DOCUMENTATION_INDEX.md)
- [DOCUMENTATION_STANDARDS.md](../DOCUMENTATION_STANDARDS.md)
- [delivery-roadmap-and-milestones.md](./delivery-roadmap-and-milestones.md)
- [implementation-readiness-assessment.md](./implementation-readiness-assessment.md)

Business, domain, and product:
- [company-profile.md](../01-business/company-profile.md)
- [assumptions-and-constraints.md](../01-business/assumptions-and-constraints.md)
- [business-context-and-operating-model.md](../01-business/business-context-and-operating-model.md)
- [business-requirements.md](../01-business/business-requirements.md)
- [stakeholders-and-responsibilities.md](../01-business/stakeholders-and-responsibilities.md)
- [reconciliation-domain-model.md](../02-domain/reconciliation-domain-model.md)
- [conservative-matching-rules.md](../02-domain/conservative-matching-rules.md)
- [discrepancy-and-exception-taxonomy.md](../02-domain/discrepancy-and-exception-taxonomy.md)
- [domain-glossary.md](../02-domain/domain-glossary.md)
- [product-vision-and-principles.md](../03-product/product-vision-and-principles.md)
- [user-personas-and-journeys.md](../03-product/user-personas-and-journeys.md)
- [product-scope-and-mvp.md](../03-product/product-scope-and-mvp.md)
- [product-requirements.md](../03-product/product-requirements.md)

Architecture and design:
- [system-context-and-boundaries.md](../04-architecture/system-context-and-boundaries.md)
- [architecture-overview.md](../04-architecture/architecture-overview.md)
- [component-architecture.md](../04-architecture/component-architecture.md)
- [data-flow-and-processing-architecture.md](../04-architecture/data-flow-and-processing-architecture.md)
- [architecture-decisions.md](../04-architecture/architecture-decisions.md)
- [technical-design-overview.md](../06-technical-design/technical-design-overview.md)
- [reliability-and-recovery-design.md](../07-reliability-security/reliability-and-recovery-design.md)
- [security-design.md](../07-reliability-security/security-design.md)
- [audit-and-operational-traceability-design.md](../07-reliability-security/audit-and-operational-traceability-design.md)

Decision evidence and verification:
- [architecture-review-record.md](../09-decisions/architecture-review-record.md)
- [requirements-traceability-review.md](../09-decisions/requirements-traceability-review.md)
- [risk-assessment.md](../09-decisions/risk-assessment.md)
- [adr-approval-record.md](../09-decisions/adr-approval-record.md)
- [verification-case-catalogue.md](../08-testing/verification-case-catalogue.md)

## 8. Change History

| Date | Status | Author | Summary |
| :--- | :--- | :--- | :--- |
| `2026-12-21` | `Draft / Pending Review` | Documentation / Coding Agent | Initial creation of the Project Handover. Summarises the product, the fictional scenario, the MVP scope and exclusions, the users, the workflow, the architecture and technology direction, the 16 components and 12 data-flow stages, the 12 domain invariants, the design entry points, the decision state, the Open Questions that affect implementation, the risks, the known inconsistencies, and a suggested first implementation slice. States that MIZAN is not implemented. Resolves no Open Question, approves nothing, and duplicates no owning document. |
| `2026-12-21` | `Draft / Pending Review` | Documentation / Coding Agent | Consistency correction. §5.1 records that implementation is neither started nor authorized. §5.14 states that the suggested slice is technically ready but not authorized, defines technically ready, authorized to start, and technology ready, and separates structural work from work that waits on `ADR-006`, `ADR-007`, or a policy decision. §5.15 separates coverage, metadata, and approval. §5.16 describes the `09-decisions/` and `10-delivery/` index entry as stale rather than as the current folder state. No approval, approval date, or metadata was invented, and no file outside this folder was edited. All Open Questions stay open and `ADR-006` to `ADR-010` stay `Proposed`. |
| `2026-12-21` | `Approved` | Project Owner | Project Owner approval of `10-delivery/` and of this document recorded. `Document Status` changed from `Draft / Pending Review` to `Approved`, and `Approval State` from `Pending Review` to `Approved`. No `ADR`, Open Question, or implementation authorization is approved by this act. |
| `2026-12-21` | `Approved` | Documentation / Coding Agent | Documentation state reconciliation after the folder-level reviews. §5.15 now records the Project Owner folder approval in every row, `08-testing/` as not yet approved as a folder, and `10-delivery/` as approved. §5.16 no longer calls the index stale for `09-decisions/` and `10-delivery/`, because the index now lists both. No approval, approval date, or metadata was invented, and no Open Question changed. |
| `2026-12-22` | `Approved` | Documentation / Coding Agent | Documentation reconciliation. §5.7, §5.9, §5.10, §5.15, and §5.16 now record all ten folders approved, all 14 `06-technical-design/` documents approved, the complete `08-testing/` folder approved with mixed metadata/approval-history records, and approval of `07-reliability-security/` on `2026-12-20`. Updated the component-count statement to the corrected 16, recorded the corrected "twelve" wording and legacy-path corrections, and preserved `ASM-001`, `OQ-027`, the metadata/approval-history conflicts, and pending `Q-1`–`Q-3`. No risk, Open Question, ADR status, approval metadata, or implementation authorization changed; Project Owner re-review of this revised approved document is required. |
| `2026-12-29` | `Approved` *(revision pending re-review)* | Documentation / Coding Agent | Recorded that the six `OQ-004` matching policy groups are approved and that exact source attributes and link keys remain under `OQ-003`. Updated the Open Questions summary and the work-that-waits list. No risk, `ADR` status, approval metadata, or implementation authorization changed; Project Owner re-review is required. |
| `2026-12-29` | `Approved` *(revision pending re-review)* | Documentation / Coding Agent | Recorded the Project Owner-approved Phase 8.7 final package: `OQ-003` boundary keys and the `OQ-010`, `OQ-011`, `OQ-012`, `OQ-014`, `OQ-023`, and `OQ-024` decisions. Updated the Open Questions table and work-that-waits list. External source-contract limitations remain. No risk, `ADR` status, approval metadata, or implementation authorization changed. |
| `2026-12-29` | `Approved` | Project Owner | Approved the revised Phase 8.7 handover and accepted `ADR-006` and `ADR-007`. Phase 8.8 start remains unauthorized. |
| `2026-12-29` | `Approved` *(revision pending re-review)* | Documentation / Coding Agent | Phase 8.8 consistency sweep. Active status and gap references now point to component-architecture §11.3 and the run-comparison proposal. Recorded that the local verification route is a Phase 8.8 first deliverable in testing strategy §6.2. No approval, decision, or authorization changed. |
| `2026-12-29` | `Approved` *(revision pending re-review)* | Documentation / Coding Agent | Recorded the Project Owner decisions on `2026-12-29`: dependency-direction principles approved in principle with package mapping deferred; `Q-1`–`Q-3` deferred and the Run Comparison metadata conflict preserved; local verification route approved as the first Phase 8.8 deliverable. Phase 8.8 start remains unauthorized. No code, schema, migration, or approval status changed. |
