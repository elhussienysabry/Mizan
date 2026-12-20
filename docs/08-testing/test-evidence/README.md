# MIZAN — Test Evidence Directory (Reserved)

## 1. Purpose

This directory is reserved for future test execution evidence: benchmark records, verification run records, and failure-scenario observations. It holds **no evidence today**. No test, benchmark, or verification run has been executed for this project, and nothing in this repository may be read as a test result.

This note exists because Git does not track an empty directory. The directory is created so the intended location is visible and so no result is ever written outside it.

## 2. Scope

**In Scope:**

- The intended content, entry format, and naming of a future evidence record.
- The rules that keep evidence separate from design.

**Out of Scope:**

- Any actual evidence. None exists.
- Test code, harnesses, generators, and datasets.
- Verdicts, approvals, and acceptance decisions.
- Retention periods and deletion rules, which remain open.

## 3. Status

| Attribute | Value |
| :--- | :--- |
| **Document Title** | MIZAN — Test Evidence Directory (Reserved) |
| **Document Path** | `docs/08-testing/test-evidence/README.md` |
| **Document Status** | `Approved` |
| **Approval State** | Approved |
| **Project Phase** | `Production Readiness Design` (baseline phase in `PD-01` / `CN-11` remains `Documentation and Discovery Phase`) |
| **Last Updated** | `2026-12-21` |
| **Authoring Role** | Documentation / Coding Agent (Draft) |
| **Approval Authority** | Project Owner (Approved) |
| **Content State** | Reserved — no evidence recorded |

This document is `Approved`. Approval applies to the document only: it approves no `[Proposed Decision]`, ADR, assumption, or Open Question inside it, and it asserts no executed test or benchmark.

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
| Evidence records | None |
| Executed tests | None |
| Executed benchmarks | None |
| Result files | None |

`[Verified Fact]` This table records the state on `2026-12-20`. It must be updated only with a real record.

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
| `2026-12-21` | `Approved` | Project Owner | Project Owner approval recorded. `Document Status` changed from `Draft / Pending Review` to `Approved`, and `Approval State` from `Pending Review` to `Approved`. The directory remains reserved and still holds no evidence or result. No `[Proposed Decision]` was approved by this act. |
