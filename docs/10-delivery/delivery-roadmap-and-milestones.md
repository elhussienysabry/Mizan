# MIZAN — Delivery Roadmap and Milestones

## 1. Purpose

This document proposes a delivery sequence from the current documentation state toward implementation. It answers five questions:

- What MIZAN aims to deliver, and what stays out of the delivery.
- Which stages and milestones a delivery must pass.
- Which stage depends on which other stage, and what each milestone must produce.
- Which decisions are gates, and who holds them.
- Which work can start now, and which work must wait.

`[Proposed Decision]` **The sequence is a proposal.** The document is `Approved`, but approval does not convert the proposed order into a committed plan. The stages, milestones, and gates stay a proposal until the Project Owner decides on them separately. No date, duration, effort, capacity, team size, or owner is stated.

## 2. Scope

**In Scope:**

- Delivery objectives and delivery principles.
- Proposed stages, milestones, dependencies, and expected outputs.
- Entry and exit conditions for each stage.
- Decision gates and approval dependencies.
- Work that can proceed without a decision, and work that must wait.
- The difference between documentation completion and application implementation.

**Out of Scope:**

- Delivery dates, sprint lengths, story points, estimates, cost, team capacity, and named owners.
- An approved implementation plan. This document proposes no commitment.
- Matching thresholds, tolerance values, retention periods, retry limits, recovery behaviour, authorization rules, or interface choices. Every one of these stays open.
- New project identifiers, requirements, Project Decisions, or Open Questions.
- Changing any approval state or document status.

## 3. Status

| Attribute | Value |
| :--- | :--- |
| **Document Title** | MIZAN — Delivery Roadmap and Milestones |
| **Document Path** | `docs/10-delivery/delivery-roadmap-and-milestones.md` |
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

`[Verified Fact]` **Labels used here.** This document uses no new identifier. It refers to stages and gates by name only, and cites existing identifiers (`PD-NNN`, `ADR-NNN`, `OQ-NNN`, `BR-NNN`, `PR-NNN`) where they already exist.

## 4. Context

`[Verified Fact]` MIZAN is a documentation-first Financial Reconciliation & Investigation Engine. It is **not implemented**. No application code, schema, interface, test, dataset, or deployment exists.

`[Verified Fact]` The documentation covers the business baseline, the domain, the product scope, the architecture, the data architecture, the technical design, reliability and security, testing design, and the decision record. The delivery work is what comes next.

`[Verified Fact]` **Current approval position, as recorded.** Metadata and workflow approval differ in several folders. Both are stated here and neither is silently reconciled.

| Folder or document | Status recorded in the file | Project Owner approval in the review workflow |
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

`[Verified Fact]` `ADR-006` and `ADR-007` are **Accepted** on `2026-12-29`. Three ADRs remain `Proposed`: `ADR-008` to `ADR-010`. `PD-08` to `PD-12` stay established and binding.

`[Verified Fact]` Open Questions `OQ-001` to `OQ-027` remain open, except for the approved Phase 8.7 decisions recorded in §6.

---

## 5. Main Content

### 5.1 Delivery objectives

| Objective | What good delivery looks like | Source |
| :--- | :--- | :--- |
| **A runnable local tool** | MIZAN runs on one local machine against synthetic CSV inputs (Local Developer Tool, `PD-09`). | `PD-09`, `CN-04` |
| **Four stages and three boundaries** | Orders → Payments → Gateway Settlements → Bank Transactions, with the three adjacent boundaries evaluated. | `PD-05`, `BR-001` |
| **Conservative outcomes** | No confirmation without supporting evidence. Ambiguity is preserved. Unmatched is not loss. | `PD-10`, `BR-013`, `BR-014`, `CN-07` |
| **Traceable evidence** | Every outcome links to source records and run context. Evidence gaps are marked, not filled. | `BR-002`, `BR-017` |
| **Source integrity** | Source records are never changed. No refund, journal entry, or financial adjustment. | `PD-11`, `BR-020`, `CN-05`, `CN-06` |
| **Verification evidence** | The verification cases in `08-testing/` are executed against the tool, with results recorded. | `08-testing/` |
| **A clean handover** | A new developer can start from `10-delivery/` and the linked design documents. | This folder |

### 5.2 Delivery principles

| Principle | Meaning for delivery |
| :--- | :--- |
| **Documentation first, then code** | Code follows the approved design. A design change goes through the documents first. |
| **No invented policy** | A missing rule is not filled by a guess. The work stops at the decision. `PR-020` is the only requirement that permits a declared provisional rule, and it covers the eligibility boundary only. Where it applies, the rule is labelled provisional. It permits nothing elsewhere. |
| **Authorization before code** | Being technically ready does not authorize work. Implementation begins only after the Project Owner's explicit start authorization (Gate 1). |
| **Technology gate before technology use** | `ADR-007` and `ADR-006` are accepted. Code still waits for explicit start authorization. |
| **Structural work can start early** | Structure that no open policy controls does not wait for policy. It still waits for authorization. |
| **One approved document per decision** | Use the approved design documents that cover the decision. All 14 technical design documents are approved; `run-comparison-design.md` still records `Draft / Pending Review` in its metadata, and its proposed entries `Q-1`–`Q-3` remain pending. |
| **Facts stay separated** | Verified fact, Project Decision, Assumption, Proposed Decision, and Open Question keep their labels in code comments, tests, and specification notes as well as in documents. |
| **Evidence over claims** | A result is reported only when a test or a run produced it. No performance or accuracy claim is made without a measurement. |
| **Reversible steps** | Each stage leaves the repository in a state that can be reviewed and corrected without losing earlier work. |

### 5.3 Delivery stages

`[Proposed Decision]` The stages below are a proposed sequence. A stage starts only when two things are true: the Project Owner has authorized implementation (Stage 0), and that stage's own entry condition is met.

`[Verified Fact]` **Three separate states.** They are not interchangeable, and no one of them grants another.

| State | Meaning | Who or what establishes it |
| :--- | :--- | :--- |
| **Technically ready** | The approved design covers a named structural task, and no unresolved policy decision controls it. | The readiness assessment and the design documents |
| **Authorized to start** | Implementation may begin. | The Project Owner only |
| **Technology ready** | The technology a piece of code depends on has been decided. | `ADR-007` for the processing runtime; `ADR-006` for the persistence store |

`[Verified Fact]` A stage can be technically ready and still not authorized. A stage can be authorized and still not technology ready. The two technology decisions are separate gates, and each one applies only to the work that depends on it.

| Stage | Purpose | Entry condition | Exit condition | Main outputs |
| :--- | :--- | :--- | :--- | :--- |
| **Stage 0 — Start authorization** | Record the Project Owner's authorization to start implementation. Technology choices are separate gates and are not settled here. | This roadmap and the readiness assessment are reviewed. | The Project Owner records an explicit start authorization, and the folders to be used are confirmed. | A recorded start authorization. A list of the design documents that may be used. A note of which technology gates are still open. |
| **Stage 1 — Local foundations** | Create the local tool shell and accept synthetic inputs. | Stage 0 exit. `ADR-007` is accepted. | Synthetic CSV inputs in all four categories are accepted, preserved, and referenced. | Local project skeleton, configuration, run context, input acceptance, source preservation, synthetic data generator per its approved design. |
| **Stage 2 — Validation and canonical representation** | Turn preserved inputs into source-faithful canonical records. | Stage 1 exit. | Valid records carry canonical representation, provenance, and explicit invalid or rejected markers. | Validation framework, canonical entities, data contracts, provenance links. |
| **Stage 3 — Persistence structure** | Store source evidence, canonical data, and run context durably. | Stage 2 exit. `ADR-006` is accepted. | Data is stored with run and snapshot binding, and a run can be repeated from stored inputs. | Persistence structure per the approved physical database design, storage access layer, run context records. |
| **Stage 4 — Boundary orchestration and comparison units** | Prepare comparison units and evaluate the three boundaries structurally. | Stage 2 exit. | Each eligible unit receives one boundary disposition: Confirmed Match, Ambiguous Candidate, or Unmatched / Exception. Every outcome records its provenance, and evaluated coverage counts only `engine_evaluated` outcomes (`ADR-011`). | Comparison unit preparation, match group structure, boundary orchestration, matching engine structure with rule-version binding, and outcome provenance. |
| **Stage 5 — Matching rules** | Put real rules into the matching engine. | Stage 4 exit. The six matching policy groups and the `OQ-003` boundary decisions are approved. | Declared rules evaluate evidence, and no rule confirms a match without supporting evidence. | Rule set version one, rule documentation, negative safety tests against false confirmation. |
| **Stage 6 — Exceptions, evidence, and investigation support** | Report financial discrepancies, technical conditions, and evidence side by side. | Stage 4 exit. | Discrepancy, exception, and evidence packets are recorded and separated, and unresolved outcomes stay visible. | Classification per the approved taxonomy, technical exception handling, evidence packets, investigation view data. |
| **Stage 7 — Run management and reprocessing** | Repeat a run and compare outcomes. | Stage 3 and Stage 6 exits. | Run history, reprocessing as a new run, and run comparison follow the approved designs. | Reprocessing flow, and the settled comparison mechanism with a declared provisional identity definition. `run-comparison-design.md` is approved at folder/document level; its metadata still reads `Draft / Pending Review` and its proposed initiation/related entries (`Q-1`–`Q-3`) remain pending. |
| **Stage 8 — Interaction surface** | Let Finance Operations and the Data Team use the tool. | The interaction model decision (`OQ-006`). | The chosen surface submits inputs, starts a run, and presents outcomes with run context and noted limitations. | One decided interface, with the interface-neutral boundaries already designed as the base. |
| **Stage 9 — Verification execution and handover** | Execute the verification design and close the documentation. | Stages 5 to 8 as far as they apply. | Verification cases are executed with recorded results, and the handover set is complete. | Executed verification evidence, a current handover document, an updated documentation index. |

### 5.4 Milestones and expected outputs

| Milestone | Reached when | Expected outputs |
| :--- | :--- | :--- |
| **Milestone A — Implementation authorized** | Stage 0 exits. | A recorded start authorization; a list of the design documents that may be used; the technology gates that remain open. No technology decision is implied. |
| **Milestone B — Inputs accepted and preserved** | Stage 1 exits. `ADR-007` is accepted. | A local tool that reads synthetic CSV files and preserves every supplied record, including invalid ones. |
| **Milestone C — Canonical and stored** | Stages 2 and 3 exit. `ADR-006` is accepted. | Canonical records with provenance, stored with run binding. |
| **Milestone D — Boundaries evaluated structurally** | Stage 4 exits. | Three boundary dispositions recorded per eligible comparison unit, under a placeholder rule set that invents no policy. Each recorded outcome states `engine_evaluated` or `caller_declared`, and declared outcomes are reported apart from evaluated coverage (`ADR-011`). |
| **Milestone E — Matching policy live** | Stage 5 exits. | Declared Conservative Matching rules, with the negative safety tests passing. |
| **Milestone F — Evidence and investigation ready** | Stage 6 exits. | Evidence packets, discrepancy and exception separation, and unresolved visibility. |
| **Milestone G — Repeatable runs** | Stage 7 exits. | Run history, reprocessing, and the settled comparison mechanism; proposed comparison-initiation entries `Q-1`–`Q-3` remain pending. |
| **Milestone H — Usable tool** | Stage 8 exits. | The decided interaction surface works end to end on synthetic data. |
| **Milestone I — Verified and handed over** | Stage 9 exits. | Executed verification results, a current handover, and a documentation index that matches the tree. |

### 5.5 Stage dependencies

`[Verified Fact]` The diagram shows the proposed order only. It grants no approval. The two technology gates are separate: neither one implies the other, and neither one substitutes for authorization.

```mermaid
flowchart TD
    S0["Stage 0<br/>Start authorization"] --> S1["Stage 1<br/>Local foundations"]
    G7["Gate 2<br/>ADR-007 runtime decided"]
    G6["Gate 3<br/>ADR-006 store decided"]
    G7 --> S1
    S1 --> S2["Stage 2<br/>Validation and canonical"]
    S2 --> S3["Stage 3<br/>Persistence structure"]
    G6 --> S3
    S2 --> S4["Stage 4<br/>Boundaries and units"]
    S4 --> S5["Stage 5<br/>Matching rules"]
    S4 --> S6["Stage 6<br/>Evidence and exceptions"]
    S6 --> S7["Stage 7<br/>Runs and reprocessing"]
    S3 --> S7
    S6 --> S9["Stage 9<br/>Verification and handover"]
    S8["Stage 8<br/>Interaction surface"] --> S9
    S5 --> S9
    S7 --> S9
```

| Dependency | Reason |
| :--- | :--- |
| Stage 1 needs Stage 0 | No implementation starts without the Project Owner's authorization. |
| Stage 1 needs `ADR-007` | Accepted. The tool shell and generator use Python + Polars. |
| Stage 2 needs Stage 1 | Canonical records are built from preserved inputs. Stage 2 needs no store decision, because it holds records only in memory. |
| Stage 3 needs Stage 2 | There is nothing to store until canonical records exist. |
| Stage 3 needs the store decision | `ADR-006` accepts PostgreSQL. Schema and migration design remain separate. |
| Stage 4 needs Stage 2 | Comparison units are built from canonical records. |
| Stage 5 needs Stage 4 | Rules act on comparison units inside the matching engine. |
| Stage 5 needs approved policy and available source keys | The policy and boundary keys are approved. Orders↔payments needs `merchant_order_reference`; payments↔settlements needs line detail. Absent source fields limit coverage and are not invented. |
| Stage 6 needs Stage 4 | Outcomes exist only after boundary evaluation. Evidence packets are assembled from those outcomes, so a store is not an entry condition for Stage 6. |
| Stage 7 needs Stage 3 and Stage 6 | Runs and outcomes must exist before they can be compared. |
| Stage 7 needs the comparison-design record confirmed | [run-comparison-design.md](../06-technical-design/run-comparison-design.md) is approved, but its file metadata still reads `Draft / Pending Review` and its proposed entries `Q-1`–`Q-3` remain pending. The approved comparison mechanism may be used with a declared identity definition; proposed automatic initiation and related entries are not settled. |
| Stage 8 needs `OQ-006` | No interaction model is established. |

### 5.6 Decision gates and approval dependencies

| Gate | Decision needed | Held by | Blocks | What can still proceed |
| :--- | :--- | :--- | :--- | :--- |
| **Gate 1 — Implementation entry** | May implementation start? Confirm the folder approvals and resolve the recorded approval-metadata and approval-history conflicts, including `run-comparison-design.md` and the two `08-testing/` entries. | Project Owner | Every stage | Nothing in code. Review and documentation corrections. |
| **Gate 2 — Processing runtime** | `ADR-007` accepted on `2026-12-29`: Python + Polars. | Project Owner | No decision block remains. Start authorization still applies. | Design reading, test design, and structural design work |
| **Gate 3 — Persistence technology** | `ADR-006` accepted on `2026-12-29`: PostgreSQL. | Project Owner | No decision block remains. Schema and migration work still needs separate design and authorization. | Stages 1 and 2, and work that holds records only in memory |
| **Gate 4 — Matching policy** | The six `OQ-004` policy groups, `OQ-003` boundary keys, `OQ-010`, and `OQ-024` are approved on `2026-12-29`. | Project Owner | Complete coverage beyond the supported boundaries | Stage 5 for orders↔payments and line-detail payments↔settlements |
| **Gate 5 — Event scope** | `OQ-012` is approved for the initial capture-only scope on `2026-12-29`. | Project Owner | Refund, partial-capture, chargeback, and adjustment handling | Capture-only evaluation; preserving excluded records |
| **Gate 6 — Settlement parameters** | `OQ-014` is approved for net-payout comparison and `OQ-023` for cross-period deferral. `OQ-022` delay thresholds remain open. | Project Owner | Timing-exception classification | Net-payout comparison after a structured key exists; recording timing observations |
| **Gate 7 — Interaction model** | `OQ-006`: how Finance Operations and the Data Team use MIZAN. | Project Owner | Stage 8 and any user-facing surface | Interface-neutral boundaries and audience-separated capabilities |
| **Gate 8 — Governance questions** | `OQ-016` to `OQ-021`, `OQ-025`: closure authority, cross-team ownership, escalation, sign-off, retention scope. | Project Owner | Automatic closure (excluded in any case), retention behaviour, investigation status scope | Preserving evidence and unresolved visibility |
| **Gate 9 — Comparison pending entries** | `run-comparison-design.md`: `Q-1`–`Q-3` proposed entries and confirmation of its `Draft / Pending Review` metadata/approval-record conflict. | Project Owner | Proposed automatic comparison initiation and related proposed behaviour; a claim that the file's own metadata records approval | The approved comparison mechanism: preconditions, stable identity with a declared provisional definition, four classifications, and persistence |
| **Gate 10 — Verification record state** | Reconcile the `08-testing/` file metadata and approval-history conflicts for `benchmark-design.md` and `test-evidence/README.md`; confirm the complete-folder approval record. | Project Owner | A consistent file-level approval record for those two entries; any claim that tests or benchmarks ran | Verification design and test planning from the approved complete folder; no execution is authorized |

`[Verified Fact]` **Approval dependencies that are already met.** The architecture direction (`PD-12`, `ADR-001`), the initial deployment (`PD-09`), the read-only boundary (`PD-11`), Conservative Matching as the philosophy (`PD-10`), and the input and currency scope (`PD-06`, `PD-07`, `PD-08`) are established Project Decisions. Delivery does not wait for them.

### 5.7 Work that can proceed independently

`[Verified Fact]` The list below follows [risk-assessment.md](../09-decisions/risk-assessment.md) §5.2.

`[Verified Fact]` **These items are technically ready. They are not authorized.** Technical readiness means that the approved design covers the work and no open policy controls it. It does not grant permission to begin. Implementation starts only after Gate 1, and any item that touches a technology also waits for its own technology gate.

| Work | Why it can proceed | Source |
| :--- | :--- | :--- |
| Input acceptance and source preservation | Design approved; no open policy controls preservation. | `BR-002`, `BR-020`, `PR-005`, `PR-008`–`PR-016` |
| Validation framework and structural checks | Rules are structural and policy-free. | `BR-015`, `BR-016` |
| Canonical representation and provenance | Design approved; representation only. | `BR-002`, `BR-023` |
| Data contracts and schemas | Design approved; fields stay source-faithful. | `data-contracts-and-schemas.md` |
| Comparison unit and match group structure | Structure is independent of the matching criteria. | `BR-010`, `BR-023` |
| Boundary orchestration and disposition recording | The three dispositions are established. | `BR-001`, `BR-014` |
| Evidence packets and unresolved visibility | Design approved; retention scope is separate. | `BR-017`, `BR-019` |
| Financial and technical separation | Established principle, restated in the approved design. | `BR-014`, `exception-and-investigation-design.md` |
| Error taxonomy and duplicate handling structure | Structure is designed; policy values are not fixed. | `error-handling-and-idempotency-design.md` |
| Synthetic data generator | Approved supporting design; synthetic data is a Project Decision. | `PD-02`, `PD-08` |

### 5.8 Work that must wait

| Work | Waiting on | Reason |
| :--- | :--- | :--- |
| External source-contract changes | Source-system and bank owners | `merchant_order_reference` is optional; line detail is optional; no structured settlements↔bank key exists. No field may be invented or inferred. |
| Settlements↔bank evaluation | `OQ-003` external dependency | The boundary is deferred until a structured key exists. Free text is not a key. |
| Delay classification | `OQ-022` | The timing threshold is open. Recording the timing is allowed; classifying a breach is not. |
| Gross-to-net explanation | `OQ-014` | Net-payout comparison is approved. Fee rates, VAT, adjustment semantics, cadence, and cutoff rules remain unavailable. |
| Complete gateway and account coverage | `OQ-011` external dependency | Scope metadata must be validated. Gateway identity and settlement payout account are absent from row fields. |
| User-facing surface | `OQ-006` | No interaction model is established. A CLI-only or web-dashboard interface is not assumed. |
| Retention and investigation status scope | `OQ-025` | Retention scope is open. |
| Persistence and processing technology | `ADR-006`, `ADR-007` | Both are `Accepted`. Implementation start authorization is still required. |
| Run identity and controlled reprocessing as an accepted direction | `ADR-010` | `Proposed`. The approved design describes it as proposed direction. |
| Proposed automatic comparison initiation and related entries | Proposed entries `Q-1`–`Q-3` | The comparison design is approved, but these proposed entries remain pending. The settled comparison mechanism may proceed with a declared provisional identity definition. |
| Automatic discrepancy closure, authorization, and approval rules | `OQ-016` to `OQ-021`, and `BR-019` | Closure authority is open, and automatic closure is excluded from the MVP. |

### 5.9 Documentation completion versus implementation

`[Verified Fact]` The two are different states, and delivery must not confuse them.

| Aspect | Documentation | Implementation |
| :--- | :--- | :--- |
| Current state | The folders `01-business/` to `10-delivery/` are populated. | Not started. |
| Evidence of done | A document exists, is reviewed, and is in a recorded state. | Code runs, tests pass, and results are recorded. |
| What approval means | The document is accepted as baseline. It approves no proposed decision inside it. | An accepted feature behaves as the decided rules say. |
| Known gaps | Approval metadata still reads `Draft` or `Draft / Pending Review` in several approved folders; recorded metadata/approval-history conflicts remain for `run-comparison-design.md` and two `08-testing/` entries; proposed ADRs; open questions. | Everything. No code, schema, interface, or test result exists. |
| Next action | The folder is approved. The open decisions are the next thing to settle. | Gate 1 for authorization, then Gate 2 for the runtime and Gate 3 for the store. |

`[Verified Fact]` A completed documentation folder is not an implementation result. Conversely, an implementation result does not prove that a design was approved.

---

## 6. Assumptions and Open Questions

- `[Assumption]` The Project Owner approval state of each folder is taken from the project review record, as reported by the Project Owner. The repository does not hold that record, so this roadmap cannot check it.
- `[Assumption]` The approved design documents remain valid at the time a stage starts. If a design changes, the stage entry condition is rechecked.
- `[Project Decision]` The Project Owner approved the complete Phase 8.7 policy package on `2026-12-29`: `OQ-003` boundary keys, `OQ-010`, `OQ-011`, `OQ-012`, `OQ-014`, `OQ-023`, and `OQ-024`. `OQ-004` is partially resolved. External source-contract limitations remain.
- `[Open Question]` `OQ-006`, `OQ-022`, and `OQ-025` still block a stage or a behaviour listed in §5.6 and §5.8. `OQ-003`, `OQ-011`, `OQ-012`, and `OQ-014` retain external source or coverage limits but not policy approval.
- `[Open Question]` `OQ-016` to `OQ-021` cover closure authority, ownership, escalation, and sign-off. They do not block structural work, but they bound what the tool may present as final.
- `[Open Question]` `OQ-001`, `OQ-002`, `OQ-026`, and `OQ-027` are documentation governance questions. They do not block delivery stages, and they are not resolved here.
- `[Proposed Decision]` The stage order, the milestone set, and the gate list are proposals for the Project Owner to accept, change, or reject.

## 7. References

Approval and decision records:
- [DOCUMENTATION_INDEX.md](../DOCUMENTATION_INDEX.md)
- [DOCUMENTATION_STANDARDS.md](../DOCUMENTATION_STANDARDS.md)
- [architecture-review-record.md](../09-decisions/architecture-review-record.md)
- [requirements-traceability-review.md](../09-decisions/requirements-traceability-review.md)
- [risk-assessment.md](../09-decisions/risk-assessment.md)
- [adr-approval-record.md](../09-decisions/adr-approval-record.md)
- [implementation-readiness-assessment.md](./implementation-readiness-assessment.md)
- [project-handover.md](./project-handover.md)

Baseline and scope:
- [assumptions-and-constraints.md](../01-business/assumptions-and-constraints.md)
- [business-requirements.md](../01-business/business-requirements.md)
- [product-scope-and-mvp.md](../03-product/product-scope-and-mvp.md)
- [product-requirements.md](../03-product/product-requirements.md)

Architecture and design:
- [architecture-decisions.md](../04-architecture/architecture-decisions.md)
- [architecture-overview.md](../04-architecture/architecture-overview.md)
- [technical-design-overview.md](../06-technical-design/technical-design-overview.md)
- [run-comparison-design.md](../06-technical-design/run-comparison-design.md)

Verification:
- [verification-case-catalogue.md](../08-testing/verification-case-catalogue.md)
- [failure-scenario-suite.md](../08-testing/failure-scenario-suite.md)
- [property-based-testing-design.md](../08-testing/property-based-testing-design.md)
- [benchmark-design.md](../08-testing/benchmark-design.md)

## 8. Change History

| Date | Status | Author | Summary |
| :--- | :--- | :--- | :--- |
| `2026-12-21` | `Draft / Pending Review` | Documentation / Coding Agent | Initial creation of the Delivery Roadmap and Milestones. Proposes ten stages, nine milestones, nine decision gates, stage dependencies, work that can proceed, and work that must wait. States the recorded and workflow approval positions as separate facts. States no date, duration, effort, owner, or approved commitment. No identifier, approval state, or other document was changed. |
| `2026-12-21` | `Draft / Pending Review` | Documentation / Coding Agent | Dependency and wording correction. §5.5 now shows one entry dependency for Stage 2 (Stage 1 exit) and one for Stage 6 (Stage 4 exit), in the diagram, the stage table, and the dependency table. The diagram no longer draws Stage 2 from Stage 0 or Stage 6 from Stage 3, because the approved designs state no store dependency for either stage. §5.2 limits the provisional-rule allowance to `PR-020`, which covers the eligibility boundary only. No stage, milestone, gate, Open Question, or approval state changed. |
| `2026-12-21` | `Draft / Pending Review` | Documentation / Coding Agent | Consistency correction. §5.2 adds the authorization and technology-gate principles, and §5.3 defines technically ready, authorized to start, and technology ready as three separate states. Stage 0 is now `Start authorization` and settles no technology choice. Stage 1 requires `ADR-007`, and Stage 3 requires `ADR-006`; the two decisions are independent. Gate 2 is split into Gate 2 (runtime) and Gate 3 (store), and the later gates are renumbered. §5.4, §5.5, §5.7, §5.8, and §5.9 now match that order. No date, owner, estimate, approval, or commitment was added. All Open Questions stay open and `ADR-006` to `ADR-010` stay `Proposed`. |
| `2026-12-21` | `Approved` | Project Owner | Project Owner approval of `10-delivery/` and of this document recorded. `Document Status` changed from `Draft / Pending Review` to `Approved`, and `Approval State` from `Pending Review` to `Approved`. The stage sequence stays a proposal, and no `ADR`, Open Question, or implementation authorization is approved by this act. |
| `2026-12-21` | `Approved` | Documentation / Coding Agent | Documentation state reconciliation after the folder-level reviews. §4 now records the Project Owner folder approval in every row, `08-testing/` as not yet approved as a folder, and `10-delivery/` as approved. §5.9 no longer describes this folder as awaiting review. §1 keeps the proposal label on the sequence. No stage, milestone, gate, `ADR` status, or Open Question changed. |
| `2026-12-22` | `Approved` | Documentation / Coding Agent | Documentation reconciliation. §4 records all ten folders approved, all 14 `06-technical-design/` documents approved with `run-comparison-design.md` metadata preserved, the complete `08-testing/` folder approved with three `Approved` and two `Draft / Pending Review` entries, and approval of `07-reliability-security/` on `2026-12-20`. Updated §5.2, Stage 7, Milestone G, §§5.5, 5.6 (Gates 1, 9, 10), 5.8, and 5.9 so they no longer describe `run-comparison-design.md` or `08-testing/` as awaiting approval and preserve the metadata/approval-history conflicts and pending `Q-1`–`Q-3`. No stage, milestone, gate, `ADR` status, Open Question, or implementation authorization changed; Project Owner re-review of this revised approved document is required. |
| `2026-12-28` | `Approved` | Documentation / Coding Agent | Recorded the `ADR-011` provenance model in the Stage 4 exit condition and in Milestone D. Evaluated coverage now counts only `engine_evaluated` outcomes, and declared outcomes are reported apart. No stage, gate, milestone order, `ADR` status, Open Question, or implementation authorization changed; Project Owner re-review of this revised approved document is required. |
| `2026-12-29` | `Approved` *(revision pending re-review)* | Documentation / Coding Agent | Recorded that the six `OQ-004` matching policy groups are approved and that exact boundary link keys remain under `OQ-003`. Stage 5, the Stage 5 dependency row, Gate 4, §5.8, and §6 now separate the approved policy from the open link-key decision. No stage order, milestone, `ADR` status, or implementation authorization changed; Project Owner re-review is required. |
| `2026-12-29` | `Approved` | Project Owner | Approved the revised Phase 8.7 roadmap and accepted `ADR-006` and `ADR-007`. Technology gates for the store and runtime are settled; implementation start remains unauthorized. |
