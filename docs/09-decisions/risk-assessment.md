# MIZAN — Risk Assessment

## 1. Purpose

This document identifies and evaluates the risks that could affect MIZAN's correctness, delivery, maintainability, or intended use. It answers four questions:

- Which risks are material enough to need a recorded entry.
- What already reduces each risk, and what remains exposed.
- Which risks come from a decision that is still open.
- What the next action on each risk would be.

This is a risk register, not a risk response plan. It records exposure and recommends action. It does not assign work or approve a mitigation.

## 2. Scope

**In Scope:**

- Risks supported by the documents in `01-business/` to `08-testing/`.
- Correctness and financial-interpretation risks.
- Source evidence and data integrity risks.
- Failure handling, recovery, audit, and security limits.
- Delivery risks from open decisions and unresolved design detail.
- The limits of synthetic-data evaluation.

**Out of Scope:**

- Numerical probability, financial loss amounts, and return-on-investment estimates. No source supports them.
- Real-world security, legal, or regulatory assessment.
- New controls or new infrastructure. A recommendation may name an existing control, but this document adds none.
- Risk of any real company. Northstar Commerce is fictional (`PD-02`, `ASM-002`).
- Resolving an Open Question.

## 3. Status

| Attribute | Value |
| :--- | :--- |
| **Document Title** | MIZAN — Risk Assessment |
| **Document Path** | `docs/09-decisions/risk-assessment.md` |
| **Document Status** | `Draft / Pending Review` |
| **Approval State** | Pending Review |
| **Project Phase** | `Documentation and Discovery Phase` (`PD-01`, `CN-11`) |
| **Review Workstream** | Architecture approval review. This is this folder's activity inside the current phase, not a new project phase. |
| **Last Updated** | `2026-12-29` |
| **Authoring Role** | Documentation / Coding Agent (Draft) |
| **Approval Authority** | Project Owner only (Pending Review) |

This document is **not** `Approved`. The Coding / Documentation Agent must not mark it `Approved` or approve its contents for the Project Owner.

`[Verified Fact]` **Labels used here.** `RISK-NN` is a document-local risk label. It is not a project identifier, and no other document may cite it as one.

## 4. Context and Rating Rules

`[Verified Fact]` MIZAN is a local reconciliation and investigation tool. It reads synthetic CSV exports, compares records across three boundaries, and reports outcomes with evidence. It never modifies source records and takes no financial action (`PD-11`, `CN-05`, `CN-06`). It is not implemented.

`[Verified Fact]` **Rating rules used in this register:**

| Field | Allowed values | Rule |
| :--- | :--- | :--- |
| **Likelihood** | High / Medium / Low / Not Assessed | Claimed only where an existing document supports the judgement. Otherwise `Not Assessed`. No probability and no frequency is invented. |
| **Impact** | High / Medium / Low | Judged from the consequence the source documents describe. No monetary value is stated. |
| **Remaining exposure** | Text | States what is still open after the existing controls. A control is named only if an existing document defines it. |

`[Verified Fact]` **Two kinds of entry.** An *existing limitation* is a limit the current design states and accepts, for example the absence of automatic recovery. A *hypothetical future risk* is a risk that exists only if an assumption fails or scope changes, for example real customer data entering the tool. Each entry states which kind it is.

---

## 5. Main Content

### 5.1 How to Read the Register

`[Verified Fact]` The register is deliberately short. A risk is included only when a source document describes the condition and the consequence, or when a measured gap in this folder creates it. Minor possibilities that no source supports are left out.

`[Verified Fact]` **No risk below was assessed as resolved.** The controls listed are design statements, not verified behaviour. No test, benchmark, or review has executed them.

### 5.2 Structural Work Versus Policy Decisions

`[Verified Fact]` An open policy question does not stop all implementation. Three kinds of work must stay apart, in this register and in delivery planning:

| Kind of work | Status now | What it may rely on | Examples |
| :--- | :--- | :--- | :--- |
| **Structural implementation** | Can proceed. | Approved project decisions `PD-06`–`PD-13`, the approved technical design documents, and the data architecture. | Input preservation, exact decimal handling, canonical records, boundary evaluation, run identity, insert-once records, evidence packets, failure reporting. |
| **Policy-dependent behaviour** | Stays provisional or deferred. | A labelled provisional rule (`PR-020`), and nothing more. | Which candidates form a match, the eligibility milestone, event scope, delay-breach classification, period cutoff. |
| **Work that needs a Project Owner decision first** | Cannot start. | A recorded Project Owner decision. | The interaction surface (`OQ-006`), repeated-request behaviour, retry and resume semantics, audit-write ordering. `ADR-006` and `ADR-007` are accepted. |

`[Verified Fact]` **All 14 technical design documents are approved; file metadata differs for one.** The Project Owner approved all 14 documents in `06-technical-design/`. Thirteen record `Document Status` `Approved`; [run-comparison-design.md](../06-technical-design/run-comparison-design.md) still records `Draft / Pending Review` and states in its own text that approval has not been granted. That approval-record conflict is preserved, and its proposed entries `Q-1`–`Q-3` remain pending. Structural work may rely on the approved design documents, but the metadata conflict does not authorise treating those proposed entries as settled or comparison initiation as decided.

`[Verified Fact]` The register below names which risks can be reduced by structural work and which wait on a decision. This table resolves no Open Question and invents no provisional business rule.

### 5.3 Risk Register

#### `RISK-01` A record is confirmed as matched when the evidence does not support it

| Field | Content |
| :--- | :--- |
| **Kind** | Existing limitation, controlled by design. |
| **Cause or condition** | Source records use different identifiers, timestamps, and granularities (`ASM-013`). Equal or nearby amounts and dates can look like evidence. |
| **Potential impact** | A real discrepancy is hidden behind a false confirmation. Finance Operations trusts a wrong outcome. In financial reconciliation, this is the most serious failure a tool can make. |
| **Likelihood** | `Not Assessed`. No failure rate is measured or claimed. |
| **Impact** | High. |
| **Existing controls** | Conservative Matching (`PD-10`, `CN-07`, `ADR-005`); no confirmation from amount or date alone (`PR-029`); ambiguous candidates preserved (`PR-031`, `PR-032`); invariant 8; property checks; cases `VC-15`–`VC-19`. |
| **Remaining exposure** | The matching rules and ambiguity criteria are approved. Source coverage limits remain (`OQ-003`). Controls are stated, not verified. No test has run. |
| **Next action** | Implement and verify the approved no-false-confirmation properties within the supported boundaries. |
| **Related** | `OQ-004`, `ADR-005`, `PR-029` |

#### `RISK-02` Too few records are confirmed, so investigation effort rises

| Field | Content |
| :--- | :--- |
| **Kind** | Existing limitation, accepted by design. |
| **Cause or condition** | Conservative Matching preserves ambiguity instead of choosing a candidate (`CN-07`). Missing evidence keeps a unit unresolved. |
| **Potential impact** | A lower confirmed-match rate is expected and may be correct behaviour. The cost is manual work for Finance Operations, and a possible perception that the tool does little. |
| **Likelihood** | `Not Assessed`. No match rate is measured or claimed. |
| **Impact** | Medium. It affects effort, not financial correctness. |
| **Existing controls** | Explicit `Ambiguous Candidate` and `Unmatched / Exception` outcomes; candidate sets preserved; evidence packets carry missing-evidence markers (`PR-050`). |
| **Remaining exposure** | No target rate exists, so "too few" cannot be judged today. `KPI-002` and `KPI-008` are provisional (`OQ-026`). |
| **Next action** | Set scenario parameters and KPI targets (`OQ-013`) before any rate is interpreted. |
| **Related** | `OQ-004`, `OQ-013`, `KPI-002` |

#### `RISK-03` An incomplete or malformed source export is treated as a complete input

| Field | Content |
| :--- | :--- |
| **Kind** | Existing limitation, partly controlled. |
| **Cause or condition** | A file can be truncated, empty, or structurally inconsistent. Cross-period matching and in-flight treatment are deferred (`OQ-023`). |
| **Potential impact** | Coverage claims become wrong. Missing records look like unmatched financial items, which is a financial conclusion from a data defect. |
| **Likelihood** | `Not Assessed`. |
| **Impact** | High. It can produce a misleading financial picture and false exceptions. |
| **Existing controls** | File-level failure with zero records instead of silent tolerance (`PR-044`, [security-design.md](../07-reliability-security/security-design.md) §5.3 rule 4); preservation before validation; technical conditions kept apart from financial dispositions ([reconciliation-execution-design.md](../06-technical-design/reconciliation-execution-design.md)); completeness check (`PR-007`). |
| **Remaining exposure** | No sign-off role exists (`OQ-021`). No cutoff rule exists; cross-period matching is deferred (`OQ-023`). A subtle structural defect inside a well-formed file is not covered. |
| **Next action** | Decide `OQ-021`. Keep the approved `OQ-023` deferral. Verify the file-level failure case `VC-02` and the input-file failure scenarios `FS-01`–`FS-05`. |
| **Related** | `OQ-021`, `OQ-023`, `PR-007` |

#### `RISK-04` The available evidence cannot decide a case

| Field | Content |
| :--- | :--- |
| **Kind** | Existing limitation, uncovered by design. |
| **Cause or condition** | Bank narratives may be missing or truncated; cross-system identifiers may not exist (`ASM-013`). |
| **Potential impact** | Cases stay unresolved. A user may read an unresolved case as a loss or a fraud, which no document supports. |
| **Likelihood** | `Not Assessed`. |
| **Impact** | Medium. |
| **Existing controls** | Limited evidence is treated as limited, not as proof (`PR-026`, `PR-025`); unmatched outcomes carry a reason or an unresolved marker (`PR-028`); invariant 7 and invariant 10 checks. |
| **Remaining exposure** | The tool cannot invent evidence, so unresolved cases remain. Investigation context retention is open (`OQ-025`). |
| **Next action** | Decide `OQ-025` so unresolved cases stay reviewable across runs. |
| **Related** | `OQ-025`, `PR-026`, `PR-028` |

#### `RISK-05` Implementation starts before the matching and policy rules are decided

| Field | Content |
| :--- | :--- |
| **Kind** | Delivery risk, present today. |
| **Cause or condition** | The matching policy decisions `OQ-003`, `OQ-004`, `OQ-010`, `OQ-012`, `OQ-014`, `OQ-023`, and `OQ-024` are approved for policy. `OQ-022` remains open. Source-contract limitations remain. |
| **Potential impact** | Rules get written into code by default. A later decision then requires rework, or the code becomes the real policy without approval. |
| **Likelihood** | High for the condition, because the questions are open in every source document today. |
| **Impact** | High. It affects correctness and governance. |
| **Existing controls** | Provisional rules must be labelled (`PR-020`); rule versions bind to a run (`PR-056`); rule-dependent verification stays provisional; design separates structure from policy. |
| **Remaining exposure** | No mechanism prevents a provisional rule from being treated as final. Only review catches it. |
| **Next action** | Start the structural work now (§5.2). Decide the six questions before rule behaviour is implemented, or record the provisional rule and its version explicitly. |
| **Related** | `OQ-004`, `OQ-010`, `OQ-012`, `OQ-022`, `OQ-023`, `OQ-024`, `PR-020` |

#### `RISK-06` A repeated or interrupted operation creates conflicting derived state

| Field | Content |
| :--- | :--- |
| **Kind** | Existing limitation. |
| **Cause or condition** | Idempotency is an intended principle, not an approved mechanism. Request identity, duplicate handling, uniqueness enforcement, and concurrency are unresolved ([error-handling-and-idempotency-design.md](../06-technical-design/error-handling-and-idempotency-design.md) §5; [reliability-and-recovery-design.md](../07-reliability-security/reliability-and-recovery-design.md) §5.2). |
| **Potential impact** | Two runs that look alike, or a run that looks complete but is not, can mislead a reviewer. Duplicate comparisons can double-count a finding. |
| **Likelihood** | `Not Assessed`. |
| **Impact** | Medium. |
| **Existing controls** | Preserved evidence is insert-once; snapshot membership is fixed; each execution has its own run identity; derived records are insert-once per run; a refused comparison is a recorded result, not "no differences". |
| **Remaining exposure** | The duplicate-protection mechanism does not exist yet. Concurrency behaviour is undefined. |
| **Next action** | Decide `OQ-006` and record the repeated-request behaviour; verify `VC-32`–`VC-37` and the idempotency properties. |
| **Related** | `OQ-001`, `OQ-006`, `PR-056`, `PR-058` |

#### `RISK-07` A failure leaves a run in an unknown state and nobody notices

| Field | Content |
| :--- | :--- |
| **Kind** | Existing limitation, accepted by design. |
| **Cause or condition** | Retry, resume, and recovery are non-automatic. Interrupted-run detection is manual, with no startup check, watchdog, or lease ([reliability-and-recovery-design.md](../07-reliability-security/reliability-and-recovery-design.md) §5.3, §5.9). |
| **Potential impact** | A non-terminal run can be read as a finished one. A partial result can be treated as complete. Recovery does not re-execute, so the gap stays until a new run is declared. |
| **Likelihood** | `Not Assessed`. |
| **Impact** | Medium. |
| **Existing controls** | Non-terminal is a separate run state, not a result; partial records are preserved with explicit limitations; no automatic business-logic re-execution; the interface must state what failed and what was not produced (`PR-044`). |
| **Remaining exposure** | Detection depends on a person inspecting run records. No monitoring exists, and none is proposed. |
| **Next action** | Decide whether a detection mechanism is required, then verify the persistence and run-management cases `VC-32`–`VC-37` and the failure scenarios in [failure-scenario-suite.md](../08-testing/failure-scenario-suite.md). |
| **Related** | `OQ-006`, `PR-062`, `PR-044` |

#### `RISK-08` An action is not audited when the audit store is unavailable

| Field | Content |
| :--- | :--- |
| **Kind** | Existing limitation, accepted by design. |
| **Cause or condition** | An unavailable audit store cannot record its own failure. Audit-write ordering, retention duration, access-audit scope, and actor identity are unresolved ([audit-and-operational-traceability-design.md](../07-reliability-security/audit-and-operational-traceability-design.md) §5.8, §5.9). |
| **Potential impact** | The trail has a gap at that point. Someone may later assume every action is audited. |
| **Likelihood** | `Not Assessed`. |
| **Impact** | Medium. |
| **Existing controls** | The gap is stated rather than filled; diagnostic feedback is separated from a durable record; the failure is reported as an unrecorded action; audit records carry references, not financial interpretation. |
| **Remaining exposure** | Whether a failed audit write blocks the action is undecided. The actor identity cannot be verified, because no access control exists. |
| **Next action** | Decide audit-write ordering and actor identity before audit is relied on for sign-off. |
| **Related** | `OQ-016`, `OQ-025`; audit §5.8 |

#### `RISK-09` Local data protection assumes one trusted host and synthetic data only

| Field | Content |
| :--- | :--- |
| **Kind** | Hypothetical future risk, created if an assumption fails. |
| **Cause or condition** | The security posture assumes one trusted host, a small trusted operator group, no network exposure, and synthetic data only ([security-design.md](../07-reliability-security/security-design.md) §5.2, §5.8). |
| **Potential impact** | If real customer data is used, or the host is shared, then personal-data handling, masking, retention, and access control become required. None exists. A person with host access can read all local data, and no role separation is enforced. |
| **Likelihood** | Low while `PD-08` and `CN-03` hold, because the project is synthetic-only. |
| **Impact** | High if the assumption fails. |
| **Existing controls** | Declared boundaries are written down; each assumption states what breaks if it is false; no network surface by default; secrets stay out of records; the tool is read-only toward source systems. |
| **Remaining exposure** | Local records are not tamper-proof against a person with database or host access. Dependency pinning proves neither safety nor absence of vulnerabilities. |
| **Next action** | Re-review the security design before any change of deployment or data source. |
| **Related** | `OQ-006`; security §5.2, §5.8 |

#### `RISK-10` Investigation context is lost between runs

| Field | Content |
| :--- | :--- |
| **Kind** | Existing limitation. |
| **Cause or condition** | Business-level investigation status and notes retention scope are open (`OQ-025`). No retention period is defined anywhere. |
| **Potential impact** | A reviewer cannot see why a case was left open. Run comparison shows outcome changes but not the human reasoning behind them. |
| **Likelihood** | `Not Assessed`. |
| **Impact** | Medium. |
| **Existing controls** | Run history and evidence are preserved; review records do not overwrite system outcomes; human observations stay distinguishable from system results; comparison is repeatedly safe. |
| **Remaining exposure** | Whether status and notes are retained, and for how long, is undecided. |
| **Next action** | Decide `OQ-025`. |
| **Related** | `OQ-025`, `PR-055`, `PR-051` |

#### `RISK-11` No interaction surface is decided, so no usable product can be built

| Field | Content |
| :--- | :--- |
| **Kind** | Delivery risk, present today. |
| **Cause or condition** | `OQ-006` is open. No command line, screen, or other surface is assumed. The interface design is deliberately interface-neutral. |
| **Potential impact** | Finance Operations cannot review exceptions or evidence in practice. Requirement `KPI-005` (investigation time) cannot be evaluated. Delivery cannot start on the visible part of the product. |
| **Likelihood** | High for the condition, because the question is open today. |
| **Impact** | High. |
| **Existing controls** | Interface-neutral observable behaviour is stated in the design and in cases `VC-42`–`VC-44`; reporting and evidence content are defined without a format. |
| **Remaining exposure** | Every interface detail, including request identity and error feedback, waits on the decision. |
| **Next action** | Decide `OQ-006`. |
| **Related** | `OQ-006`, `PR-064`, `PR-070` |

#### `RISK-12` Synthetic evaluation is mistaken for real-world correctness

| Field | Content |
| :--- | :--- |
| **Kind** | Existing limitation, controlled by rules. |
| **Cause or condition** | All inputs are synthetic (`PD-08`, `CN-03`). Scenario expectations come from a designed reference, and the same team designs the data and the rules. |
| **Potential impact** | A passing test or a clean benchmark is read as proof that MIZAN reconciles real records correctly. It is not. Designed data can encode the assumption the tool makes. |
| **Likelihood** | Medium, because the claim is easy to make in a report or a summary. |
| **Impact** | High for interpretation, low for the tool itself. |
| **Existing controls** | Every output must be labelled synthetic (invariant 12, `VC-47`); the benchmark design states what a result does not prove; expected outcomes must come from an independent reference; `CN-09` forbids real-world performance claims; no result exists to misread today. |
| **Remaining exposure** | No real dataset exists to check the synthetic design against. Circular validation between generator and matcher is guarded by rule, not by evidence. |
| **Next action** | Keep the synthetic label and the non-claims in every future report. |
| **Related** | `PD-08`, `CN-03`, `CN-09`, `OQ-005` |

#### `RISK-13` Implementation complexity and dependency choices are unsupported by evidence

| Field | Content |
| :--- | :--- |
| **Kind** | Existing limitation. |
| **Cause or condition** | `ADR-006` (PostgreSQL) and `ADR-007` (Python + Polars) are `Accepted`. No benchmark has run. Dependency review is planned only at phase boundaries. Ingestion, storage, and precision detail still need design decisions. |
| **Potential impact** | A technology choice may not fit the workload. Rework follows, or an unmeasured performance expectation enters discussions. |
| **Likelihood** | `Not Assessed`. |
| **Impact** | Medium. |
| **Existing controls** | Polars is not mandatory for every operation; no performance result is claimed; the benchmark design defines how to measure; dependency versions are to be pinned; the design keeps processing roles separate from the tool choice. |
| **Remaining exposure** | No measurement exists, so the fit is unknown. An approved physical design rests on two proposed decisions. |
| **Next action** | Run the benchmark design after implementation is authorized. |
| **Related** | `ADR-006`, `ADR-007`, `OQ-005` |

#### `RISK-14` A proposed or stale statement is relied on as approved

| Field | Content |
| :--- | :--- |
| **Kind** | Governance risk, present today. |
| **Cause or condition** | Four separate gaps. First, five ADRs are `Proposed`, so a reader may treat a proposal as settled. Second, the Project Owner approved the folders, including `04-architecture/` and `05-data-architecture/`, in the project review workflow, but their file metadata still reads `Draft / Pending Review` with no approval date, so a reader of the files cannot see that approval. Third, all 14 `06-technical-design/` documents and the complete `08-testing/` folder are approved, while file metadata and approval-history records conflict for `run-comparison-design.md`, `benchmark-design.md`, and `test-evidence/README.md` ([architecture-review-record.md](./architecture-review-record.md) `AR-02`; §5.2). Fourth, the earlier component-count mismatch and legacy folder-name statements were corrected in this reconciliation, while `ASM-001` (nine directories) and `OQ-027` remain open path/governance items. |
| **Potential impact** | A decision is treated as settled when it is not. A reader follows a path that does not exist or relies on contradictory approval records. Approval status loses meaning. |
| **Likelihood** | Medium, because the correct position is stated in the documents but easy to miss. |
| **Impact** | Medium. |
| **Existing controls** | Every document states its own status; proposed items are labelled `[Proposed Decision]`; the index separates approved documents from proposed decisions; this folder records the gaps and separates approval given from approval recorded. |
| **Remaining exposure** | No rule prevents a reader from skipping the status block. No approval stamp distinguishes a proposed ADR from an approved one at a glance, and conflicting metadata/approval-history entries are not automatically reconciled. |
| **Next action** | Record the approvals already given consistently in the approved documents' metadata, reconcile the conflicting approval-history entries for `run-comparison-design.md`, `benchmark-design.md`, and `test-evidence/README.md`, review the remaining findings in [architecture-review-record.md](./architecture-review-record.md) §5.6, decide the preserved `ASM-001`/`OQ-027` path items, and decide `ADR-008`–`ADR-010`. `ADR-006` and `ADR-007` are accepted. This document changes no metadata itself. |
| **Related** | `ADR-006`–`ADR-010`; `AR-02`, `AR-03`, `AR-04`, `AR-09` |

### 5.4 Risk Summary

`[Verified Fact]` The table counts the register. It does not rank the risks, and it states no probability.

| Impact | Count | Risks |
| :--- | :---: | :--- |
| High | 6 | `RISK-01`, `RISK-03`, `RISK-05`, `RISK-09` (conditional), `RISK-11`, `RISK-12` |
| Medium | 8 | `RISK-02`, `RISK-04`, `RISK-06`, `RISK-07`, `RISK-08`, `RISK-10`, `RISK-13`, `RISK-14` |
| Low | 0 | — |

`[Verified Fact]` The counts add up: 6 High and 8 Medium makes 14, and `RISK-01` to `RISK-14` contains 14 entries.

`[Verified Fact]` **Where the risks come from.** Seven of the fourteen risks exist because a decision is open or a design limit is accepted: `RISK-02`, `RISK-05`, `RISK-06`, `RISK-07`, `RISK-08`, `RISK-10`, `RISK-11`. Three come from the nature of financial reconciliation itself and are controlled by Conservative Matching and evidence rules: `RISK-01`, `RISK-04`, `RISK-12`. The rest concern delivery and governance: `RISK-03`, `RISK-09`, `RISK-13`, `RISK-14`.

`[Verified Fact]` **No risk is recorded for a condition that no document describes.** No risk is a restatement of an Open Question alone.

---

## 6. Assumptions and Open Questions

- `[Assumption]` The controls listed in the register are design statements. This assessment treats them as intended behaviour, not as verified behaviour.
- `[Assumption]` A defect in how a document records a decision is a real delivery risk, because delivery reads the documents. This assumption justifies `RISK-14`.
- `[Open Question][OQ-004]` The matching policy is approved; `OQ-004` is partially resolved. Source-contract limits and unverified controls keep `RISK-01` and `RISK-02` open.
- `[Open Question][OQ-005]` Synthetic dataset shape and volume remain open. `RISK-12` and `RISK-13` depend on it.
- `[Open Question][OQ-006]` The interaction surface remains open. `RISK-06`, `RISK-07`, and `RISK-11` depend on it.
- `[Open Question][OQ-021]` Data completeness sign-off remains open. `OQ-023` is deferred for the initial scope: no cutoff rule is approved. `RISK-03` depends on both.
- `[Open Question][OQ-025]` Investigation retention remains open. `RISK-04`, `RISK-08`, and `RISK-10` depend on it.
- `[Verified Fact]` No Open Question was resolved, downgraded, or closed by this assessment.

## 7. References

Business and product:
- [assumptions-and-constraints.md](../01-business/assumptions-and-constraints.md)
- [business-requirements.md](../01-business/business-requirements.md)
- [product-requirements.md](../03-product/product-requirements.md)

Architecture and design:
- [architecture-decisions.md](../04-architecture/architecture-decisions.md)
- [matching-engine-design.md](../06-technical-design/matching-engine-design.md)
- [error-handling-and-idempotency-design.md](../06-technical-design/error-handling-and-idempotency-design.md)
- [exception-and-investigation-design.md](../06-technical-design/exception-and-investigation-design.md)
- [synthetic-data-generator-design.md](../06-technical-design/synthetic-data-generator-design.md)

Reliability and security:
- [reliability-and-recovery-design.md](../07-reliability-security/reliability-and-recovery-design.md)
- [security-design.md](../07-reliability-security/security-design.md)
- [audit-and-operational-traceability-design.md](../07-reliability-security/audit-and-operational-traceability-design.md)

Verification:
- [verification-case-catalogue.md](../08-testing/verification-case-catalogue.md)
- [failure-scenario-suite.md](../08-testing/failure-scenario-suite.md)
- [property-based-testing-design.md](../08-testing/property-based-testing-design.md)
- [benchmark-design.md](../08-testing/benchmark-design.md)

Governance and peers:
- [DOCUMENTATION_INDEX.md](../DOCUMENTATION_INDEX.md)
- [DOCUMENTATION_STANDARDS.md](../DOCUMENTATION_STANDARDS.md)
- [architecture-review-record.md](./architecture-review-record.md)
- [requirements-traceability-review.md](./requirements-traceability-review.md)
- [adr-approval-record.md](./adr-approval-record.md)

## 8. Change History

| Date | Status | Author | Summary |
| :--- | :--- | :--- | :--- |
| `2026-12-21` | `Draft / Pending Review` | Documentation / Coding Agent | Initial creation of the Risk Assessment. Adds the document-local `RISK-NN` label and 14 material risks across correctness, source evidence, open policy decisions, data integrity, failure and recovery, audit, local security, investigation retention, the interaction surface, synthetic-data limits, technology fit, and governance. States that likelihood is `Not Assessed` where no document supports a judgement, and that no probability, financial amount, or new control is claimed. No ADR status, Open Question, or other document was changed. No document is approved. |
| `2026-12-21` | `Draft / Pending Review` | Documentation / Coding Agent | Final review correction. Adds §5.2, which separates structural implementation, policy-dependent behaviour, and work that needs a Project Owner decision first, so open policy questions are not read as blocking all implementation. `RISK-05` next action and `RISK-14` cause, controls, and next action now distinguish the approval given in the project review workflow from the approval recorded in file metadata; `RISK-14` no longer describes the architecture baseline as unapproved. Replaces the phase label `Architecture Approval` with `Documentation and Discovery Phase` plus a review workstream row. The register still holds 14 risks, and no likelihood, impact, Open Question, or other document changed. |
| `2026-12-21` | `Draft / Pending Review` | Documentation / Coding Agent | Consistency correction. §5.2 now says structural work relies on the approved technical design documents rather than on the whole folder, and states that 13 of 14 documents record `Approved` while `run-comparison-design.md` stays `Draft / Pending Review`. One pending design document does not block structural work elsewhere and does not settle comparison behaviour. No risk, likelihood, impact, Open Question, or other document changed. |
| `2026-12-21` | `Draft / Pending Review` | Documentation / Coding Agent | Wording correction only. §5.2 states that `run-comparison-design.md` stays `Draft / Pending Review` until its separate re-review and approval, and that its pending state does not block unrelated structural work and does not settle comparison behaviour. The three kinds of work are unchanged, and so are all 14 risks. |
| `2026-12-22` | `Draft / Pending Review` | Documentation / Coding Agent | Documentation reconciliation. §5.2 now records that all 14 `06-technical-design/` documents are approved, while `run-comparison-design.md` metadata still reads `Draft / Pending Review` and its proposed entries `Q-1`–`Q-3` remain pending. Updated `RISK-14` cause, remaining exposure, next action, and related references to reflect approval of all ten folders, corrected component-count and legacy-path items, preserved `ASM-001`/`OQ-027`, and approval-history conflicts in `08-testing/`. No risk count, likelihood, impact, ADR status, Open Question, or approval metadata changed. |
| `2026-12-29` | `Draft` / `Pending Review` | Documentation / Coding Agent | Recorded the approved Phase 8.7 matching decisions. Affected risk rows now separate approved policy from remaining source-contract limits and unverified controls. `OQ-022` remains open. No risk count, likelihood, impact, ADR status, or approval metadata changed. |
| `2026-12-29` | `Draft` / `Pending Review` | Project Owner | Accepted `ADR-006` and `ADR-007`. Updated risk rows that treated the persistence and processing technology as proposed. `ADR-008` to `ADR-010` remain `Proposed`. Phase 8.8 start remains unauthorized. |
