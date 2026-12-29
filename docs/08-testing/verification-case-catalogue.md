# MIZAN — Verification Case Catalogue

## 1. Purpose

This document lists the concrete verification cases that MIZAN must pass, so that a reviewer can see what evidence a run, a comparison, or a failure must produce. It answers four questions:

- Which behaviors need a named verification case, and which behavior is already covered elsewhere.
- What each case needs as a precondition, and what observable result proves it.
- Which requirement, invariant, or design section each case traces to.
- Which expectations are structural and which still depend on an open question.

This document does not restate the testing strategy in [testing-strategy-and-technical-verification.md](../06-technical-design/testing-strategy-and-technical-verification.md), does not repeat the 44 comparison scenarios in [run-comparison-design.md](../06-technical-design/run-comparison-design.md) §4, and does not define test code, fixtures, or tooling.

## 2. Scope

**In Scope:**

- A case identifier approach for this folder.
- The fields every case must state.
- Verification cases across ingestion, canonical processing, matching, execution, exceptions, persistence and run management, idempotency, run comparison, and interface behavior.
- A coverage map from verification area to case.
- The dependencies and provisional expectations that limit a case.

**Out of Scope:**

- Test code, test frameworks, fixtures, and file layouts.
- Synthetic dataset contents, volumes, and parameters ([synthetic-data-generator-design.md](../06-technical-design/synthetic-data-generator-design.md), `OQ-005`).
- The comparison scenarios already numbered in [run-comparison-design.md](../06-technical-design/run-comparison-design.md) §4.
- Failure-oriented scenarios, which have their own catalogue in [failure-scenario-suite.md](./failure-scenario-suite.md).
- Generated-input properties, which are defined in [property-based-testing-design.md](./property-based-testing-design.md).
- Performance measurement, which is defined in [benchmark-design.md](./benchmark-design.md).
- Acceptance thresholds, coverage percentages, and pass criteria.
- Any claim that a case has been executed. No test has been run.

`[Verified Fact]` **Intentional cross-checks with the Failure Scenario Suite.** Where a verification case and a failure scenario cover the same observable behavior, both are retained deliberately. Nine directly overlapping pairs include `VC-02`/`FS-01`, `VC-03`/`FS-06`, `VC-04`/`FS-07`, `VC-05`/`FS-08`, `VC-07`/`FS-04`, `VC-08`/`FS-05`, `VC-35`/`FS-16`, `VC-37`/`FS-09`, and `VC-44`/`FS-24`. The verification case confirms the normal-path or contract obligation; the failure scenario confirms the failure condition, the expected durable evidence where established, and the diagnostic feedback when durable evidence cannot be written. Passing one does not substitute for the other, and neither case is counted as coverage of the other document's objective.

## 3. Status

| Attribute | Value |
| :--- | :--- |
| **Document Title** | MIZAN — Verification Case Catalogue |
| **Document Path** | `docs/08-testing/verification-case-catalogue.md` |
| **Document Status** | `Approved` |
| **Approval State** | Approved |
| **Project Phase** | `Production Readiness Design` (baseline phase in `PD-01` / `CN-11` remains `Documentation and Discovery Phase`) |
| **Last Updated** | `2026-12-28` |
| **Authoring Role** | Documentation / Coding Agent (Draft) |
| **Approval Authority** | Project Owner (Approved) |

This document is `Approved`. Approval applies to the document only: it approves no `[Proposed Decision]`, ADR, assumption, or Open Question inside it, and it asserts no executed test or benchmark.

## 4. Context

`[Verified Fact]` MIZAN is a Local Developer Tool (`ADR-002`, `PD-09`). It reads synthetic CSV files, uses `EGP` only, covers Online Card Payments only, and is read-only toward source systems (`ADR-003`, `ADR-004`, `PD-06`, `PD-07`, `PD-11`). Pytest and Hypothesis are intended stack candidates (`PD-13`), not mandatory implementation decisions.

`[Verified Fact]` The verification approach already exists as eight verification areas, twelve domain-invariant checks, and three verification categories ([testing-strategy-and-technical-verification.md](../06-technical-design/testing-strategy-and-technical-verification.md) §4, §4.1, §5). This document adds named cases under those areas. It does not change an area, an invariant, or a category.

`[Verified Fact]` **Label convention used here.** `[Project Decision]` marks a requirement derived from an already approved decision. `[Proposed Decision]` marks a new proposal that is not approved. No case in this document creates or changes a decision, an ADR status, or an Open Question.

`[Verified Fact]` **Case identifiers are document-local.** A case is labelled `VC-NN`. This label is a reading aid inside this folder. It is **not** the `TC-NNN` test-case convention, which is not adopted ([DOCUMENTATION_STANDARDS.md](../DOCUMENTATION_STANDARDS.md) §5.6.1, §5.6.2 item I-2). A `VC` label therefore carries no project-wide identifier status, and it must not be cited outside this folder as an identifier.

---

## 5. Main Content

### 5.1 Case Fields

`[Project Decision]` Every case states the six fields below. A field is never left empty; when a value is unavailable, the case says so.

| Field | Meaning | Rule |
| :--- | :--- | :--- |
| **Case** | Document-local label `VC-NN` | Stable within this document; never reused for another case. |
| **Verification objective** | The single behavior the case proves | One objective per case. A second behavior gets a second case. |
| **Preconditions and input** | The declared state and the supplied scenario needed before the check | Declared inputs only; no state is assumed to exist. |
| **Expected observable result** | What a reviewer must be able to see, including what must stay absent or unresolved | States a negative expectation where the risk is a false claim. |
| **Category** | `Structural` or `Rule-dependent` | Uses the three categories of [testing-strategy-and-technical-verification.md](../06-technical-design/testing-strategy-and-technical-verification.md) §4.1; the third category, performance targets, is not used here because no target exists. |
| **Reference** | The requirement, invariant, or design section the case verifies | Cites an existing identifier or a named section. No new identifier is created. |

`[Verified Fact]` A `Structural` case can be checked under declared contracts now. A `Rule-dependent` case checks preservation, explicit uncertainty, and non-assertion; its final expected classification stays provisional until the cited Open Question is resolved. A rule-dependent case never asserts a business rule that is not decided.

### 5.2 Ingestion and Validation

| Case | Verification objective | Preconditions and input | Expected observable result | Category | Reference |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `VC-01` | The supplied file is preserved unchanged before any parsing. | One well-formed declared CSV; a declared snapshot. | The preserved copy is byte-identical to the supplied file; raw records cite the preserved copy and their source locations. | Structural | `PR-001`, `PR-005`, invariant 2; [ingestion-and-validation-design.md](../06-technical-design/ingestion-and-validation-design.md) §3 |
| `VC-02` | An unreadable file yields a file-level failure, not an empty valid file. | A truncated or non-CSV file. | File-level technical condition names the file and the reason; zero raw records are claimed valid; the attempt is not presented as a complete input set. | Structural | `PR-002`, `PR-004`, `PR-044` |
| `VC-03` | A rejected record is preserved with its source location. | A file with a mix of valid and invalid rows. | The rejected row keeps original values and source location; a record-level technical condition is recorded; valid rows continue. | Structural | `PR-003`, `PR-005`, invariant 2 |
| `VC-04` | A missing required value stays unavailable. | A row with an absent required field. | The value is marked unavailable; no zero, empty string, or guess substitutes it. | Structural | `PR-005`, `PR-015`, invariant 1 |
| `VC-05` | Duplicate source rows and duplicate financial events stay distinct. | Two identical-looking rows for one intended event. | Both rows are preserved as distinct raw records; a duplicate-review condition is recorded only where the declared rule applies. | Rule-dependent | `PR-024`, `PR-039`, `PR-040` |
| `VC-06` | Cell content is data, never code. | A cell beginning with a formula or command character. | The value is stored and treated as text; nothing is executed; no interpreter, shell, or query path receives it. | Structural | `PR-006`; [security-design.md](../07-reliability-security/security-design.md) §5.3 row 1 |
| `VC-07` | A crafted file name cannot direct a write. | A name containing path separators or traversal sequences. | The name is rejected or stored as declared content; no path is followed; no file is written outside the intended location. | Structural | [security-design.md](../07-reliability-security/security-design.md) §5.3 row 2 |
| `VC-08` | Ambiguous encoding or delimiter is reported, not coerced. | A file whose declared structure is ambiguous. | An explicit technical condition is recorded; no silent coercion that changes financial meaning. | Structural | [security-design.md](../07-reliability-security/security-design.md) §5.3 rows 5, 8 |
| `VC-09` | A re-submitted file does not repair earlier preserved evidence. | A file supplied again after a failed attempt. | The earlier preserved copy and its records are unchanged; the new attempt has its own input set and attempt context. | Structural | `PR-056`, invariant 2; [persistence-and-run-management-design.md](../06-technical-design/persistence-and-run-management-design.md) §2 |

### 5.3 Canonical Processing

| Case | Verification objective | Preconditions and input | Expected observable result | Category | Reference |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `VC-10` | `EGP` amounts use exact decimal semantics. | Amounts with many decimal places and values such as `0.1` and `0.2` that expose binary floating-point drift. | Stored and compared amounts equal the supplied decimal values exactly; no rounding or drift appears in any total. | Structural | `PR-027`, `PR-065`; [canonical-processing-design.md](../06-technical-design/canonical-processing-design.md) §4 |
| `VC-11` | An unavailable amount is never zero. | A record with no usable amount value. | The amount is marked unavailable; the record is not totalled as zero; the processing outcome states the gap. | Structural | `PR-005`, `PR-067` |
| `VC-12` | Canonicalization does not overwrite source values. | A valid raw record with source formatting. | The raw record keeps original text and location; the canonical record carries the derived value and a provenance link. | Structural | `PR-005`, `PR-048`; invariant 2 |
| `VC-13` | Only valid preserved records reach canonical processing. | One valid and one rejected record in the same file. | The valid record is processed; the rejected record is not processed and its rejection is still visible. | Structural | `PR-003`, `PR-004` |
| `VC-14` | Scope is not silently converted. | A record outside `EGP` or outside Online Card Payments. | The record is rejected or reported as out of declared scope; no currency conversion and no substitute value is produced. | Structural | `PD-06`, `PD-07`, `CN-01`; [canonical-processing-design.md](../06-technical-design/canonical-processing-design.md) §3 |

### 5.4 Conservative Matching

| Case | Verification objective | Preconditions and input | Expected observable result | Category | Reference |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `VC-15` | Amount and date alone never confirm a match. | Two records with equal amount and equal or near dates, and no other supporting evidence. | No `Confirmed Match` is produced; the outcome records the missing evidence. | Structural | `PR-029`, invariant 8 |
| `VC-16` | Multiple plausible candidates remain ambiguous. | Two or more candidates that the declared rule cannot separate. | `Ambiguous Candidate` with a complete Candidate Set; no rank, score, or selected candidate; the unit is excluded from confirmed-match counts. | Structural | `PR-031`, `PR-032`, invariant 8 |
| `VC-17` | Contradictory evidence stays visible and unconfirmed. | Candidates with mutually inconsistent evidence. | The contradiction is recorded; no confirmation and no arbitrated winner appear. | Structural | `PR-033` |
| `VC-18` | Insufficient evidence produces no confirmation. | Candidates with too little supporting evidence. | No `Confirmed Match`; the outcome states the insufficiency; the case stays open. | Structural | `PR-034`, `PR-053` |
| `VC-19` | Composite relationships are preserved. | One-to-many split and many-to-one grouping inputs. | Arity (`1:1`, `1:N`, `N:1`) is recorded with all member records; no member is collapsed or duplicated. | Structural | `PR-023`, `PR-016` |
| `VC-20` | An authorization is not treated as captured money. | An authorization with no capture. | No outcome states that money was captured, settled, or received; the unpaid state is not asserted either. | Structural | `PR-009`, invariant 3 |
| `VC-21` | A confirmed match carries its evidence. | A supported match. | The outcome links to its comparison unit, member records, and an evidence packet; the evidence packet states scope and missing elements. | Structural | `PR-035`, `PR-047`, `PR-051` |

### 5.5 Reconciliation Execution and Boundary Outcomes

| Case | Verification objective | Preconditions and input | Expected observable result | Category | Reference |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `VC-22` | Each eligible comparison unit that reached completed boundary evaluation receives exactly one disposition. | A declared eligible population, a completed boundary evaluation, and at least one unit left unevaluated. | Each evaluated unit has exactly one of `Confirmed Match`, `Ambiguous Candidate`, or `Unmatched / Exception`; the recorded dispositions equal the evaluated population; the eligible, evaluated, and unevaluated populations are each stated and their counts add up. No unevaluated unit receives a disposition. | Structural | `PR-021`, invariant 11; [testing-strategy-and-technical-verification.md](../06-technical-design/testing-strategy-and-technical-verification.md) §4 |
| `VC-23` | A failure at one boundary does not change another boundary. | A failure injected at one boundary. | The failing boundary records a technical condition; the other boundaries keep their recorded outcomes unchanged. The run still reports the limitation that the affected boundary caused. Intact outcomes at other boundaries are not evidence that the run is complete or successful. | Structural | `PR-062`, `BR-001`; [reliability-and-recovery-design.md](../07-reliability-security/reliability-and-recovery-design.md) §5.4 |
| `VC-24` | Run status does not stand in for a disposition. | A run that completes with a limitation. | The run records its status and its limitation; no disposition is added, removed, or reinterpreted because of run status. | Structural | `PR-062` |
| `VC-25` | An unevaluated unit receives no fabricated outcome. | An eligible unit left unevaluated by an early stop or failure. | The unit has no disposition; it is not counted as `Unmatched / Exception`; coverage states it was not evaluated. | Structural | `PR-021`, `PR-064`, invariant 11 |
| `VC-26` | Partial coverage is counted and named. | A run with excluded and skipped scope. | The run result states evaluated scope, excluded scope, and counts; no partial result is presented as full coverage. | Structural | `PR-064`, `PR-067`, invariant 10 |
| `VC-50` | Every recorded outcome states its provenance, and the value is never inferred. | An engine-evaluated outcome and a declared outcome for two different units. | Each row records `disposition_provenance`: `engine_evaluated` for the evaluated unit and `caller_declared` for the declared unit. The value is not derived from the disposition, the reason code, the unresolved marker, child rows, or the insertion method. A missing value fails validation. | Structural | `ADR-011`; invariant 13; `PR-021` |
| `VC-51` | Declared outcomes do not count as evaluated coverage or confirmed matches. | A run with one evaluated outcome and one declared `Confirmed Match` outcome. | Evaluated coverage counts only `engine_evaluated` outcomes; declared outcomes are reported in their own group; the confirmed-match count excludes `caller_declared` outcomes; a declared outcome does not satisfy the run's evaluated-coverage requirement. | Structural | `ADR-011`; invariant 13; `PR-021`, `PR-064` |
| `VC-52` | A declared outcome is never converted into an evaluated outcome for the same unit. | A unit holding a `caller_declared` outcome, then an evaluation attempt for that same unit. | No update, replacement, or provenance change is possible. The one-outcome-per-unit rule rejects a second outcome. A new evaluation requires a new run and its own comparison unit. | Structural | `ADR-011`; [physical-database-design.md](../06-technical-design/physical-database-design.md) §4.2 |
| `VC-48` | Each eligible source record has exactly one stage-level processing outcome, separate from any boundary disposition. | A run with eligible in-scope source records, including processed, rejected, and not-applicable records under a declared processing rule. | Each eligible source record has exactly one stage-level processing outcome: processed successfully, rejected with a reason, marked `not applicable` under a declared processing rule, or marked limited/not executed with a reason or unresolved marker. An eligible source record to which a declared processing rule does not apply still receives the single outcome `not applicable`; it is not omitted, the declared rule is stated, and no boundary disposition is inferred from that outcome. Stage-level outcomes are reported separately from boundary dispositions and from technical or financial conditions. No stage-level outcome is counted as a boundary disposition, and no boundary disposition substitutes for a stage-level outcome. | Structural | invariant 11, `PR-021`, `PR-045`, `PR-064`; [reconciliation-execution-design.md](../06-technical-design/reconciliation-execution-design.md) §5; [canonical-data-model.md](../05-data-architecture/canonical-data-model.md) §5.10 |

`[Verified Fact]` **Four populations stay distinct.** A disposition count is a statement about one population only.

| Population | Meaning | Relation to dispositions |
| :--- | :--- | :--- |
| **Eligible** | Units that the declared scope admits for evaluation | No disposition is implied by eligibility alone |
| **Evaluated** | Units whose boundary evaluation completed | Exactly one disposition each |
| **Unevaluated** | Eligible units whose evaluation did not complete | No disposition, and never counted as `Unmatched / Exception` |
| **Recorded dispositions** | The dispositions actually written | Equal the evaluated population, not the eligible population |

`[Verified Fact]` Disposition-count equality therefore applies to the evaluated population, as `PR-021` and [testing-strategy-and-technical-verification.md](../06-technical-design/testing-strategy-and-technical-verification.md) §4 state: each eligible comparison unit that reaches completed boundary evaluation receives exactly one disposition. It never asserts that every eligible unit received a disposition. Where evaluation is incomplete, the unevaluated units stay visible as a count and a scope.

### 5.6 Exceptions and Investigation

| Case | Verification objective | Preconditions and input | Expected observable result | Category | Reference |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `VC-27` | Financial and technical conditions stay distinct. | An input producing one financial condition and one technical condition. | Both are recorded in their own kind; neither is reported as the other; neither is merged into one count. | Structural | `PR-041`, `PR-045`, `PR-046` |
| `VC-28` | Documented components and unexplained residuals stay separate. | A gross-to-net gap with one documented fee and one unexplained part. | The documented component and the residual are recorded separately; no fee, refund, or adjustment is invented to close the gap. | Rule-dependent | `PR-042`, `PR-043`, invariant 6; `OQ-012`, `OQ-014` |
| `VC-29` | A review action does not overwrite a system outcome. | A unit with a recorded disposition and a later review note. | The disposition and its evidence are unchanged; the review record is additive and attributable. | Structural | `PR-052`, `PR-055`, invariant 2 |
| `VC-30` | Human observations stay distinguishable from system results. | A human note stating a possible cause. | The note is marked as human input; it is not presented as a system finding, cause, or disposition. | Structural | `PR-054`, `PR-053` |
| `VC-31` | No automatic financial action is reachable. | Any reachable operation, including a resolved-looking case. | No refund, adjustment, journal entry, approval, or closure action exists; no capability implies one. | Structural | `PR-052`, `PD-11`, `CN-06` |

### 5.7 Persistence, Run Management, and Idempotency

| Case | Verification objective | Preconditions and input | Expected observable result | Category | Reference |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `VC-32` | A run binds to exactly one snapshot and one rule version. | A run whose snapshot reference and rule/configuration version reference are declared before it starts. | The run record states one snapshot reference and one rule/configuration version reference; no later change alters either. The case checks the declared binding only and does not treat `ADR-010` as an approved implementation decision. | Structural | `PR-056`, `ADR-010` (Proposed) |
| `VC-33` | A later run does not overwrite earlier records. | Two runs over the same snapshot under the same rules. | The first run's outcomes, conditions, and evidence stay as recorded; the second run writes its own records. | Structural | `PR-058`, `PR-059`, invariant 2 |
| `VC-34` | Prior runs stay retrievable. | A run history with several runs. | Every earlier run, its outcomes, and its comparison context remain available after later runs. | Structural | `PR-058`; [persistence-and-run-management-design.md](../06-technical-design/persistence-and-run-management-design.md) §6 |
| `VC-35` | A repeated execution request does not alter an existing run. | The same execution request submitted twice. | The first run's snapshot binding, rule binding, and outcomes are unchanged. | Structural | `PR-057`, `PR-058`; repeated-request handling itself remains open |
| `VC-36` | An undeclared retry does not continue silently into a run. | A retry with no declared execution context. | The retry is refused or recorded as an undeclared attempt; no partial state is created inside the earlier run. | Structural | [reliability-and-recovery-design.md](../07-reliability-security/reliability-and-recovery-design.md) §5.3, §5.5 row 12 |
| `VC-37` | A run is not reported as durably started when persistence is unavailable. | A run start attempt while the store is unreachable. | No durable run binding is claimed; the attempt is reported, and the missing durable record is stated. | Structural | [reliability-and-recovery-design.md](../07-reliability-security/reliability-and-recovery-design.md) §5.8 |

### 5.8 Run Comparison

`[Verified Fact]` The 44 comparison scenarios and their expected behavior are defined in [run-comparison-design.md](../06-technical-design/run-comparison-design.md) §4. They are not repeated here. This section adds only the cross-system checks that the comparison section does not state.

| Case | Verification objective | Preconditions and input | Expected observable result | Category | Reference |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `VC-38` | A comparison over a non-terminal run is refused, and the refusal is not read as agreement. | One terminal run and one interrupted run. | State `Refused` with `Run Not Terminal`; no item is created; the refusal is never presented as "no differences". | Structural | `PR-060`; [run-comparison-design.md](../06-technical-design/run-comparison-design.md) §3.1.1, §4.4 scenario 43 |
| `VC-39` | A comparison changes neither run. | Any completed or failed comparison. | Both runs, their outcomes, compositions, and evidence packets are unchanged; only comparison records were written. | Structural | `PR-058`, `PR-068`; run-comparison §4.4 scenario 35 |
| `VC-40` | A comparison result is not a financial finding. | A comparison with a non-empty difference set. | The result appears in no discrepancy category or count; it carries no correctness verdict for either run. | Structural | `PR-070`, `BR-022`, invariant 9 |
| `VC-41` | A comparison result and a run record agree on identifiers. | A comparison over one pair of runs. | Baseline and target run references, snapshot references, and rule-version references match the run records; an item references only outcomes of its stated runs. | Structural | `PR-048`, `PR-068`; run-comparison §3.4.1, §3.5 |
| `VC-53` | Different provenance values never produce a changed outcome. | A baseline `engine_evaluated` outcome and a target `caller_declared` outcome on the same identity. | No `Changed`, `Regrouped`, `Unchanged`, `Added`, or `Dropped` classification is produced. A `Provenance Mismatch` uncompared group names both values and both outcome references, and the comparison records an explicit declared limitation. No financial change is implied. | Structural | `ADR-011`; run-comparison §3.3, §3.8 guardrail 11 |

### 5.9 Interface Behavior

| Case | Verification objective | Preconditions and input | Expected observable result | Category | Reference |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `VC-42` | Every failed operation states what failed and what was not produced. | Any failing operation, whatever surface is used. | The feedback names the failure and the missing output; it is never an empty or apparently successful result. | Structural | `PR-044`, `PR-045`; [reliability-and-recovery-design.md](../07-reliability-security/reliability-and-recovery-design.md) §5.1 objective 2 |
| `VC-43` | Feedback carries references, not source values or secrets. | A failure involving a rejected record and a missing credential. | The feedback names the record, file, or configuration item by reference; it contains no source value and no secret. | Structural | [security-design.md](../07-reliability-security/security-design.md) §5.5 rule 4, §5.6 |
| `VC-44` | No update or delete capability is exposed for preserved records. | An inventory of the capabilities the system provides. | No capability updates or deletes preserved evidence, outcomes, conditions, or audit records; none is provided indirectly. | Structural | `PR-006`, invariant 2; [security-design.md](../07-reliability-security/security-design.md) §5.4 |

`[Verified Fact]` **These three cases are interface-neutral.** They state observable behavior only. They name no command, endpoint, screen, field, or response format, because the interaction surface remains open (`OQ-006`).

### 5.10 Cross-System Traceability

| Case | Verification objective | Preconditions and input | Expected observable result | Category | Reference |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `VC-45` | One outcome can be traced from source to boundary result. | A processed run with at least one confirmed and one unmatched outcome. | The chain outcome → comparison unit → canonical record → raw record → file → snapshot → run → rule version is complete, and a missing link is stated rather than implied. | Structural | `PR-048`, `PR-051`, `PR-007` |
| `VC-46` | Audit and operational records agree on the same references. | A run with its audit record, where the audit obligation is accepted. | The audit record names the same run identity, snapshot, and rule version as the run record; it adds no financial interpretation. | Structural | [audit-and-operational-traceability-design.md](../07-reliability-security/audit-and-operational-traceability-design.md) §5.3, §5.4 |
| `VC-47` | Results are labelled as synthetic. | Any run, comparison, or report output. | The output labels the data as synthetic and makes no real-world, benchmark, or correctness claim. | Structural | invariant 12, `PD-08`, `CN-03` |
| `VC-49` | A report states every applicable interpretation guardrail and contradicts none. | Any run, comparison, or report output covering coverage, packet completeness, reprocessing consistency, unmatched records, or synthetic results. | Each applicable guardrail statement is present: coverage does not prove correctness; packet completeness does not prove sufficiency; reprocessing consistency does not prove correctness; unmatched is not loss; synthetic results are not real-world benchmarks. No claim in the report contradicts a guardrail or presents a correctness, sufficiency, or real-world benchmark conclusion. | Structural | `PR-070`, `BR-022`, `CN-03`, `CN-09`; invariants 9, 10, 12; [run-comparison-design.md](../06-technical-design/run-comparison-design.md) §3.4.3 |

### 5.11 Coverage Map

`[Verified Fact]` All eight verification areas of [testing-strategy-and-technical-verification.md](../06-technical-design/testing-strategy-and-technical-verification.md) §4 have at least one case. No case adds an area.

| Verification area | Cases |
| :--- | :--- |
| CSV ingestion and validation | `VC-01`–`VC-09` |
| Canonical conversion and exact decimal handling | `VC-10`–`VC-14` |
| Comparison-unit and matching behavior | `VC-15`–`VC-21` |
| Boundary outcomes and evidence traceability | `VC-22`–`VC-26`, `VC-45`–`VC-52` |
| Exception and investigation handling | `VC-27`–`VC-31` |
| Persistence, run history, and idempotency | `VC-32`–`VC-37`, `VC-44` |
| Run comparison | `VC-38`–`VC-41`, `VC-53`, plus the 44 scenarios in run-comparison §4 |
| Partial failures and recovery behavior | `VC-42`, `VC-43`; [failure-scenario-suite.md](./failure-scenario-suite.md) `FS-01`–`FS-32` |

`[Verified Fact]` `VC-42`–`VC-44` are placed in existing verification areas rather than a new area. `VC-48` and `VC-49` use the next unused identifiers so that no existing case identifier is renumbered.

`[Verified Fact]` `VC-50`–`VC-53` were added on `2026-12-28` for `ADR-011`. They use the next unused identifiers. No existing case identifier was renumbered, and no case was executed.

### 5.12 What These Cases Do Not Establish

`[Verified Fact]` A passing case proves only its stated objective. These cases do not establish, and must not be read as establishing:

- that any outcome is financially correct (invariants 9 and 10);
- that a boundary is fully covered beyond the stated scope;
- that a rule is approved, where the case is `Rule-dependent`;
- that a check was executed: no test, report, or dataset exists in this repository.

---

## 6. Assumptions and Open Questions

- `[Assumption]` Each case can be expressed through the declared contracts and the provisional domain model, without new tables, fields, or identifiers.
- `[Assumption]` One case checks one objective, so a rule change invalidates fewer cases.
- `[Open Question][OQ-004]` Matching rules, tolerances, and ambiguity criteria remain open. Cases `VC-15`–`VC-19` and `VC-28` check preservation and non-assertion only; expected classifications stay provisional.
- `[Open Question][OQ-005]` Dataset shapes and volumes remain open. No case fixes a dataset; the generator design owns scenario construction.
- `[Open Question][OQ-006]` The interaction surface remains open. Cases `VC-42`–`VC-44` state observable behavior only and assume no command, endpoint, or screen.
- `[Open Question][OQ-022]`, `[Open Question][OQ-023]` Timing and period rules remain open. No case asserts a delay breach or a cutoff rule.
- `[Open Question][OQ-025]` Investigation status and retention remain open. `VC-29` and `VC-30` check separation and preservation only.

### 6.1 Upstream Traceability

No new identifier is introduced. Each mapping rests on the content of the named section.

| This Document | Product Requirement | Business Requirement | Capability | Decision |
| :--- | :--- | :--- | :--- | :--- |
| §5.1 Case fields, §5.11 coverage map | `PR-047`, `PR-050` | `BR-022` | `CAP-028`, `CAP-030` | — |
| §5.2 Ingestion and validation | `PR-001`–`PR-006`, `PR-044` | `BR-001`, `BR-015` | `CAP-005`–`CAP-010` | `ADR-004` (Recorded) |
| §5.3 Canonical processing | `PR-027`, `PR-048`, `PR-065`, `PR-067` | `BR-002`, `BR-008` | `CAP-011`, `CAP-018` | `ADR-005` (Recorded) |
| §5.4 Conservative matching | `PR-021`–`PR-035` | `BR-013`, `BR-014`, `BR-017` | `CAP-018`, `CAP-019`, `CAP-032` | `ADR-005` (Recorded) |
| §5.5 Execution and boundary outcomes | `PR-021`, `PR-045`, `PR-062`–`PR-064` | `BR-001` | `CAP-026`, `CAP-032` | — |
| §5.6 Exceptions and investigation | `PR-041`–`PR-055` | `BR-017`, `BR-020` | `CAP-029`, `CAP-032` | `ADR-008` (Proposed) |
| §5.7 Persistence and run management | `PR-056`–`PR-059` | `BR-018` | `CAP-035`–`CAP-038` | `ADR-006` (Accepted), `ADR-010` (Proposed) |
| §5.8 Run comparison | `PR-060`, `PR-061`, `PR-068`, `PR-070` | `BR-018`, `BR-022` | `CAP-039` | `ADR-010` (Proposed) |
| §5.9 Interface behavior, §5.10 traceability | `PR-007`, `PR-044`–`PR-048`, `PR-070` | `BR-001`, `BR-020`, `BR-022` | `CAP-030`, `CAP-032` | `ADR-004` (Recorded) |

---

## 7. References

Governing and peer:
- [DOCUMENTATION_STANDARDS.md](../DOCUMENTATION_STANDARDS.md)
- [testing-strategy-and-technical-verification.md](../06-technical-design/testing-strategy-and-technical-verification.md)
- [technical-design-overview.md](../06-technical-design/technical-design-overview.md)
- [run-comparison-design.md](../06-technical-design/run-comparison-design.md)
- [failure-scenario-suite.md](./failure-scenario-suite.md)
- [property-based-testing-design.md](./property-based-testing-design.md)
- [benchmark-design.md](./benchmark-design.md)

Reliability and security:
- [reliability-and-recovery-design.md](../07-reliability-security/reliability-and-recovery-design.md)
- [audit-and-operational-traceability-design.md](../07-reliability-security/audit-and-operational-traceability-design.md)
- [security-design.md](../07-reliability-security/security-design.md)

Upstream:
- [reconciliation-domain-model.md](../02-domain/reconciliation-domain-model.md) §9
- [product-requirements.md](../03-product/product-requirements.md)
- [assumptions-and-constraints.md](../01-business/assumptions-and-constraints.md)

Technical design:
- [ingestion-and-validation-design.md](../06-technical-design/ingestion-and-validation-design.md)
- [canonical-processing-design.md](../06-technical-design/canonical-processing-design.md)
- [matching-engine-design.md](../06-technical-design/matching-engine-design.md)
- [reconciliation-execution-design.md](../06-technical-design/reconciliation-execution-design.md)
- [exception-and-investigation-design.md](../06-technical-design/exception-and-investigation-design.md)
- [persistence-and-run-management-design.md](../06-technical-design/persistence-and-run-management-design.md)
- [api-and-cli-design.md](../06-technical-design/api-and-cli-design.md)
- [synthetic-data-generator-design.md](../06-technical-design/synthetic-data-generator-design.md)

---

## 8. Change History

| Date | Status | Author | Summary |
| :--- | :--- | :--- | :--- |
| `2026-12-20` | `Draft / Pending Review` | Documentation / Coding Agent | Review remediation. `VC-22` now limits disposition-count equality to the evaluated population and a new table separates the eligible, evaluated, unevaluated, and recorded-disposition populations. `VC-23` states that intact outcomes at unaffected boundaries do not show that the run is complete or successful, and keeps boundary behavior apart from run status. `VC-32` verifies the declared run binding only and does not treat `ADR-010` as approved. `VC-42`–`VC-44` are now interface-neutral, with an explicit note that no command, endpoint, screen, or field is named while `OQ-006` is open. No case added, no identifier changed, no approval state changed. |
| `2026-12-20` | `Draft / Pending Review` | Documentation / Coding Agent | Initial creation of the Verification Case Catalogue. Adds a document-local `VC-NN` case label that is explicitly not the unadopted `TC-NNN` convention; defines six case fields; adds 47 named cases across ingestion and validation, canonical processing, Conservative Matching, execution and boundary outcomes, exceptions and investigation, persistence and run management, run comparison, interface behavior, and cross-system traceability; maps every case to the eight existing verification areas. The 44 comparison scenarios in `run-comparison-design.md` §4 are referenced, not repeated. No case is executed, and no test, report, or dataset is claimed. No new identifier, Open Question, ADR status, or approval state changed. |
| `2026-12-21` | `Approved` | Project Owner | Project Owner approval recorded. `Document Status` changed from `Draft / Pending Review` to `Approved`, and `Approval State` from `Pending Review` to `Approved`. No case, identifier, decision, assumption, or Open Question changed, and no `[Proposed Decision]` was approved by this act. No test was executed. |
| `2026-12-21` | `Approved` | Documentation / Coding Agent | Phase 08 remediation. Completed the §5.11 coverage map for `VC-42`–`VC-44` using existing verification areas; clarified `VC-22` evaluated-population wording and cited testing-strategy §4 with `PR-021`; added `VC-48` for one stage-level processing outcome per eligible source record (invariant 11, `PR-021`, `PR-045`, `PR-064`); added `VC-49` for `PR-070` reporting guardrails; and explained the intentional `VC`/`FS` cross-checks in §2. No existing case or identifier changed, no ADR, assumption, or Open Question changed, no approval state changed, and no test was executed. Project Owner re-review is required. |
| `2026-12-21` | `Approved` | Documentation / Coding Agent | Phase 08 final review remediation. Removed the incorrect `OQ-006` attribution from `VC-35` while keeping repeated-request handling open without a substitute Open Question. Clarified `VC-48`: an eligible source record to which a declared processing rule does not apply still receives the single stage-level outcome `not applicable`, with the rule stated and without omission or inferred boundary disposition; stage-level outcomes remain separate from boundary dispositions and technical or financial conditions. No identifier, rule, or approval metadata changed, and no test was executed. Project Owner re-review is required. |
| `2026-12-21` | `Approved` | Documentation / Coding Agent | Records the Project Owner's folder-level approval of the complete `08-testing/` folder, given on `2026-12-21`, as the reason the earlier remediation rows no longer carry a pending-re-review qualifier. Author corrected: this row was written by the Documentation / Coding Agent and was previously signed `Project Owner`. It records a folder-level approval. It is not an individual Project Owner approval of this document's current revision, and no revision of this document is approved by it. No case, identifier, decision, assumption, or Open Question changed, and no test or benchmark was executed. |
| `2026-12-28` | `Approved` | Documentation / Coding Agent | Added `VC-50`–`VC-52` for outcome provenance and evaluated coverage, and `VC-53` for provenance mismatch in Run Comparison, per `ADR-011`. Updated the §5.11 coverage map. No existing case, identifier, decision, Open Question, or approval state changed, and no case was executed. Project Owner re-review is required. |
| `2026-12-29` | `Approved` *(revision pending re-review)* | Documentation / Coding Agent | Phase 8.8 consistency sweep. Corrected active `ADR-006` and `ADR-007` status references to Accepted. No decision, rule, Open Question, or approval status changed. |
