# MIZAN — Test Evidence Directory (Reserved)

## 1. Purpose

This directory holds test execution evidence: benchmark records, verification run records, and failure-scenario observations. Records in this folder describe observed executions only. A missing record means a check was not executed or its evidence was not kept.

This note exists because Git does not track an empty directory. The directory is created so the intended location is visible and so no result is ever written outside it.

## 2. Scope

**In Scope:**

- The intended content, entry format, and naming of a future evidence record.
- The rules that keep evidence separate from design.

**Out of Scope:**

- Test code, harnesses, generators, and datasets.
- Verdicts, approvals, and acceptance decisions.
- Retention periods and deletion rules, which remain open.

## 3. Status

| Attribute | Value |
| :--- | :--- |
| **Document Title** | MIZAN — Test Evidence Directory (Reserved) |
| **Document Path** | `docs/08-testing/test-evidence/README.md` |
| **Document Status** | `Draft / Pending Review` |
| **Approval State** | Pending Review |
| **Project Phase** | `Documentation and Discovery Phase` (`PD-01`, `CN-11`). The documentation area is Production Readiness Design; the project phase is the baseline phase. |
| **Last Updated** | `2026-12-31` |
| **Authoring Role** | Documentation / Coding Agent (Draft) |
| **Approval Authority** | Project Owner (Pending Review) |
| **Content State** | Evidence recorded for executed Phase 8.16 checks only |

This document is `Draft / Pending Review`. Approval has not been granted; it approves no `[Proposed Decision]`, ADR, assumption, or Open Question inside it. Evidence files in this directory record observed executions only.

## 4. Context

`[Verified Fact]` The folder-to-phase mapping places verification case material, failure-scenario material, and test evidence in `08-testing/` ([DOCUMENTATION_INDEX.md](../../DOCUMENTATION_INDEX.md) §5.B.1), and the testing strategy explicitly excludes executed tests and results from its own scope ([testing-strategy-and-technical-verification.md](../../06-technical-design/testing-strategy-and-technical-verification.md) §1.2).

---

## 5. Main Content

### 5.1 Intended Content

| Record kind | Produced by | Design document |
| :--- | :--- | :--- |
| Verification case result | A check of a named case | [verification-case-catalogue.md](../verification-case-catalogue.md) |
| Failure-scenario observation | A check of a named failure condition | [failure-scenario-suite.md](../failure-scenario-suite.md) |
| Property run observation | A generated-input property check, including any counterexample | [property-based-testing-design.md](../property-based-testing-design.md) |
| Benchmark record | A measurement under a declared context | [benchmark-design.md](../benchmark-design.md) |

### 5.2 Entry Rules

`[Proposed Decision]` A future evidence record follows these rules.

| Rule | Reason |
| :--- | :--- |
| One record per executed check, named after its case, scenario, property, or benchmark label. | Keeps a result traceable to what it checked |
| The record states the host, versions, dataset generation inputs, snapshot, rule version, and date. | A result without context is not evidence |
| The record states the outcome as observed, including a failure or a counterexample. | A failed check is evidence, not something to remove |
| The record quotes the case, scenario, or property it checks, without changing it. | Prevents a result from editing the obligation |
| The record states its limitations and what it does not establish. | Prevents over-reading |
| Observed values are recorded as observed. No value is estimated, interpolated, or filled in later. | Fabricated evidence is worse than no evidence |
| No record claims approval, acceptance, or readiness. | Approval belongs to the Project Owner |

`[Verified Fact]` A missing record means a check was not executed or its evidence was not kept. It never means the check passed.

### 5.3 Current Content

| Item | State |
| :--- | :--- |
| Evidence records | Phase 8.16 verification run, property run, failure and gap observations, original `VC-51` failure, `VC-51` post-fix observation, one benchmark record, and Phase 8.16 closure reconciliation |
| Executed tests | Original Phase 8.16 suite run on `2026-12-31`: `846` passed, `1` failed. Post-fix suite run on `2026-12-31`: `853` passed. Closure rerun on `2026-12-31`: `853` passed |
| Executed benchmarks | One isolated ingestion-and-canonicalization observation on `2026-12-31` |
| Result files | `phase-8.16-verification-run.md`, `property-run-2026-12-31.md`, `failure-and-gap-observations-2026-12-31.md`, `VC-51.md`, `VC-51-post-fix-2026-12-31.md`, `BM-processing-baseline-2026-12-31.md`, `BM-processing-baseline-2026-12-31.json`, `phase-8.16-closure-2026-12-31.md` |

`[Verified Fact]` This table records the state on `2026-12-31`. It must be updated only with a real record.

---

## 6. Assumptions and Open Questions

- `[Assumption]` Evidence records can be stored as Markdown or as small result files beside this note. No format is decided.
- `[Open Question][OQ-002]` Whether an empty folder should be tracked in Git remains open. This note makes the folder non-empty so the location is visible; it does not resolve the question.
- `[Open Question]` Retention of evidence, and whether evidence is ever deleted, remains open.

---

## 7. References

- [DOCUMENTATION_STANDARDS.md](../../DOCUMENTATION_STANDARDS.md)
- [DOCUMENTATION_INDEX.md](../../DOCUMENTATION_INDEX.md) §5.B.1, §5.D.8
- [verification-case-catalogue.md](../verification-case-catalogue.md)
- [failure-scenario-suite.md](../failure-scenario-suite.md)
- [property-based-testing-design.md](../property-based-testing-design.md)
- [benchmark-design.md](../benchmark-design.md)

---

## 8. Change History

| Date | Status | Author | Summary |
| :--- | :--- | :--- | :--- |
| `2026-12-20` | `Draft / Pending Review` | Documentation / Coding Agent | Initial creation of the reserved test evidence directory note. States the intended record kinds, the entry rules for a future record, and that no evidence exists. Adds no result, no test, and no claim. No new identifier, Open Question, ADR status, or approval state changed. |
| `2026-12-21` | `Draft / Pending Review` | Documentation / Coding Agent | Phase wording correction only. The `Project Phase` row now reads `Documentation and Discovery Phase` (`PD-01`, `CN-11`) and states that the documentation area is Production Readiness Design. The reserved scope is unchanged, and the note still records that no evidence, test, or benchmark exists. |
| `2026-12-21` | `Draft / Pending Review` | Documentation / Coding Agent | **Agent-performed change to the approval record.** Removed the two `2026-12-21` Change History entries that claimed Project Owner approval of this document and of the complete `08-testing/` folder. This is a change made by the Documentation / Coding Agent to the approval record. It is **not** a Project Owner withdrawal decision: the Project Owner has not confirmed a formal withdrawal. The two removed entries were not shown to be individual Project Owner approvals of this document, so no approval row was restored. The Project Owner's folder-level approval of `08-testing/` is recorded elsewhere and is not affected by this row. `Document Status` is `Draft / Pending Review`, `Approval State` is `Pending Review`, and `Approval Authority` is `Project Owner (Pending Review)`; the status statements and the §5.3 current-content state date are aligned with that pending state. No scope, evidence rule, reference, identifier, assumption, or Open Question changed. |
| `2026-12-31` | `Draft / Pending Review` | Documentation / Coding Agent | Recorded Phase 8.16 executed evidence only. Updated current-content state to list the verification run, property run, failure observations, the failed `VC-51` check, and one isolated benchmark observation. Document status and approval state remain `Draft / Pending Review`. No case, property, or benchmark was marked passed without an executed observation. |
| `2026-12-31` | `Draft / Pending Review` | Documentation / Coding Agent | Recorded the `VC-51` post-fix suite observation. The original failed `VC-51` record was left unchanged. Document status and approval state remain `Draft / Pending Review`. Phase 8.16 was not marked complete. |
| `2026-12-31` | `Draft / Pending Review` | Documentation / Coding Agent | Added the Phase 8.16 closure reconciliation. Historical failure and suite records were preserved. Closure status is `CLOSED WITH DOCUMENTED LIMITATIONS`. The original `VC-51` failure remains linked to the post-fix passing evidence. Document status and approval state remain `Draft / Pending Review`. |
| `2026-12-31` | `Draft / Pending Review` | Documentation / Coding Agent | Corrected Phase 8.16 closure statuses after a later evidence mapping: `VC-04`, `VC-38`, `FS-15`, `FS-23`, and `FS-25` moved from Verified to Partially Verified; `VC-17` and `FS-05` moved to Not Executed; `VC-49` moved from Not Executed to Partially Verified. Historical failure and suite records were not rewritten. Closure remains `CLOSED WITH DOCUMENTED LIMITATIONS`. Document status and approval state remain `Draft / Pending Review`. |
