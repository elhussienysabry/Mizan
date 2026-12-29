# MIZAN — Technical Design Overview

## 1. Document Purpose and Status

### 1.1 Document Metadata

| Attribute | Value |
| :--- | :--- |
| **Document Title** | MIZAN — Technical Design Overview |
| **Document Path** | `docs/06-technical-design/technical-design-overview.md` |
| **Product Name** | **MIZAN** — Financial Reconciliation & Investigation Engine (`PD-01`) |
| **Case Study Context** | **Northstar Commerce** — fictional mid-sized Egyptian B2C e-commerce company (`PD-02`, `ASM-002`) |
| **Project Phase** | **`Technical Design`** (continuation of `Architecture & System Design`; baseline phase in `PD-01` / `CN-11` remains `Documentation and Discovery Phase`) |
| **Document Status** | `Approved` |
| **Approval State** | Approved |
| **Document Owner** | Project Owner |
| **Authoring Role** | Documentation / Coding Agent (Draft) |
| **Approval Authority** | Project Owner |
| **Last Updated** | `2026-12-29` |
| **Revision Review** | Approved by Project Owner on `2026-12-29` |
| **Governing Standards** | [DOCUMENTATION_STANDARDS.md](../DOCUMENTATION_STANDARDS.md) (`Approved`) |
| **Primary Upstream Sources** | Business, Domain, Product, Architecture, and Data Architecture documents listed in §6 |

This document is `Approved` following Project Owner approval on `2026-12-19`. The Documentation / Coding Agent does not approve contents on behalf of the Project Owner.

> `[Verified Fact]` **Revisions reviewed.** The Project Owner approved the Phase 8.7 revisions on `2026-12-29`. Earlier revisions added Run Comparison and corrected folder and count wording. The current revision records the approved matching policy and the accepted `ADR-006` and `ADR-007`. No decision was changed by this review record.

### 1.2 Purpose

`[Verified Fact]` This document is the entry point for MIZAN's Technical Design phase. It translates the established architecture and data architecture into a clear plan for implementation-level technical design without defining the implementation itself.

It is organized around six questions: the purpose of the Technical Design phase, guiding principles, technical design areas, documents that define them, inherited constraints, and unresolved questions.

`[Assumption]` It is intended for the Project Owner, engineers, data specialists, and reviewers who will author or evaluate later technical design documents. It is a navigation and framing document, not an implementation specification.

### 1.3 Path, Scope, and Non-Claims

`[Verified Fact]` [DOCUMENTATION_INDEX.md](../DOCUMENTATION_INDEX.md) §5.B lists the approved ten-folder structure, with Technical Design in `06-technical-design/`. This document and the other technical design documents listed in §3 are under `docs/06-technical-design/`. Earlier revisions referred to a planned `05-technical-design/` directory and a separate `06-reliability-security/` directory; neither directory exists, and those legacy references have been corrected.

`[Open Question]` Path and naming details that remain open are tracked by `OQ-027` (the `assumptions-and-constraints.md` register path). This overview does not rename directories, move files, or resolve `OQ-027`. No new global Open Question identifier is created.

`[Verified Fact]` MIZAN is not implemented. No application code, physical database schema, API contract, CLI command, test suite, or measured result exists. Exact physical tables, DDL, indexes, application structure, matching algorithms, thresholds, and test cases belong in the detailed technical design documents or implementation work. No production-readiness, real-world validation, or performance claim is made; all scenario data and evaluation are synthetic (`PD-08`, `CN-03`, `CN-09`).

---

## 2. Scope and Upstream Constraints

### 2.1 MIZAN Technical Scope

`[Project Decision]` MIZAN is a **Financial Reconciliation & Investigation Engine** for the baseline workflow **Orders → Payments → Gateway Settlements → Bank Transactions**:

- **Boundaries:** Orders ↔ Payments; Payments ↔ Gateway Settlements; Gateway Settlements ↔ Bank Transactions.
- **Users:** Finance Operations is the primary business user; the Data Team is the secondary technical user (`PD-03`, `PD-04`).
- **Scope limits:** Online Card Payments only, `EGP` only, synthetic CSV source exports, and a local developer tool (`PD-06`–`PD-09`, `CN-01`–`CN-04`).
- **Source integrity:** source evidence is read-only; MIZAN does not modify source records, execute refunds, create journal entries, or perform financial adjustments (`PD-11`, `CN-05`, `CN-06`).
- **Matching:** Conservative Matching preserves ambiguity and never confirms an unsupported relationship (`PD-10`, `CN-07`).
- **Architecture:** a Modular Monolith with explicit internal boundaries, not distributed services (`PD-12`).
- **Technology direction:** PostgreSQL is the accepted persistence store (`ADR-006`). Python + Polars is the accepted processing runtime (`ADR-007`); Polars is optional. FastAPI and Typer remain intended stack elements from `PD-13`.

### 2.2 Architecture Decisions to Respect

`[Verified Fact]` `ADR-001`–`ADR-005` are recorded project decisions. `ADR-006` and `ADR-007` are **Accepted** on `2026-12-29`. `ADR-008`–`ADR-010` remain **Proposed**. The overview does not change any status.

| ADR | Decision | Status | Technical Design Consequence |
| :--- | :--- | :--- | :--- |
| `ADR-001` | Modular Monolith | Recorded | One application with internal responsibility boundaries and controlled dependencies. |
| `ADR-002` | Local Developer Tool | Recorded | Local runtime and persistence; no production deployment or SLA design. |
| `ADR-003` | CSV-Based Synthetic Input Boundary | Recorded | CSV ingestion only; no live source connectors. |
| `ADR-004` | Read-Only Source Integrity | Recorded | No write path to source systems and no financial-action capability. |
| `ADR-005` | Conservative Matching | Recorded | Preserve candidate sets, insufficient evidence, and `Ambiguous Candidate` outcomes. |
| `ADR-006` | PostgreSQL as Intended Persistence | **Accepted** (`2026-12-29`) | Database design is still not an approved final schema or migration. |
| `ADR-007` | Python and Polars for Data Processing | **Accepted** (`2026-12-29`) | Polars is optional, not mandatory across all paths. No performance claim is approved. |
| `ADR-008` | Separation of Business and Technical Outcomes | **Proposed** | Financial conditions and technical processing conditions remain separate paths. |
| `ADR-009` | Evidence and Provenance as First-Class Concerns | **Proposed** | Derived records must link to preserved evidence and run context. |
| `ADR-010` | Explicit Run Identity and Controlled Reprocessing | **Proposed** | Runs bind to one snapshot and rule version; prior runs and outcomes are retained. |

`[Verified Fact]` Every technical design area must preserve these inherited boundaries:

- **Source facts versus derived data:** original files, raw records, and supplied values are source evidence; validation results, canonical records, comparison units, outcomes, conditions, and evidence packets are MIZAN-derived and must remain distinguishable.
- **Preservation before validation:** supplied files and extractable records are preserved before validation; invalid or rejected records are never deleted, repaired, or replaced.
- **Separate outcome dimensions:** run status, stage processing outcome, boundary disposition, financial condition, and technical condition must not replace each other.
- **Conservative ambiguity:** `Confirmed Match`, `Ambiguous Candidate`, and `Unmatched / Exception` are distinct dispositions; a candidate set is never a confirmed match.
- **Evidence traceability:** every outcome must be traceable to its comparison unit, preserved evidence, snapshot, run, and rule context; missing evidence must be explicit.
- **Run isolation:** each run binds to one input snapshot and one rule/configuration version; reprocessing creates a new run without overwriting history.

### 2.3 Technical Design Principles

1. **Respect established scope and decisions.** Do not reintroduce excluded channels, currencies, live integrations, or financial actions.
2. **Keep source evidence immutable.** Derived data must never overwrite or alter preserved evidence.
3. **Make traceability structural.** Use explicit references and run context; mark unavailable links rather than fabricating them.
4. **Represent uncertainty explicitly.** Missing values, ambiguity, contradictions, and unresolved conditions stay visible.
5. **Separate financial and technical paths.** Do not convert validation failures or processing conditions into financial discrepancies.
6. **Preserve exact decimal amounts.** Financial values must not use binary floating-point representation; exact precision, scale, and rounding remain review items.
7. **Keep runs reproducible and historical.** Bind inputs and rule versions, retain prior runs, and show reprocessing differences explicitly.
8. **Do not invent rules or claim production readiness.** Label provisional work, use synthetic data, and test invariants rather than unsupported thresholds.

---

## 3. Technical Design Areas and Documents

`[Verified Fact]` The `docs/06-technical-design/` folder currently contains 14 documents: this overview (`technical-design-overview.md`), the 12 primary design documents mapped below, and the supporting Synthetic Data Generator Design (`synthetic-data-generator-design.md`). The Project Owner approved all 14 documents. Thirteen record `Approved` in their own metadata; the twelfth area, Run Comparison, still records `Draft / Pending Review` in `run-comparison-design.md`, whose own text also states that approval has not been granted. That approval-record conflict is preserved, and its proposed entries `Q-1`–`Q-3` remain pending. A single area may share contracts or storage with another, but each area has a primary owner.

| # | Technical Design Area | Primary Responsibility | Current Document | Readiness and Main Dependencies |
| :---: | :--- | :--- | :--- | :--- |
| 1 | **Physical Database Design** | Proposed PostgreSQL structure for source evidence, canonical data, outcomes, evidence, runs, and comparisons | `physical-database-design.md` | Structure designed; final fields, precision, and retention need decisions (`OQ-003`, `OQ-005`, `OQ-025`). Physical structures rest on accepted `ADR-006` and `ADR-007`. Schema and migration design remain separate. |
| 2 | **Data Contracts and Schemas** | Internal contracts for inputs, canonical records, units, outcomes, evidence, and run context | `data-contracts-and-schemas.md` | Structure designed; unit detail and matching policies are approved. Final fields still depend on `OQ-003` source availability, `OQ-005`, `OQ-011` source scope identity, and `OQ-012` future indicators. |
| 3 | **Ingestion and Validation Design** | CSV intake, preservation, extraction, validation, and completeness evidence | `ingestion-and-validation-design.md` | Framework designed; exact rules await `OQ-003`, `OQ-005`; period edges await `OQ-023`. |
| 4 | **Canonical Processing Design** | Source-faithful canonical representation, provenance, lifecycle distinctions, and composition | `canonical-processing-design.md` | Representation designed; eligibility and event scope await `OQ-010`, `OQ-012`, `OQ-015`, `OQ-024`. |
| 5 | **Matching Engine Design** | Rule-governed evidence evaluation, candidate/ambiguity handling, composition, and rule versioning | `matching-engine-design.md` | Structure designed; six matching policy groups and `OQ-003` boundary keys approved; source-contract limitations remain; provisional rules may be labelled (`PR-020`). |
| 6 | **Reconciliation Execution Design** | Boundary orchestration, run context attachment, eligibility handling, and outcome coordination | `reconciliation-execution-design.md` | Orchestration designed; eligibility, period, and grouping are approved. Scope metadata and source fields remain limited by `OQ-003` and `OQ-011`. |
| 7 | **Exception and Investigation Design** | Financial/technical separation, residual visibility, evidence packets, and unresolved markers | `exception-and-investigation-design.md` | Separation and evidence structure designed; classification and retention await `OQ-022`, `OQ-025`. |
| 8 | **Persistence and Run Management Design** | Run identity, snapshot/rule binding, history, and reprocessing | `persistence-and-run-management-design.md` | Run identity and history designed; period and retention await `OQ-023`, `OQ-025`. Comparison behavior is owned by area 12. |
| 9 | **API and CLI Design** | Interaction direction and capability exposure for Finance Operations and Data Team | `api-and-cli-design.md` | Interface-neutral boundaries designed; final surface blocked by `OQ-006`. |
| 10 | **Error Handling and Idempotency Design** | Error taxonomy, failure separation, duplicate handling, and reprocessing inconsistency | `error-handling-and-idempotency-design.md` | Error separation and idempotency intent designed; retry and key mechanisms and interface behavior await `OQ-006` and related decisions. |
| 11 | **Testing Strategy and Technical Verification** | Verification layers, invariant/property testing, synthetic fixtures, and negative safety checks | `testing-strategy-and-technical-verification.md` | Strategy and all 12 domain invariants designed; eligibility, event scope, and period scope are approved. Detailed cases still depend on `OQ-003` source availability, `OQ-005`, and `OQ-022` timing thresholds. |
| 12 | **Run Comparison Design** | Comparison preconditions, stable outcome identity, added/dropped/changed/regrouped semantics, comparison result, and comparison persistence | `run-comparison-design.md` (approved by Project Owner; file metadata reads `Draft / Pending Review`) | Mechanism, identity structure, classification semantics, persistence, and verification scenarios designed. The identity **component list** depends on available `OQ-003` source keys; tolerance is fixed at `0.00 EGP` with a zero-day window; interface surface awaits `OQ-006`. Proposed entries `Q-1`–`Q-3` remain pending. |

`[Verified Fact]` **Synthetic Data Generator Design** ([synthetic-data-generator-design.md](./synthetic-data-generator-design.md)) is a **supporting design document**, not one of the twelve primary technical design areas. It supports testing and synthetic scenario generation by defining controlled synthetic data principles, source generation responsibilities, scenario categories, declared expected outcomes, and reproducibility; its scenario expectations depend on the Open Questions identified in that document, including `OQ-003`, `OQ-004`, and `OQ-005`.

---

## 4. Open Questions and Dependencies

`[Verified Fact]` Existing Open Questions remain open in their source meanings, except for the Project Owner-approved Phase 8.7 decisions: `OQ-003` (policy), `OQ-004` (partially), `OQ-010`, `OQ-011` (policy), `OQ-012`, `OQ-014`, `OQ-023`, and `OQ-024`. Technical design may propose structure or label provisional assumptions, but must not resolve or reinterpret an Open Question.

| Open Question | Effect on Technical Design | What Can Proceed Now |
| :--- | :--- | :--- |
| `OQ-004` | Partially resolved. The six matching policy groups are approved. `OQ-003` boundary keys are approved for policy. Source-contract limitations remain, and the identity component list used by Run Comparison still depends on available source fields. It does **not** block the comparison mechanism, the identity structure, or the classification semantics. | The approved matching policy baseline, rule/version structure, evidence capture, match/candidate separation, provisional rule labeling, and the Run Comparison capability with a declared provisional identity definition ([run-comparison-design.md](./run-comparison-design.md) §3.7). |
| `OQ-006` | Blocks final API/CLI surface, input submission, output presentation, and investigation interaction. | Interface-neutral capabilities and audience-separated boundaries. |
| `OQ-010`, `OQ-024` | Resolved on `2026-12-29`. Approved eligibility and sequence rules are recorded in [conservative-matching-rules.md](../02-domain/conservative-matching-rules.md) §14.3. | Eligibility/provenance representation and run context. |
| `OQ-012` | Resolved for the initial scope on `2026-12-29`. Capture-only payments and settlement lines; refunds, partial captures, chargebacks, and adjustments excluded. | Distinct lifecycle amount/entity representation and separate conditions. |
| `OQ-014` | Resolved for net-payout comparison on `2026-12-29`. Gross-to-net explanation remains deferred. | Keep documented components separate from unexplained residuals; invent no vendor parameters. |
| `OQ-022` | Blocks timing-breach classification; does not define matching criteria. | Record timing observations; keep classification pending. |
| `OQ-023` | Resolved for initial scope on `2026-12-29`. Cross-period matching deferred. | Record supplied period context without inferring cutoff semantics. |
| `OQ-025` | Blocks retained investigation status/notes scope and retention behavior. | Preserve evidence packets, unresolved visibility, and evidence limitations. |
| `OQ-003` | Resolved for policy on `2026-12-29`. Orders↔payments conditional exact key; payments↔settlements line-detail-only key; settlements↔bank deferred. External source-contract changes remain. | Preservation framework, provisional contracts, and structural scenarios. |
| `OQ-005` | Blocks final source structures, validation depth, and synthetic fixture details. | Preservation framework, provisional contracts, and structural scenarios. |

`[Open Question]` Other questions also remain open: `OQ-001` (domain-rule traceability), `OQ-002` (repository tracking), `OQ-015` (additional Orders source), `OQ-016`–`OQ-021` (approval, closure, routing, correction, escalation, and sign-off authorities), `OQ-026` (KPI identifier convention), and `OQ-027` (register path alignment). Design may not invent answers, thresholds, parameters, retention periods, or authorities for them.

---

## 5. Traceability, Governance, and Out of Scope

### 5.1 Traceability

`[Verified Fact]` Technical design follows the documentation chain in [DOCUMENTATION_STANDARDS.md](../DOCUMENTATION_STANDARDS.md) §5.6:

`Business Requirements (BR) → Product Requirements (PR) → Architecture Decisions (ADR) → Technical Design → future tests and verification`

- Existing identifiers (`PD`, `ASM`, `CN`, `BR`, `PR`, `ADR`, `OQ`, and document-local labels) must be preserved.
- Design choices must be distinguishable from established decisions. `ADR-006` and `ADR-007` are **Accepted**. `ADR-008`–`ADR-010` remain **Proposed**.
- `OQ-001` leaves domain-rule traceability convention unresolved; until decided, domain rules are referenced by document section and no new domain prefix is created.
- `BG`/`KPI` labels remain provisional under `OQ-026`.
- No technical design document may change upstream statuses, resolve Open Questions, or silently override a recorded decision.

### 5.2 Out of Scope for This Overview

`[Out of Scope]` This overview does not define final physical schemas, DDL, migrations, Python classes or module wiring, API/CLI contracts, matching algorithms or thresholds, detailed test cases, production deployment, or performance targets. It also does not modify upstream documents, approval statuses, or [DOCUMENTATION_INDEX.md](../DOCUMENTATION_INDEX.md). Detailed boundaries belong in the owning technical design document.

---

## 6. References

Governing:
- [DOCUMENTATION_STANDARDS.md](../DOCUMENTATION_STANDARDS.md)
- [DOCUMENTATION_INDEX.md](../DOCUMENTATION_INDEX.md)
- [physical-database-design.md](./physical-database-design.md)

Business and constraints:
- [business-requirements.md](../01-business/business-requirements.md)
- [assumptions-and-constraints.md](../01-business/assumptions-and-constraints.md)
- [company-profile.md](../01-business/company-profile.md)

Domain and product:
- [reconciliation-domain-model.md](../02-domain/reconciliation-domain-model.md)
- [conservative-matching-rules.md](../02-domain/conservative-matching-rules.md)
- [discrepancy-and-exception-taxonomy.md](../02-domain/discrepancy-and-exception-taxonomy.md)
- [domain-glossary.md](../02-domain/domain-glossary.md)
- [product-requirements.md](../03-product/product-requirements.md)
- [product-scope-and-mvp.md](../03-product/product-scope-and-mvp.md)

Architecture:
- [architecture-overview.md](../04-architecture/architecture-overview.md)
- [system-context-and-boundaries.md](../04-architecture/system-context-and-boundaries.md)
- [architecture-decisions.md](../04-architecture/architecture-decisions.md)
- [component-architecture.md](../04-architecture/component-architecture.md)
- [data-flow-and-processing-architecture.md](../04-architecture/data-flow-and-processing-architecture.md)

Data Architecture:
- [data-architecture-overview.md](../05-data-architecture/data-architecture-overview.md)
- [canonical-data-model.md](../05-data-architecture/canonical-data-model.md)
- [source-data-and-ingestion-model.md](../05-data-architecture/source-data-and-ingestion-model.md)
- [persistence-and-storage-design.md](../05-data-architecture/persistence-and-storage-design.md)
- [data-lineage-and-provenance.md](../05-data-architecture/data-lineage-and-provenance.md)

Technical design peers:
- [run-comparison-design.md](./run-comparison-design.md)
- [persistence-and-run-management-design.md](./persistence-and-run-management-design.md)
- [error-handling-and-idempotency-design.md](./error-handling-and-idempotency-design.md)

`[Verified Fact]` Upstream statuses vary (`Approved`, `Draft`, and `Draft / Pending Review`); this document respects their stated decisions without changing their status.

---

## 7. Change History

| Date | Status | Author | Summary |
| :--- | :--- | :--- | :--- |
| `2026-12-19` | `Draft / Pending Review` | Documentation / Coding Agent | Initial creation of the Technical Design Overview. |
| `2026-12-19` | `Draft / Pending Review` | Documentation / Coding Agent | Condensed and refined for readability: removed repeated background, merged areas/documents into one table, shortened Open Questions and governance, and kept decisions, boundaries, references, and unresolved questions intact. |
| `2026-12-19` | `Draft / Pending Review` | Documentation / Coding Agent | Updated §1.2–§1.3 and §3 to reflect the current 13-document Technical Design set: replaced working filenames with current filenames, marked Synthetic Data Generator Design as a supporting document for testing and scenario generation, and refreshed readiness statements. No decisions, ADR statuses, Open Questions, constraints, or traceability references changed; `OQ-027` remains unresolved. |
| `2026-12-19` | `Approved` | Project Owner | Approved this document on `2026-12-19`. No technical content, decisions, assumptions, or Open Questions changed. |
| `2026-12-19` | `Approved` *(revision pending re-review)* | Documentation / Coding Agent | Consistency remediation after the Cross-Document Consistency Review. Added Run Comparison Design (`run-comparison-design.md`) as design area 12 and updated the document count from 13 to 14; removed the stale `(draft)` label from area 1 and stated the Proposed-ADR dependency for physical structures; corrected the `OQ-004` effect row so it no longer claims the comparison mechanism is blocked; added `data-lineage-and-provenance.md` and peer documents to §6. No decision, ADR status, Open Question, or approval status changed. Project Owner re-review required. |
| `2026-12-22` | `Approved` *(revision pending re-review)* | Documentation / Coding Agent | Documentation reconciliation. Corrected §1.3 to the approved ten-folder structure and removed the claim that legacy `05-technical-design/` or `06-reliability-security/` directories exist. Recorded that all 14 technical design documents are approved, while `run-comparison-design.md` metadata and text still read `Draft / Pending Review` and its proposed entries `Q-1`–`Q-3` remain pending. Corrected §3 supporting-document wording from "eleven" to "twelve". No decision, ADR status, Open Question, identifier, or approval status changed; Project Owner re-review required. |
| `2026-12-29` | `Approved` *(revision pending re-review)* | Documentation / Coding Agent | Recorded that the six Phase 8.7 matching policy groups are approved. Updated matching-related readiness rows and the §4 opening statement: exact source attributes and cross-boundary link keys remain under `OQ-003`; tolerance is fixed at `0.00 EGP` with a zero-day window. No code, schema, migration, or application behavior changed. Project Owner re-review required. |
| `2026-12-29` | `Approved` *(revision pending re-review)* | Documentation / Coding Agent | Recorded the Project Owner-approved Phase 8.7 final policy package: `OQ-003` boundary keys and the `OQ-010`, `OQ-011`, `OQ-012`, `OQ-014`, `OQ-023`, and `OQ-024` decisions. Updated §4 Open Question rows and readiness rows. External source-contract limitations remain. No code, schema, migration, or application behavior changed. Project Owner re-review required. |
| `2026-12-29` | `Approved` | Project Owner | Approved the revised Phase 8.7 document and accepted `ADR-006` and `ADR-007`. Updated the ADR status table and the revision note. `ADR-008` to `ADR-010` remain `Proposed`. |
