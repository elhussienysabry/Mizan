# MIZAN — Property-Based Testing Design

## 1. Purpose

This document defines the properties MIZAN must hold for all generated inputs, not only for selected examples. It answers four questions:

- Which statements are universal, so that one counterexample is a defect.
- Which invariant or requirement each property comes from.
- Which input dimensions a generator must vary.
- How an observed counterexample is judged.

This document does not restate the twelve domain invariants ([reconciliation-domain-model.md](../02-domain/reconciliation-domain-model.md) §9), does not repeat the named cases in [verification-case-catalogue.md](./verification-case-catalogue.md), and does not define test code, generator code, or parameters.

## 2. Scope

**In Scope:**

- The shape of a property and the evidence it must produce.
- The input dimensions a generator must vary.
- 23 properties across money and precision, canonical consistency, Conservative Matching, boundary outcomes, idempotency and persistence, run comparison, and validation.
- The limits of property-based verification.

**Out of Scope:**

- Example-based cases, which belong to the case catalogue.
- Failure-oriented scenarios, which belong to [failure-scenario-suite.md](./failure-scenario-suite.md).
- Performance measurement, which belongs to [benchmark-design.md](./benchmark-design.md).
- Generator implementation, random-seed algorithms, shrinking strategy, and file layout.
- Coverage targets, case counts, and pass rates.
- Any invented financial rule, threshold, or tolerance.

## 3. Status

| Attribute | Value |
| :--- | :--- |
| **Document Title** | MIZAN — Property-Based Testing Design |
| **Document Path** | `docs/08-testing/property-based-testing-design.md` |
| **Document Status** | `Approved` |
| **Approval State** | Approved |
| **Project Phase** | `Production Readiness Design` (baseline phase in `PD-01` / `CN-11` remains `Documentation and Discovery Phase`) |
| **Last Updated** | `2026-12-21` |
| **Authoring Role** | Documentation / Coding Agent (Draft) |
| **Approval Authority** | Project Owner (Approved) |

This document is `Approved`. Approval applies to the document only: it approves no `[Proposed Decision]`, ADR, assumption, or Open Question inside it, and it asserts no executed test or benchmark.

## 4. Context

`[Verified Fact]` Property-based testing is one of the five testing levels already named in MIZAN, with the purpose of verifying general invariants across generated inputs rather than selected examples ([testing-strategy-and-technical-verification.md](../06-technical-design/testing-strategy-and-technical-verification.md) §3). Hypothesis is an intended stack candidate (`PD-13`), not a mandatory decision, and this document names no framework.

`[Verified Fact]` The twelve domain invariants and the structural guarantees of the idempotency section are the natural source of properties ([reconciliation-domain-model.md](../02-domain/reconciliation-domain-model.md) §9; [reliability-and-recovery-design.md](../07-reliability-security/reliability-and-recovery-design.md) §5.2). A property here always cites its source; none is invented from a plausible-sounding rule.

`[Verified Fact]` **Labels used here.** `[Project Decision]` marks a requirement derived from an approved decision. `[Proposed Decision]` marks an unapproved proposal. `P-NN` is a document-local property label, not a `TC-NNN` identifier.

---

## 5. Main Content

### 5.1 Property Form and Evidence

`[Project Decision]` Every property is stated in one of three forms. The form decides what a counterexample proves.

| Form | Meaning | What a counterexample proves |
| :--- | :--- | :--- |
| **Universal** | For every generated input in the declared domain, the statement holds. | A defect against a declared structural rule. |
| **Implication** | If a declared condition holds, then the consequence holds. | A defect in the declared condition or in its enforcement. |
| **Preservation** | A value observed before an operation equals the value observed after it. | A defect against immutability or history preservation. |

`[Verified Fact]` Evidence for each property run must state: the generator domain, the property statement, the observed result, and, for a counterexample, the minimal input that reproduces it. A counterexample is never dismissed by narrowing the generator domain without recording why the excluded input is out of scope.

`[Verified Fact]` A property is checked only where the underlying rule is decided or structural. Where a rule is open, the property covers preservation and non-assertion, never the open classification itself.

### 5.2 Generator Input Dimensions

`[Project Decision]` A generator must be able to vary these dimensions. The list is a coverage obligation, not a parameter set.

| Dimension | What varies | Why it matters | Rule |
| :--- | :--- | :--- | :--- |
| **Amount shape** | Decimal places, magnitude, trailing zeros, negative and zero values | Exposes floating-point drift, rounding, and zero substitution | No invented precision limit is declared here |
| **Missing values** | Absent optional and required fields, truncated references, empty strings | Exposes fabricated values and empty-versus-unavailable confusion | Unavailable must stay distinguishable from empty (`PR-015`) |
| **Relationship shape** | `1:1`, `1:N`, `N:1`, plus unsupported groupings | Exposes collapsed or duplicated members | `PR-023` |
| **Duplicates** | Repeated rows, repeated events, repeated requests | Exposes silent deletion and second-write behaviour | `PR-039`, `PR-040` |
| **Candidate evidence** | Supporting, contradictory, insufficient, and ambiguous evidence | Exposes arbitrary selection and false confirmation | `PR-031`–`PR-034` |
| **Declared context** | Snapshot reference, rule/configuration version reference, identity definition reference, period context | Exposes context leakage between runs and comparisons | `PR-056`, `PR-059` |
| **Store availability** | Writes succeed, fail, or are unconfirmed | Exposes claims about unconfirmed persistence | reliability §5.8 |
| **Row order and file structure** | Row order, column order, file order | Exposes order-dependent identity and position-dependent matching | run-comparison §3.2.6 |

`[Verified Fact]` The generator never carries expected answers into the source data. Expected results come from an independent evaluation reference ([synthetic-data-generator-design.md](../06-technical-design/synthetic-data-generator-design.md) §6). **Independently derived** means computed by a separate route from the implementation under test: the expectation is not produced by the same matching, validation, or reporting logic, and it is never copied from system output. No framework, library, tool, or file format is required by this rule.

### 5.3 Money and Precision

| Property | Statement | Source | Input dimensions | Edge cases | Expected invariant | Verification approach |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `P-01` | Universal: for any generated set of `EGP` amounts, a total computed by MIZAN equals the exact decimal total of the same values. | `PR-027`, `PR-065`; [canonical-processing-design.md](../06-technical-design/canonical-processing-design.md) §4 | Amount shape | Values such as `0.1` and `0.2`; many decimal places; very large and very small values | No drift, no silent rounding, no zero substitution | Generate amount sets, run the reporting path, compare against an exact decimal reference computed independently |
| `P-02` | Universal: an amount value survives writing and reading with its decimal value unchanged. | `PR-005`, `PR-027` | Amount shape, missing values | Trailing zeros, `0.00`, maximum and minimum representable values | Round-trip equality of decimal value | Generate values, write, read back, compare exactly |
| `P-03` | Implication: if an amount is unavailable, it contributes to no total and is counted as missing. | `PR-005`, `PR-067` | Missing values | Missing required amount, partially specified amount, empty string | Unavailable is never `0` and never excluded silently | Generate records with and without amounts; assert totals and missing counts |
| `P-04` | Universal: no generated record outside `EGP` reaches a canonical financial value. | `PD-06`, `CN-01`; `PR-001` | Missing values, declared context | A non-`EGP` currency code, an unknown code, a blank code | Rejection or explicit out-of-scope condition; no conversion | Generate mixed currency codes; assert no converted value exists |

### 5.4 Canonical Consistency

| Property | Statement | Source | Input dimensions | Edge cases | Expected invariant | Verification approach |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `P-05` | Preservation: existing preserved source evidence and existing records are unchanged by any processing, failure, comparison, or review path. | invariant 2, `PR-006` | Row order, missing values, store availability | Failure mid-run; retry; comparison; review note | No modification, deletion, or repair of an existing record. The property does not forbid the legitimate creation of new derived records, outcomes, evidence packets, or comparison records. | Snapshot existing records before the operation; compare after each path; separately confirm that new records are additions and do not replace an earlier record |
| `P-06` | Universal: every canonical record traces to exactly one raw record and one source location. | `PR-048`, `PR-051` | File order, row order | Duplicate-looking rows; multiple files | One provenance link per canonical record, no orphan | Generate inputs, then check the provenance relation in both directions |
| `P-07` | Universal: the set of canonical records is a subset of the valid preserved raw records. | `PR-003`, `PR-004` | Missing values, row order | Mixed valid and invalid rows; a fully invalid file | No canonical record without a valid raw source | Compare record sets after a run |
| `P-08` | Implication: if two executions use the same declared input, the same rule/configuration version, and the same relevant declared processing configuration, then the canonical values produced are equal. | `PR-057`; testing strategy §2 determinism note | Row order, file order | Repeated rows, unusual but valid formatting | Same declared input, same declared version, same declared configuration, same structural result | Generate one input, run twice in separate runs, compare canonical values, not run identities |

`[Verified Fact]` `P-08` is conditional, not unconditional. It assumes the same declared input, the same rule/configuration version, and the same relevant declared processing configuration, including the same implementation context. It does not assert unconditional determinism, cross-environment reproducibility, or identical output after any dependency change, and it makes no correctness claim (invariant 9).

### 5.5 Conservative Matching Constraints

| Property | Statement | Source | Input dimensions | Edge cases | Expected invariant | Verification approach |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `P-09` | Implication: if a unit's evidence differs only in amount and date, then its disposition is never `Confirmed Match`. | `PR-029`, invariant 8 | Candidate evidence | Equal amount and equal date; near dates; equal amount with different references | No confirmation from amount or date alone | Generate pairs that agree only on amount and date; assert the disposition |
| `P-10` | Implication: if a unit is `Ambiguous Candidate`, then its Candidate Set is complete and no rank, score, or selected candidate is recorded. | `PR-031`, `PR-032`, invariant 8 | Candidate evidence | Two candidates; many candidates; identical candidates | Complete set, no selection field, no ordering used as authority | Generate ambiguous units; assert the recorded set equals the generated candidate set and that no selection attribute exists |
| `P-11` | Universal: the number of units reported as confirmed equals the number of units whose recorded disposition is `Confirmed Match`; ambiguous units are excluded from that count. | `PR-032`, `PR-066` | Candidate evidence, relationship shape | Mixed dispositions in one boundary | Counts match the recorded dispositions exactly | Compare reported counts against the disposition records |
| `P-12` | Universal: a unit's member records are all retained, and no member appears twice in one unit. | `PR-023`, `PR-016` | Relationship shape | `1:N` split, `N:1` grouping, a member of one record | Members match the generated composition | Generate relationships; compare the recorded composition with the generated one |
| `P-13` | Implication: if an authorization has no capture, then no outcome states capture, settlement, or bank receipt, and no outcome states the order is unpaid. | `PR-009`, invariant 3 | Candidate evidence, missing values | Authorization-only record; authorization with a later void | No downgrade of evidence into a conclusion | Generate authorization-only inputs; inspect the recorded statements |

`[Verified Fact]` `P-09` and `P-10` are the negative safety properties of Conservative Matching. A passing success path does not verify them; only a generated counterexample attempt does.

### 5.6 Boundary Outcome Invariants

`[Verified Fact]` **Four populations stay distinct in this section.** Eligible units are the declared population. Evaluated units are those whose boundary evaluation completed. Unevaluated units are eligible units whose evaluation did not complete. Recorded dispositions are what was actually written. `P-14` counts against the evaluated population only, and `P-15` keeps the unevaluated part free of dispositions. No property in this section requires the eligible population to equal the evaluated population.

`[Verified Fact]` Stage-level processing outcomes for eligible source records are a separate dimension from boundary dispositions (invariant 11). They are covered by `VC-48` in [verification-case-catalogue.md](./verification-case-catalogue.md) §5.5 and are not folded into `P-14`–`P-16`, which govern boundary dispositions only.

| Property | Statement | Source | Input dimensions | Edge cases | Expected invariant | Verification approach |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `P-14` | Universal: every unit in the **evaluated** population has exactly one disposition from the three declared values. | `PR-021`, invariant 11 | Relationship shape, candidate evidence | A unit that could fit two dispositions; a run with an unevaluated remainder | Exactly one disposition per evaluated unit, and the recorded dispositions equal the evaluated population, not the eligible population | Generate a boundary population with an evaluated part and an unevaluated part; assert one disposition per evaluated unit, and assert the recorded disposition count equals the evaluated count and not the eligible count |
| `P-15` | Universal: a unit that was not evaluated has no disposition, and is never counted as `Unmatched / Exception`. | `PR-021`, `PR-064`, invariant 11 | Store availability, candidate evidence | Early stop; failed boundary; interrupted run | No fabricated outcome, no fabricated count | Generate an incomplete run; assert dispositions exist only for evaluated units |
| `P-16` | Implication, checked against the approved domain model: `Confirmed Match` is associated with a Match Group, `Ambiguous Candidate` with a Candidate Set, and `Unmatched / Exception` with neither. | invariant 11, `PR-035` | Relationship shape, candidate evidence | Disposition with an empty evidence shape | Shape and disposition agree in every case; the property asserts no other mandatory relationship between a disposition and any record kind | Generate outcomes; assert the three stated relations and nothing further |

### 5.7 Idempotency and Persistence

| Property | Statement | Source | Input dimensions | Edge cases | Expected invariant | Verification approach |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `P-17` | Preservation: after a second run over the same snapshot and rules, every record of the first run is unchanged. | `PR-058`, `PR-059`, invariant 2 | Declared context, row order | Identical inputs; inputs with one added file | Prior outcomes, conditions, and evidence unchanged | Read the records of the first run before and after the second run, compare |
| `P-18` | Preservation: a repeated identical execution request never changes an existing run's snapshot binding, rule binding, or outcomes. | `PR-057`, `PR-058` | Declared context, duplicates | Immediate repeat; repeat after a failure | Existing run unchanged | Read the run record before and after the repeat, compare |
| `P-19` | Universal: no preserved evidence, outcome, condition, or audit record can be modified or deleted through a reachable application capability. | `PR-006`, invariant 2; [security-design.md](../07-reliability-security/security-design.md) §5.4 | Store availability | Attempted update, attempted delete, attempted overwrite on re-import | Every such attempt is refused and writes nothing | Enumerate reachable operations, attempt each against generated records, assert no change |

`[Verified Fact]` `P-19` verifies the application capability boundary only. It makes no tamper-proofing claim: direct database or host access remains a documented limitation (security §5.4).

### 5.8 Run Comparison Identity and Classification

| Property | Statement | Source | Input dimensions | Edge cases | Expected invariant | Verification approach |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `P-20` | Implication: if the anchor record and its reference are unchanged and the counter-side composition differs, then both outcomes share one identity and are classified `Regrouped`, not one `Added` plus one `Dropped`. | `PR-060`, `PR-061`; [run-comparison-design.md](../06-technical-design/run-comparison-design.md) §3.2.2, §3.3 | Relationship shape | `1:1` to `1:N`; `N:1` to `1:1`; a member added or removed | Stable identity, one `Regrouped` item | Generate two runs whose composition differs but whose anchor is fixed, then compare |
| `P-21` | Universal: each identity in scope receives exactly one classification, and the per-boundary counts equal the number of items. | run-comparison §3.3, §3.4.1 | Candidate evidence, relationship shape | An identity that could qualify for two classifications | One classification per identity; counts match items | Compare generated runs, then assert uniqueness of identity and count equality |
| `P-22` | Universal: reversing the ordered pair mirrors `Added` and `Dropped`. | run-comparison §3.1.1, §3.5.2 | Declared context | A pair with `Added` and `Dropped` outcomes present | `Added` and `Dropped` are mirrored; no symmetry claim is made for `Changed`, `Regrouped`, or `Unchanged` | Compare a pair in both orders and compare the `Added` and `Dropped` classifications only |

### 5.9 Validation Properties

| Property | Statement | Source | Input dimensions | Edge cases | Expected invariant | Verification approach |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `P-23` | Universal: accepted rows plus rejected rows plus structurally unreadable rows equals the supplied row population, and every rejected row is still preserved. | `PR-003`, `PR-004`, `PR-044` | Missing values, file structure, row order | Header-only file; fully invalid file; one invalid row among many | No row disappears without being counted | Generate files, run ingestion, reconcile the counts and the preserved rows |

### 5.10 Anti-Properties

`[Project Decision]` Some statements must **never** hold. They are stated as forbidden properties, because a generator that satisfies them indicates a defect.

| Forbidden property | Why it must fail |
| :--- | :--- |
| "For some input, an ambiguous unit is confirmed." | Violates invariants 8 and `PR-031` |
| "For some input, an unevaluated unit is counted as `Unmatched / Exception`." | Fabricates a financial outcome (invariant 11) |
| "For some input, a preserved record changes after processing." | Violates invariant 2 |
| "For some input, a failed operation is reported as successful." | Violates reliability §5.1 objective 2 |
| "For some input, a claimed durable record does not exist." | Fabricates evidence (reliability §5.8) |
| "For some input, a comparison result changes a disposition." | Violates run-comparison §3.4.3 |

### 5.11 Limits of Property-Based Verification

`[Verified Fact]` Property-based testing proves a statement only for the generated domain. It does not prove:

- that a passing property means a financial conclusion is correct (invariants 9 and 10);
- that the generator domain covers real-world input, since all data is synthetic (`PD-08`, `CN-03`) and dataset shapes remain open (`OQ-005`);
- that an open business rule is decided; a property on an open rule checks preservation only;
- that any property has been executed: no generator, test, or result exists in this repository.

---

## 6. Assumptions and Open Questions

- `[Assumption]` Each property can be checked against declared contracts and the provisional domain model, with no new field or table.
- `[Assumption]` An independent evaluation reference exists for every generated scenario, so properties are never checked against the logic under test.
- `[Open Question][OQ-004]` Matching rules, tolerances, and ambiguity criteria stay open. `P-09`–`P-13` check preservation and non-assertion; they assert no tolerance.
- `[Open Question][OQ-005]` Dataset shapes and volumes stay open. The generator domain is declared per property, not fixed here.
- `[Open Question]` Repeated-request handling stays open. `P-18` asserts non-alteration only.
- `[Open Question][OQ-012]`, `[Open Question][OQ-014]` Component kinds and fee parameters stay open. No property asserts a component classification.

### 6.1 Upstream Traceability

No new identifier is introduced.

| This Document | Product Requirement | Business Requirement | Decision |
| :--- | :--- | :--- | :--- |
| §5.1 Property form, §5.11 limits | `PR-050`, `PR-070` | `BR-022` | — |
| §5.2 Generator input dimensions | `PR-069` | `BR-001`, `BR-018` | — (`OQ-005`) |
| §5.3 Money and precision | `PR-005`, `PR-027`, `PR-065` | `BR-008` | `ADR-005` (Recorded) |
| §5.4 Canonical consistency | `PR-003`, `PR-048`, `PR-057` | `BR-002`, `BR-020` | `ADR-004`, `ADR-005` (Recorded) |
| §5.5 Matching constraints | `PR-023`, `PR-029`–`PR-032`, `PR-066` | `BR-013`, `BR-014` | `ADR-005` (Recorded) |
| §5.6 Boundary outcome invariants | `PR-021`, `PR-035`, `PR-064` | `BR-001` | — |
| §5.7 Idempotency and persistence | `PR-006`, `PR-057`–`PR-059` | `BR-018` | `ADR-006` (Accepted) |
| §5.8 Run comparison identity and classification | `PR-060`, `PR-061` | `BR-018` | `ADR-010` (Proposed) |
| §5.9 Validation properties | `PR-003`, `PR-004`, `PR-044` | `BR-015` | `ADR-004` (Recorded) |

---

## 7. References

- [DOCUMENTATION_STANDARDS.md](../DOCUMENTATION_STANDARDS.md)
- [verification-case-catalogue.md](./verification-case-catalogue.md)
- [failure-scenario-suite.md](./failure-scenario-suite.md)
- [benchmark-design.md](./benchmark-design.md)
- [testing-strategy-and-technical-verification.md](../06-technical-design/testing-strategy-and-technical-verification.md)
- [reconciliation-domain-model.md](../02-domain/reconciliation-domain-model.md) §9
- [conservative-matching-rules.md](../02-domain/conservative-matching-rules.md)
- [canonical-processing-design.md](../06-technical-design/canonical-processing-design.md)
- [matching-engine-design.md](../06-technical-design/matching-engine-design.md)
- [reconciliation-execution-design.md](../06-technical-design/reconciliation-execution-design.md)
- [persistence-and-run-management-design.md](../06-technical-design/persistence-and-run-management-design.md)
- [run-comparison-design.md](../06-technical-design/run-comparison-design.md)
- [synthetic-data-generator-design.md](../06-technical-design/synthetic-data-generator-design.md)
- [reliability-and-recovery-design.md](../07-reliability-security/reliability-and-recovery-design.md)
- [security-design.md](../07-reliability-security/security-design.md)
- [product-requirements.md](../03-product/product-requirements.md)

---

## 8. Change History

| Date | Status | Author | Summary |
| :--- | :--- | :--- | :--- |
| `2026-12-20` | `Draft / Pending Review` | Documentation / Coding Agent | Review remediation. `P-05` is now scoped to preservation of existing source evidence and existing records, and states that legitimate creation of derived records, outcomes, evidence packets, and comparison records is not forbidden. `P-08` is stated as an implication conditioned on the same declared input, rule/configuration version, and relevant declared processing configuration, with an explicit note that unconditional and cross-environment determinism are not claimed. `P-16` is verified against the three relations of the approved domain model and asserts no further mandatory relationship. The independent-evaluation-reference rule now defines "independently derived" without requiring a framework, library, or format. No property added, no identifier changed, no approval state changed. |
| `2026-12-20` | `Draft / Pending Review` | Documentation / Coding Agent | Initial creation of the Property-Based Testing Design. Defines three property forms with their evidence rules, eight generator input dimensions, and 23 document-local `P-NN` properties across money and precision, canonical consistency, Conservative Matching constraints, boundary outcome invariants, idempotency and persistence, run comparison identity and classification, and validation. Adds a forbidden-property list and states the limits of property-based verification, including that no execution is claimed. Properties assert no tolerance, threshold, fee, or open rule. No new identifier, Open Question, ADR status, or approval state changed. |
| `2026-12-21` | `Approved` | Project Owner | Project Owner approval recorded. `Document Status` changed from `Draft / Pending Review` to `Approved`, and `Approval State` from `Pending Review` to `Approved`. `P-14` was verified and now counts dispositions against the evaluated population, with the statement, expected invariant, and approach expressing the same rule, and the four populations kept distinct in §5.6. No property, identifier, decision, assumption, or Open Question changed, and no `[Proposed Decision]` was approved by this act. No test was executed. |
| `2026-12-21` | `Approved` | Documentation / Coding Agent | Phase 08 remediation. `P-22` now claims only that reversing the ordered pair mirrors `Added` and `Dropped`, with no symmetry claim for `Changed`, `Regrouped`, or `Unchanged`. The row-order generator dimension now cites the forbidden-pairing-inputs section, §3.2.6. The incorrect `OQ-006` reference was removed from the `P-18` note without a substitute Open Question. §5.6 now points stage-level processing outcomes for eligible source records to the new catalogue case `VC-48`. No property added or removed, no identifier changed, no approval state changed, and no test was executed. Project Owner re-review is required. |
| `2026-12-21` | `Approved` | Documentation / Coding Agent | Phase 08 final review remediation. Rechecked `P-18` and `P-22` after the catalogue and failure-suite corrections. No property statement, identifier, or note required a change: `P-18` remains limited to non-alteration of the existing run and makes no interaction Open Question attribution, and `P-22` remains limited to mirrored `Added` and `Dropped` classifications. No content change was required; no identifier or approval metadata changed, and no test was executed. Project Owner re-review is required. |
| `2026-12-21` | `Approved` | Documentation / Coding Agent | Records the Project Owner's folder-level approval of the complete `08-testing/` folder, given on `2026-12-21`, as the reason the earlier remediation rows no longer carry a pending-re-review qualifier. Author corrected: this row was written by the Documentation / Coding Agent and was previously signed `Project Owner`. It records a folder-level approval. It is not an individual Project Owner approval of this document's current revision, and no revision of this document is approved by it. No property, identifier, decision, assumption, or Open Question changed, and no test or benchmark was executed. |
| `2026-12-29` | `Approved` *(revision pending re-review)* | Documentation / Coding Agent | Phase 8.8 consistency sweep. Corrected active `ADR-006` and `ADR-007` status references to Accepted. No decision, rule, Open Question, or approval status changed. |
