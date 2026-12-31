# MIZAN — ADR Approval Record

## 1. Purpose

This record gives one view of the Architecture Decision Records (ADRs) and their approval state. It answers four questions:

- Which decisions exist, and what each one decides in one sentence.
- What status each ADR actually records.
- Whether Project Owner approval is recorded for it.
- What must happen before the decision is treated as settled.

The ADR content stays where it is written: [architecture-decisions.md](../04-architecture/architecture-decisions.md). This record references it and does not repeat it.

## 2. Scope

**In Scope:**

- `ADR-001` to `ADR-013` and their recorded status.
- The relationship between document approval and decision approval.
- The other proposed decisions outside the ADR register, recorded only as a pointer.
- Follow-up needed before each decision is treated as approved.

**Out of Scope:**

- New ADRs, rewritten rationale, or new alternatives.
- Changing any ADR status, title, or content.
- Approval dates and approval evidence that do not exist in the repository.
- Approving a document or a decision. Approval belongs to the Project Owner.

## 3. Status

| Attribute | Value |
| :--- | :--- |
| **Document Title** | MIZAN — ADR Approval Record |
| **Document Path** | `docs/09-decisions/adr-approval-record.md` |
| **Document Status** | `Draft / Pending Review` |
| **Approval State** | Pending Review |
| **Project Phase** | `Documentation and Discovery Phase` (`PD-01`, `CN-11`) |
| **Review Workstream** | Architecture approval review. This is this folder's activity inside the current phase, not a new project phase. |
| **Last Updated** | `2026-12-31` |
| **Authoring Role** | Documentation / Coding Agent (Draft) |
| **Approval Authority** | Project Owner only (Pending Review) |

This document is **not** `Approved`. The Coding / Documentation Agent must not mark it `Approved`, approve an ADR, or record an approval that the Project Owner did not give.

`[Verified Fact]` **This record adds no identifier.** `ADR-NNN` identifiers already exist in [architecture-decisions.md](../04-architecture/architecture-decisions.md). This record cites them and creates none. It also creates no Open Question.

## 4. Context

`[Verified Fact]` Thirteen ADRs exist, `ADR-001` to `ADR-013`. They are held in `04-architecture/architecture-decisions.md`, not in `09-decisions/`. [DOCUMENTATION_STANDARDS.md](../DOCUMENTATION_STANDARDS.md) previously named an `08-decisions/` folder that does not exist; that legacy path reference has been corrected to the approved folder structure (`09-decisions/` for review records, with ADR content still in `04-architecture/architecture-decisions.md`). Moving the ADR records remains a Project Owner decision.

`[Verified Fact]` **Two separate facts about the holding document.** They must not be confused:

| Fact | Position |
| :--- | :--- |
| **Project Owner approval given** | The Project Owner approved `04-architecture/` in the project review workflow. That approval covers the folder that holds these ADRs. |
| **Approval recorded in the file** | The file still states `Document Status` `Draft / Pending Review` and `Approval State` `Pending Review`. No approval date is written in it, and no ADR-level approval entry exists. |

`[Verified Fact]` No file metadata was changed. The folder approval is therefore given but not recorded, and it changed no ADR status. This record keeps the two facts apart throughout, and it never describes the folder as unapproved.

`[Verified Fact]` The status vocabulary in that document has five values: `Proposed`, `Recorded — Established Project Decision`, `Accepted`, `Superseded`, and `Deferred`. `Accepted` is reserved for the Project Owner. `ADR-006`, `ADR-007`, and `ADR-011` now use it.

---

## 5. Main Content

### 5.1 How the Status Was Read

`[Verified Fact]` Each row below was read directly from the **Status** field of the ADR in [architecture-decisions.md](../04-architecture/architecture-decisions.md) §5 on `2026-12-21`. No status was interpreted, upgraded, or changed. The "Project Owner approval recorded" column records only what the repository states. The repository states no approval date and no approval entry for any ADR.

`[Verified Fact]` **Where the status is written.** The status field uses the wording "Recorded — Established Project Decision (`PD-NNN`)" for the five baseline ADRs. That wording means the underlying decision is already in the project baseline. It does not mean the ADR record was approved.

### 5.2 ADR Overview

| ADR | Title | Recorded status | Decision summary | Key affected areas | Dependencies and related Open Questions | Project Owner approval recorded | Required follow-up |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `ADR-001` | Modular Monolith Architecture | Recorded — Established Project Decision (`PD-12`) | One local application with internally separated areas. No distributed services. | Components, dependencies, persistence, processing, deployment | Dependency-direction principles are approved in principle on `2026-12-29` and recorded in [component-architecture.md](../04-architecture/component-architecture.md) §11.3. Detailed mapping of the 16 logical components into Python packages or modules is deferred; no registered Open Question covers it; `OQ-006` | No ADR-level approval entry. See §4. | Package and module mapping remains open. No Open Question identifier is invented for this gap. |
| `ADR-002` | Local Developer Tool Deployment | Recorded — Established Project Decision (`PD-09`) | Local execution and local persistence. No cloud or distributed deployment. | Runtime, persistence, interfaces, packaging | `OQ-006` interaction model; `OQ-005` dataset scope | No ADR-level approval entry. See §4. | Record the approval of the ADR entry; no new decision is required. Separately, add the packaging design. |
| `ADR-003` | CSV-Based Synthetic Input Boundary | Recorded — Established Project Decision (`PD-08`) | Accept synthetic CSV files for four source categories. No direct production connectors. | Ingestion, validation, contracts, generator | `OQ-003`, `OQ-005`, `OQ-011`, `OQ-015` | No ADR-level approval entry. See §4. | Record the approval of the ADR entry; no new decision is required. Separately, confirm the dataset shape. |
| `ADR-004` | Read-Only Source Integrity | Recorded — Established Project Decision (`PD-11`) | Never modify, delete, or correct source records. No refunds, journal entries, or adjustments. | All components, persistence, security, audit | `OQ-016`, `OQ-018` (authority outside MIZAN) | No ADR-level approval entry. See §4. | Record the approval of the ADR entry; no new decision is required. No design change follows. |
| `ADR-005` | Conservative Matching Philosophy | Recorded — Established Project Decision (`PD-10`) | Confirm a relationship only when declared rules and evidence support it. Preserve ambiguity. | Matching engine, outcomes, evidence, run comparison | `OQ-004`, `OQ-010`, `OQ-012`, `OQ-022`, `OQ-023`, `OQ-024` | No ADR-level approval entry. See §4. | Record the approval of the ADR entry; no new decision is required. The operating rules wait on `OQ-004`. |
| `ADR-006` | PostgreSQL as the Intended Persistence Technology | **Accepted** (Project Owner, `2026-12-29`) | Use PostgreSQL as the local persistent store. Tables, indexes, and migrations stay undecided. | Persistence, schema, run history, audit records | `OQ-025`; schema detail deferred | **Yes.** Accepted on `2026-12-29`. | Keep schema and migration design separate. No schema change is authorized. |
| `ADR-007` | Python and Polars for Data Processing | **Accepted** (Project Owner, `2026-12-29`) | Use Python for orchestration and Polars as the tabular processing engine. Polars is optional, not mandatory for every operation. | Ingestion, canonical processing, unit preparation, benchmark | `OQ-005`; processing detail deferred | **Yes.** Accepted on `2026-12-29`. | No performance superiority claim without a benchmark. |
| `ADR-008` | Separation of Business Reconciliation Outcomes and Technical Processing Outcomes | **Proposed** | Report technical processing conditions separately from financial reconciliation outcomes. A failed input is not a discrepancy. | Error handling, execution, exceptions, reporting, audit | `OQ-017`, `OQ-005` | **No.** Proposed; not approved. | Project Owner review. The design already applies the separation as a proposed direction. |
| `ADR-009` | Evidence and Provenance as First-Class Architectural Concerns | **Proposed** | Store evidence and provenance with every outcome: source references, original values, missing evidence, run context. | Evidence management, persistence, lineage, audit, investigation | `OQ-006`, `OQ-025`, `OQ-004` | **No.** Proposed; not approved. | Project Owner review. |
| `ADR-010` | Explicit Run Identity and Controlled Reprocessing | **Proposed** | Give each run a stable identity bound to snapshot and rule version. Preserve history. Reprocessing is a new run. | Run management, persistence, comparison, reliability, audit | `OQ-025`, `OQ-023`, `OQ-022` | **No.** Proposed; not approved. | Project Owner review. |
| `ADR-011` | Boundary Outcome Provenance | **Accepted** (Project Owner, `2026-12-28`) | Every persisting boundary outcome records `disposition_provenance` as `caller_declared` or `engine_evaluated`, with no default. | Boundary outcomes, persistence, run comparison, evidence | `OQ-004`, `OQ-006`, `OQ-025` | **Yes.** Accepted on `2026-12-28`. | No owner decision remains for the decision; implementation follows the approved amendment. |
| `ADR-012` | Technical Processing Path and Run Reference (Phase 8.12) | **Accepted** (Project Owner, `2026-12-31`) | Phase 8.12 is formally approved with the Technical Processing Path scope. Stage outcomes and technical conditions reference `matching_run.matching_run_id`; `reconciliation_run` is only the reference-target token resolving to a `matching_run` row; stage-level conditions stay in `technical_processing_condition` and comparison-scoped conditions stay in `run_comparison_technical_condition`; the exact controlled vocabularies and `STAGE_SCOPE_KINDS` map in physical design §3.2.5 are approved as implemented. | Technical processing tables, run reference, comparison conditions, physical design | `OQ-017`, `OQ-005` | **Yes.** Accepted on `2026-12-31`, including the exact vocabularies and compatibility map. | None. Implement the approved decisions without runtime vocabulary change. |
| `ADR-013` | End-to-End Integration (Phase 8.13) | **Accepted** (Project Owner, `2026-12-31`) | Phase 8.13 is formally approved with the End-to-End Integration scope: matching rule version registration through an application use case; read-only retrieval of a coherent matching run result; integration of the existing workflow; PostgreSQL end-to-end testing with synthetic CSV inputs; and verification of lineage, provenance, partial processing, idempotency, and source-data preservation. Existing persistence is reused. No migration is required. `Q-1`–`Q-3` remain pending. | Application use cases, read-only result retrieval, end-to-end verification | `OQ-006`; `Q-1`, `Q-2`, `Q-3` | **Yes.** Accepted on `2026-12-31` for the Phase 8.13 scope. | None for the approved scope. Do not add a public API, dashboard, automatic stage recording, or comparison-behavior change. |

`[Verified Fact]` `ADR-006`, `ADR-007`, `ADR-011`, `ADR-012`, and `ADR-013` carry the status `Accepted`. `ADR-012` accepts the Phase 8.12 scope, run reference, comparison separation, and exact controlled vocabularies and compatibility map. `ADR-013` accepts the Phase 8.13 End-to-End Integration scope. No ADR carries `Superseded`.

### 5.3 Summary by Status

`[Verified Fact]` The table counts the register as written on `2026-12-21`.

| Category | Count | ADRs |
| :--- | :---: | :--- |
| **Recorded — Established Project Decision** (restates an existing `PD-NNN`) | 5 | `ADR-001`, `ADR-002`, `ADR-003`, `ADR-004`, `ADR-005` |
| **Proposed** | 3 | `ADR-008`, `ADR-009`, `ADR-010` |
| **Accepted** (Project Owner) | 5 | `ADR-006`, `ADR-007`, `ADR-011`, `ADR-012`, `ADR-013` |
| **Superseded** | 0 | — |
| **Deferred** | 0 | — |
| **Total** | 13 | `ADR-001`–`ADR-013` |

**Approved decisions.** `[Verified Fact]` `ADR-006` and `ADR-007` are `Accepted` by the Project Owner on `2026-12-29`. `ADR-011` is `Accepted` on `2026-12-28`. `ADR-012` is formally `Accepted` on `2026-12-31` for Phase 8.12, including its scope, run reference, condition separation, and exact controlled vocabularies and compatibility map. `ADR-013` is formally `Accepted` on `2026-12-31` for Phase 8.13 End-to-End Integration. Five ADR records restate decisions that are already Project Decisions in the baseline: `PD-12`, `PD-09`, `PD-08`, `PD-11`, and `PD-10` (`ADR-001` to `ADR-005`). Those baseline decisions stay binding. The ADR records that restate them have no ADR-level approval entry, and the file metadata still reads `Draft / Pending Review` (§4).

**Proposed decisions.** `[Verified Fact]` Three ADRs are `Proposed`: `ADR-008`, `ADR-009`, and `ADR-010`. None may be presented as approved, and none is approved by documentation work in another folder.

**Superseded decisions.** `[Verified Fact]` None. No ADR and no Project Decision is recorded as superseded. `ASM-003` is the only superseded entry in the central register, and it is an assumption promoted to `PD-06`, not an ADR.

**Project Owner acts still open.** `[Verified Fact]` Two different kinds of act are open, and they must not be mixed:

| ADRs | The underlying decision | What is still open |
| :--- | :--- | :--- |
| `ADR-001` to `ADR-005` | Already made. Each record restates a binding Project Decision (`PD-08` to `PD-12`), and those decisions are not made again. | An approval entry on the ADR record. The `ADR-001` dependency-direction principles are approved in principle in component-architecture §11.3; package mapping is deferred. |
| `ADR-006`, `ADR-007` | Made and accepted on `2026-12-29`. | No owner decision remains. Schema and migration design remain separate. |
| `ADR-011`, `ADR-012`, `ADR-013` | Made and accepted on `2026-12-28` and `2026-12-31`. | No owner decision remains for these records. `Q-1`, `Q-2`, and `Q-3` remain pending and are not resolved by `ADR-013`. |
| `ADR-008` to `ADR-010` | Not made. These are proposals. | An explicit Project Owner decision on each one. |

`[Verified Fact]` `ADR-006` and `ADR-007` are recorded as `Accepted` on `2026-12-29`. The folder approval in §4 did not create that status. The explicit Project Owner decisions did. `ADR-008` to `ADR-010` remain `Proposed`.

`[Verified Fact]` The `Accepted` status of `ADR-006` and `ADR-007` settles the persistence and processing technology choices. The `Proposed` status of `ADR-008`, `ADR-009`, and `ADR-010` still matters because approved technical design documents build on them as proposed direction.

### 5.4 Proposed Decisions Outside the ADR Register

`[Verified Fact]` Other `[Proposed Decision]` entries exist outside [architecture-decisions.md](../04-architecture/architecture-decisions.md). They are not ADRs. This record points to them and does not list or assess them:

| Location | What is proposed there | Recorded position |
| :--- | :--- | :--- |
| [run-comparison-design.md](../06-technical-design/run-comparison-design.md) §3.5, §3.9 | Entries labelled `Q-1`, `Q-2`, and `Q-3`, including automatic comparison initiation | Proposed; `Q-1`, `Q-2`, and `Q-3` remain pending, including after Phase 8.13. All 14 technical design documents are approved, while this file's metadata remains `Draft / Pending Review`; the proposed entries remain pending |
| [reliability-and-recovery-design.md](../07-reliability-security/reliability-and-recovery-design.md) | Idempotency, retry, resume, interrupted-run detection, and recovery boundaries | `[Proposed Decision]` entries remain proposed |
| [audit-and-operational-traceability-design.md](../07-reliability-security/audit-and-operational-traceability-design.md) | Audit record treatment and audit-write failure behaviour | `[Proposed Decision]` entries remain proposed |
| [security-design.md](../07-reliability-security/security-design.md) | Threat boundary, protection scope, access control absence | `[Proposed Decision]` entries remain proposed |
| `08-testing/` documents | Test-side treatment of limits and non-claims. The Project Owner approved the complete folder; its file metadata records three `Approved` entries and two `Draft / Pending Review` entries (`benchmark-design.md`, `test-evidence/README.md`). Approval-history records conflict for the two: `benchmark-design.md` carries `Approved` / Project Owner rows while `test-evidence/README.md` states those approval rows were withdrawn because approval had not been granted. | Complete folder approved; metadata and approval-history conflicts preserved. The `[Proposed Decision]` entries inside remain proposed |

`[Verified Fact]` The approval entries recorded on `2026-12-20` in the `07-` documents each state that they approve no `[Proposed Decision]` inside them. The `08-testing/` folder was approved as a complete folder; its files carry conflicting approval records (see §5.4 and [architecture-review-record.md](./architecture-review-record.md) §5.2), and no entry approves a `[Proposed Decision]`. This table confirms one rule: whatever a folder's state, a `[Proposed Decision]` inside a document stays proposed.

### 5.5 What Document Approval Does and Does Not Approve

`[Verified Fact]` A document `Approved` by the Project Owner is an accepted baseline document. It does not turn a `[Proposed Decision]` inside it into an approved decision. It does not change an ADR status. It does not resolve an Open Question. [DOCUMENTATION_INDEX.md](../DOCUMENTATION_INDEX.md) §5.C.4 states the same rule.

`[Verified Fact]` Applied here: the Project Owner approved `04-architecture/` in the project review workflow, and that folder includes [architecture-decisions.md](../04-architecture/architecture-decisions.md). The approval made no ADR `Accepted`, changed no ADR status, and is not recorded in the file metadata. It did not by itself approve `ADR-006` or `ADR-007`; those were accepted by explicit Project Owner decisions on `2026-12-29`. `ADR-008` to `ADR-010` still need explicit decisions.

`[Verified Fact]` **The rule runs both ways.** Folder approval does not approve a proposed ADR inside the folder, and an `Approved` marking inside a file does not by itself establish folder approval. The `08-testing/` records illustrate the second direction: the folder was approved as a complete folder, while `benchmark-design.md` and `test-evidence/README.md` still read `Draft / Pending Review` and carry conflicting approval-history records (§5.4, [architecture-review-record.md](./architecture-review-record.md) §5.2). Neither the folder approval nor the file rows settle a proposed decision.

`[Verified Fact]` A proposed decision stays `Proposed` until the Project Owner explicitly approves it. The `ADR-006` and `ADR-007` approvals are recorded in this record and in [architecture-decisions.md](../04-architecture/architecture-decisions.md). `ADR-008` to `ADR-010` have no approval.

### 5.6 Project Decisions, ADR Records, and Approval

`[Verified Fact]` Four different things are often confused. They are separated here.

| Item | What it is | Current position | Needs a new Project Owner decision? |
| :--- | :--- | :--- | :--- |
| **Project Decision** `PD-08`, `PD-09`, `PD-10`, `PD-11`, `PD-12` | A binding decision already in the project baseline ([assumptions-and-constraints.md](../01-business/assumptions-and-constraints.md) §6). | In force. | **No.** These are established baseline decisions and are not re-decided. |
| **ADR record** `ADR-001` to `ADR-005` | The record that documents each established decision and its consequences. | Status `Recorded — Established Project Decision`. No ADR-level approval entry. | **No** decision is needed on the underlying choice. An approval entry on the record is still open. The `ADR-001` dependency-direction principles are approved in principle, and package mapping is deferred. |
| **Document approval** of `04-architecture/architecture-decisions.md` | Approval of the document that holds the ADR records. | Project Owner approved `04-architecture/` in the project review workflow; the file metadata still reads `Draft / Pending Review` and has no approval date (§4). | **No re-review of the folder is implied.** Recording the approval, and any correction of stale statements inside the file, remain open. |
| **Proposed ADR** `ADR-008` to `ADR-010` | A new proposal, not yet a decision. | Status `Proposed`. | **Yes.** Each one needs an explicit Project Owner decision. |

`[Verified Fact]` The five established decisions therefore do not need to be decided again, and their ADR records do not need to be re-argued. What remains open is narrower: a recorded approval entry for the `ADR-001` to `ADR-005` records, the deferred package and module mapping under `ADR-001` (dependency-direction principles are approved in principle in component-architecture §11.3), the recording of the folder approval in the metadata, and a decision on each of `ADR-008` to `ADR-010`. `ADR-006` and `ADR-007` are settled.

`[Verified Fact]` This section changes no ADR status and creates no identifier.

---

## 6. Assumptions and Open Questions

- `[Assumption]` "Recorded — Established Project Decision" means the underlying `PD-NNN` is in force. This record does not treat the ADR record as approved because of that wording.
- `[Assumption]` The absence of an approval entry in the repository means no approval was recorded. It does not prove that no approval was given outside the repository.
- `[Open Question][OQ-001]` The domain identifier convention remains open. It affects how an ADR would cite a domain rule.
- `[Open Question][OQ-004]` Matching rules remain open. `ADR-005` sets the philosophy, not the criteria.
- `[Open Question][OQ-006]` The interaction surface remains open. It affects `ADR-001`, `ADR-002`, `ADR-009`, and the interface design.
- `[Open Question][OQ-025]` Investigation retention remains open. It affects `ADR-006`, `ADR-009`, and `ADR-010`.
- `[Verified Fact]` No ADR status was changed, and no Open Question was resolved, by this record.

## 7. References

Decisions:
- [architecture-decisions.md](../04-architecture/architecture-decisions.md)
- [assumptions-and-constraints.md](../01-business/assumptions-and-constraints.md) (§6 Project Decisions, §7 Assumptions)

Design documents that apply a proposed decision:
- [physical-database-design.md](../06-technical-design/physical-database-design.md)
- [run-comparison-design.md](../06-technical-design/run-comparison-design.md)
- [error-handling-and-idempotency-design.md](../06-technical-design/error-handling-and-idempotency-design.md)
- [reliability-and-recovery-design.md](../07-reliability-security/reliability-and-recovery-design.md)
- [audit-and-operational-traceability-design.md](../07-reliability-security/audit-and-operational-traceability-design.md)
- [security-design.md](../07-reliability-security/security-design.md)

Governance and peers:
- [DOCUMENTATION_INDEX.md](../DOCUMENTATION_INDEX.md)
- [DOCUMENTATION_STANDARDS.md](../DOCUMENTATION_STANDARDS.md)
- [architecture-review-record.md](./architecture-review-record.md)
- [requirements-traceability-review.md](./requirements-traceability-review.md)
- [risk-assessment.md](./risk-assessment.md)

## 8. Change History

| Date | Status | Author | Summary |
| :--- | :--- | :--- | :--- |
| `2026-12-21` | `Draft / Pending Review` | Documentation / Coding Agent | Initial creation of the ADR Approval Record. Lists `ADR-001`–`ADR-010` with the status read from the ADR register, a one-sentence decision summary, key affected areas, related Open Questions, the recorded approval position, and required follow-up. Records 5 baseline ADR records, 5 proposed ADRs, 0 accepted, 0 superseded, and no recorded Project Owner approval for any ADR. States that document approval does not approve a proposed ADR. No ADR, identifier, Open Question, or other document was changed. No document is approved. |
| `2026-12-21` | `Draft / Pending Review` | Documentation / Coding Agent | Final review correction. §4 now separates the Project Owner approval of `04-architecture/` given in the project review workflow from the approval recorded in the file metadata, which still reads `Draft / Pending Review` and has no approval date. No metadata was changed, and the folder is not described as unapproved. Status-by-status summary, §5.3, and §5.5 follow that split. The `ADR-001` row keeps the module boundary and dependency-direction gap visible, requires Project Owner review, and invents no Open Question identifier. Replaces the phase label `Architecture Approval` with `Documentation and Discovery Phase` plus a review workstream row. No ADR status, identifier, Open Question, or other document changed. |
| `2026-12-21` | `Draft / Pending Review` | Documentation / Coding Agent | Consistency correction. §5.4 now records the actual state of `08-testing/`: five entries marked `Approved` with a Project Owner approval entry dated `2026-12-21`, while the proposed decisions inside them stay proposed and the source of the evidence is named. Adds §5.6, which separates the established Project Decisions `PD-08` to `PD-12`, their `ADR-001` to `ADR-005` records, the document approval of the ADR file, and the five `Proposed` ADRs that still need a decision. States that the five established decisions are not decided again. No ADR status, identifier, Open Question, or other document changed. **Superseded by the entry below:** folder approval for `08-testing/` is not established, so this row no longer states it as approved. |
| `2026-12-21` | `Draft / Pending Review` | Documentation / Coding Agent | Correction of the `08-testing/` approval claim and of the ADR-level approval wording. §5.1 note still reads status from the files. §5.3 replaces "all ten ADR records need a Project Owner act" with two groups: `ADR-001` to `ADR-005` restate binding Project Decisions `PD-08` to `PD-12` that are not decided again, and `ADR-006` to `ADR-010` each need an explicit decision. §5.4 records `08-testing/` as `Approved` in metadata only, with folder approval not established. §5.5 adds that the rule runs both ways. §5.6 is unchanged. No ADR status, approval metadata, identifier, or Open Question changed. |
| `2026-12-22` | `Draft / Pending Review` | Documentation / Coding Agent | Documentation reconciliation. Updated §4 and §5.4–§5.5 to record the Project Owner's approval of all ten folders, all 14 `06-technical-design/` documents, and the complete `08-testing/` folder, while preserving the conflicting file metadata and approval-history records for `run-comparison-design.md`, `benchmark-design.md`, and `test-evidence/README.md`. Corrected the `07-reliability-security/` approval date to `2026-12-20`. Noted correction of the legacy `08-decisions/` path reference in `DOCUMENTATION_STANDARDS.md`. All ADR statuses, `Proposed` entries (`ADR-006`–`ADR-010`, `Q-1`–`Q-3`), identifiers, and Open Questions remain unchanged. |
| `2026-12-29` | `Draft / Pending Review` | Project Owner | Accepted `ADR-006` (PostgreSQL) and `ADR-007` (Python + Polars) on `2026-12-29`. Updated the ADR overview, status counts, and open-act sections. `ADR-008` to `ADR-010` remain `Proposed`. No schema, migration, or performance claim is authorized. |
| `2026-12-29` | `Draft / Pending Review` | Documentation / Coding Agent | Phase 8.8 consistency sweep. Active `ADR-001` gap references now point to component-architecture §11.3, where the gap is registered. No ADR status, Open Question identifier, or approval changed. |
| `2026-12-29` | `Draft / Pending Review` | Documentation / Coding Agent | Recorded the Project Owner decision on `2026-12-29`: `ADR-001` dependency-direction principles are approved in principle in component-architecture §11.3; detailed package/module mapping is deferred. The `ADR-006` and `ADR-007` statuses, `ADR-008`–`ADR-010` proposals, and all Open Questions are unchanged. |
| `2026-12-31` | `Draft / Pending Review` | Documentation / Coding Agent | Added `ADR-011` and `ADR-012` overview rows and updated counts to twelve ADRs with four `Accepted`. `ADR-012` records the Phase 8.12 scope, `matching_run_id` run reference, and separation of stage-level and comparison-scoped conditions; its exact vocabulary tokens remain proposed for approval. `ADR-008`–`ADR-010` remain `Proposed`; no Open Question changed. |
| `2026-12-31` | `Draft / Pending Review` | Project Owner | Formal approval of `ADR-012`: Phase 8.12 scope, `matching_run_id` reference to the existing `matching_run`, `reconciliation_run` as reference-target token only, separation of stage-level `technical_processing_condition` and comparison-scoped `run_comparison_technical_condition`, and the exact controlled vocabularies and `STAGE_SCOPE_KINDS` compatibility map in physical design §3.2.5. No other ADR status or Open Question changed. |
| `2026-12-31` | `Draft / Pending Review` | Documentation / Coding Agent | Added the `ADR-013` overview row and updated counts to thirteen ADRs with five `Accepted`. `ADR-013` records the Phase 8.13 End-to-End Integration scope. `ADR-008`–`ADR-010` remain `Proposed`. `Q-1`–`Q-3` remain pending. No Open Question changed. |
| `2026-12-31` | `Draft / Pending Review` | Project Owner | Formal approval of `ADR-013`: Phase 8.13 End-to-End Integration scope, including rule-version registration, read-only result retrieval, workflow integration, PostgreSQL end-to-end verification, and preservation checks. No other ADR status, `Q-1`–`Q-3` entry, or Open Question changed. |
