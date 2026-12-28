# ADR-011 Final Consistency Review — Inspection Report

**Scope:** inspection only. No files were modified. No code, migration, test, or Git state was changed.
**Date:** 2026-12-28

This report covers the four requested inspection areas across the 16 amended documents.

---

## 1. Historical Provenance Policy

### What the approved schema requires

`ADR-011` and the physical design column row agree:

- `disposition_provenance` is `NOT NULL`.
- No server default.
- `CHECK` restricted to `caller_declared` and `engine_evaluated`.

This is recorded consistently in:
- `architecture-decisions.md` ADR-011 Decision
- `physical-database-design.md` §3.2.3 column row
- `physical-database-design.md` §5 constraints table
- `data-contracts-and-schemas.md` Boundary Outcome Contract
- `matching-engine-design.md` §4.1 value table

So the schema statements are mutually consistent.

### What the documentation says about historical rows

`physical-database-design.md` §9.1 records a historical data policy with four situations:

1. Evaluated outcome with an establishing evaluation record → label `engine_evaluated` from that record.
2. Outcome with an establishing declaration record → label `caller_declared` from that record.
3. Outcome whose origin cannot be established → do not label it and do not guess; retain the row unlabeled with an explicit marker, **or stop the migration and report**.
4. Environment with no outcome rows → add the column `NOT NULL` with no default; no backfill needed.

It also says:
- Historical provenance is never inferred.
- The choice between "retain unlabeled with a marker" and "stop and report" for unestablished rows is a Project Owner decision at the time such rows exist.
- This document records both as safe and selects neither in advance.

### Consistency finding

The schema and the historical policy are **operationally consistent**, with one wording gap.

The schema forbids a third value and forbids inference. The policy forbids guessing and forbids inventing provenance. That alignment is correct.

The gap is that the §9.1 table does not yet state the consequence in schema-enforcing terms for the "stop and report" path. For a `NOT NULL` column with no server default, you cannot finish the migration by inserting unlabeled rows and then leave them `NULL`. So "retain the row unlabeled" is only possible as a controlled pre-migration state for those rows, not as a post-migration state inside a `NOT NULL` column. As written, the table mixes two safe actions that are not both valid after the column is `NOT NULL` with no default.

### Recommended precise wording

Keep the approved schema exactly as approved. Change the §9.1 wording so it does not imply a `NULL` post-migration state and does not imply a third value.

Recommended replacement for the §9.1 situation table and surrounding text:

> Historical provenance is never inferred. A row may be labeled `engine_evaluated` only when a completed evaluation record establishes it. A row may be labeled `caller_declared` only when an explicit declaration record establishes it. The disposition value, the presence of a reason code or unresolved marker, a match group or candidate set, an evidence packet, a table name, or a repository method never establishes provenance.
>
> When `disposition_provenance` is added as `NOT NULL` with no server default, every existing row must already have a permitted value before the constraint is enforced. The migration therefore does one of the following for any pre-existing outcome row whose origin cannot be established from an establishing record:
>
> - stop before enforcing the `NOT NULL` constraint, report the affected rows, and defer labeling to the Project Owner; or
> - establish provenance for each affected row from an establishing record where one exists, and stop-and-report for the remainder.
>
> Do not infer provenance, do not add a third value, and do not silently backfill. If an environment holds no outcome rows, no backfill is needed; the column is added `NOT NULL` with no default.

This preserves the approved schema and the approved "never infer" rule, and it makes the migration consequence explicit instead of leaving "retain unlabeled" open to misreading.

---

## 2. Run Comparison — Provenance Mismatch

### What was inspected

- `run-comparison-design.md` §3.3, §3.4.1, §3.4.2, §3.4.3, §3.8
- `physical-database-design.md` §3.2.2 comparison structures
- `reconciliation-domain-model.md` §6.4.6 and invariant 9
- `verification-case-catalogue.md` `VC-53` and coverage map

### Findings

**An uncompared group already supports this classification.**
`run-comparison-design.md` §3.4.1 already lists `Provenance Mismatch` as one of the uncompared groups, alongside `Unidentifiable`, `Collision`, and `Anchor Side Mismatch`. This group is declared as an explicit declared limitation in §3.4.1 and §3.4.2, not as a new difference classification.

**Both outcome references and both provenance values can be retained.**
§3.4.1 comparison item carries:
- `baseline_outcome_id` / `target_outcome_id` (nullable, both-or-neither)
- `baseline disposition_provenance` value
- `target disposition_provenance` value

The provenance values live on the referenced outcome rows in `physical-database-design.md` §3.2.3. The comparison item references both outcomes and carries both provenance values. No extra column is needed.

**No financial change classification is emitted.**
§3.3 has an explicit rule: when the baseline and target outcomes of a resolved identity hold different provenance values, the pair is not classifiable; it is reported in the `Provenance Mismatch` uncompared group. No `Changed Outcome`, `Regrouped Outcome`, `Unchanged`, `Added`, or `Dropped` item is produced for that identity.

§3.4.3 and §3.8 confirm: comparison results are not financial discrepancies, are not boundary dispositions, and must not imply a financial change. A provenance-only difference describes who produced each row, not a financial change.

**The declared limitation is preserved.**
§3.3, §3.4.1, and §3.8 record this as an explicit declared limitation, not a refusal and not an unhandled case. `VC-53` verifies that behavior.

### Consistency finding

The existing Run Comparison model **already represents this case** without introducing any new result category, new column, new uncompared group, or new rule.

So:

- No undocumented result category is needed.
- No new uncompared group needs to be invented.
- No new comparison item field needs to be invented.
- No financial change classification is emitted for provenance-only differences.

**No architectural change is required to represent Provenance Mismatch.** The model already supports it.

The one residual is interpretive, not structural: `VC-53` and §3.3 are consistent, but the implementation must still ensure that the uncompared group is presented as "not comparable on provenance" and never as "no differences". That is a presentation/verification concern, already named in the design and in `VC-38` style refusal language. It does not require a new architecture decision for representation.

---

## 3. Cross-document Consistency

I checked the nine requested themes across all 16 amended files.

### 3.1 Provenance values and meanings

Consistent everywhere:
- Two values only: `caller_declared`, `engine_evaluated`.
- `caller_declared`: external caller supplied the disposition; no matching evaluation implied.
- `engine_evaluated`: MIZAN engine produced the disposition by evaluating the unit under the run's bound rule version.

Sources:
- `architecture-decisions.md` ADR-011 Decision
- `matching-engine-design.md` §4.1
- `physical-database-design.md` §3.2.3 and §6.1 lineage row
- `data-lineage-and-provenance.md` §4.1, §6.1, §14.2
- `reconciliation-execution-design.md` §1.2, §2 step 7, §5, §6
- `reconciliation-domain-model.md` §6.4.1, §6.4.4, invariant 13
- `conservative-matching-rules.md` §8 opening, guardrail 13

No document introduces a third value or a different meaning.

### 3.2 One outcome per unit

Consistent everywhere:
- `physical-database-design.md` §3.2.3 `UQ (run_id, comparison_unit_id)` on `boundary_outcome.comparison_unit_id`, and the §4.2 immutability statement.
- `physical-database-design.md` §4.2 one-outcome-per-unit Project Decision.
- `reconciliation-domain-model.md` §6.4.4 and invariant 11.
- `matching-engine-design.md` §2 step 6 and §4.1 reads.
- `reconciliation-execution-design.md` §5.
- `data-lineage-and-provenance.md` §4.1, §6.1.

One outcome per `(run_id, comparison_unit_id)` is preserved across all documents.

### 3.3 No outcome conversion

Consistent everywhere:
- `physical-database-design.md` §4.2: a `caller_declared` outcome is never replaced, mutated, or converted into an `engine_evaluated` outcome; a later evaluation needs a new run and its own unit.
- `matching-engine-design.md` §4.1: "Can a declared outcome be replaced by a later evaluation of the same unit? No."
- `reconciliation-domain-model.md` §6.4.4, invariant 13.
- `conservative-matching-rules.md` guardrail 13.

### 3.4 Declared composition semantics

Consistent everywhere:
- `matching-engine-design.md` §4.1: a `caller_declared` outcome may carry a disposition-aligned Match Group or Candidate Set; that composition is declared; it does not establish evaluation, evidence sufficiency, or coverage.
- `physical-database-design.md` §3.2.3: a `caller_declared` outcome may carry a disposition-aligned group or candidate set; that composition is declared, not evaluated.
- `data-lineage-and-provenance.md` §6.1.
- `reconciliation-execution-design.md` §5.

No document implies that declared composition becomes evaluated.

### 3.5 Evaluated coverage and KPI-002

Consistent everywhere:
- `matching-engine-design.md` §4.1: only `engine_evaluated` outcomes count as evaluated coverage or confirmed-match counts; declared outcomes are reported in their own group.
- `reconciliation-domain-model.md` §6.4.1, §6.4.4, invariant 13.
- `conservative-matching-rules.md` §8.1: Confirmed Match counts toward match coverage / KPI-002; a `caller_declared` outcome is not that.
- `verification-case-catalogue.md` `VC-51`.
- `data-lineage-and-provenance.md` §6.2.

The documents do not redefine KPI-002; they preserve the existing coverage semantics and exclude `caller_declared` from evaluated coverage.

### 3.6 Matching Run comparison behavior

Consistent everywhere:
- `matching-engine-design.md` §6.1: this engine produces dispositions; it does not compare runs.
- `run-comparison-design.md` §3.3, §3.4.1, §3.8: different provenance is never a `Changed Outcome`; it is a `Provenance Mismatch` uncompared group with an explicit declared limitation.
- `physical-database-design.md` §7.2: provenance is not a classification input; a pair with different provenance is never classified as `changed`.
- `data-flow-and-processing-architecture.md` §3.K and §3.H.
- `verification-case-catalogue.md` `VC-53`.

### 3.7 Historical provenance policy

Consistent everywhere:
- `physical-database-design.md` §9.1.
- `data-lineage-and-provenance.md` §4.2, §6.1, §6.2, §11.2, §14.2.
- `reconciliation-domain-model.md` invariant 13.
- `conservative-matching-rules.md` guardrail 13.
- `verification-case-catalogue.md` `VC-50`.

All documents say provenance is never inferred, and they agree that the inspected databases hold no outcome rows.

The only inconsistency is the wording gap in §9.1 already noted in Section 1 of this report. It is a wording problem, not a model contradiction.

### 3.8 Migration requirements

Consistent everywhere:
- `physical-database-design.md` §3.2.3, §4.2, §5, §9.1, §10.
- `data-contracts-and-schemas.md` Boundary Outcome Contract and §3.1 note.
- `architecture-decisions.md` ADR-011 Decision and Consequences.
- `delivery-roadmap-and-milestones.md` Stage 4 exit condition and Milestone D.

All documents agree:
- Add `disposition_provenance`, `NOT NULL`, no server default, `CHECK` in `caller_declared` / `engine_evaluated`.
- Provenance comes from the code path, not from a user role.
- A repository insertion method alone never implies `engine_evaluated`.
- Implementation is not authorized by the amendment.

`data-contracts-and-schemas.md` §3.1 also carries the separate-issue note about `boundary_outcome_member`, preserved as requested and not fixed.

### 3.9 ADR-011 status and dependencies

Consistent everywhere:
- `architecture-decisions.md`: ADR-011 status `Accepted`; containing document stays `Draft / Pending Review`; dependency map node K with edges H-->K, I-->K, F-->K, J-->K.
- `DOCUMENTATION_INDEX.md` §5.C.4 accepted-decision row and §5.C.6 amendment record.
- All amended documents that cite ADR-011 mark it `Accepted`.

No document accidentally promotes ADR-011 to `Approved` at document level, and no document silently changes the containing document status.

### Cross-document summary

The 16 files are consistent on the approved model. The only confirmed wording inconsistency is the §9.1 historical-row handling text, which does not yet make the `NOT NULL` / no-default migration consequence explicit for unestablished rows.

---

## 4. Final Output

### 4.1 Confirmed inconsistencies

Two confirmed points, both documentation wording, not model contradictions:

1. **Primary wording inconsistency — `physical-database-design.md` §9.1.**
   The approved schema is `NOT NULL` with no server default. The §9.1 table lists "retain the row unlabeled with an explicit marker" as a safe handling for unestablished rows, alongside "stop the migration and report". Those two are not both valid once the column is `NOT NULL` with no default, because an unlabeled row cannot remain `NULL` after the constraint is enforced. The approved rule "do not infer provenance" is intact, but the migration-consequence wording is imprecise.

2. **Secondary documentation traceability note — not an inconsistency, but a missing cross-reference worth noting.**
   The separate `boundary_outcome_member` issue is preserved in `data-contracts-and-schemas.md` §3.1 as requested. It is correctly not fixed, and no file is inconsistent with it. This is a recorded open inconsistency, not a new one.

No file contradicts the approved two-value model, the one-outcome-per-unit rule, the no-conversion rule, the declared-composition rule, the evaluated-coverage exclusion, or the provenance-mismatch handling.

### 4.2 Exact sections requiring wording corrections

Only one section needs a wording correction for consistency with the approved schema:

- **`physical-database-design.md` §9.1 Historical Data Policy for Outcome Provenance**, specifically:
  - the situation table row that says "Retain the row unlabeled with an explicit marker, or stop the migration and report"
  - the surrounding text that treats "retain unlabeled" as a post-migration option without stating how that coexists with `NOT NULL` and no default.

Recommended replacement is given in Section 1.3 of this report. It preserves every approved rule: `NOT NULL`, no default, two values only, never infer, stop-and-report for unestablished rows, no backfill where no rows exist, and the Project Owner decision on the unestablished-row path.

No other section needs correction for internal consistency. In particular:

- `architecture-decisions.md` ADR-011 is internally consistent.
- `physical-database-design.md` §3.2.3, §4.2, §5, and §10 are consistent with §9.1 once §9.1 wording is tightened.
- `run-comparison-design.md` §3.3, §3.4.1, §3.4.2, and §3.8 are already self-consistent for provenance mismatch.
- `verification-case-catalogue.md` `VC-50`–`VC-53` are consistent with the design documents.

### 4.3 Whether ADR-011 is internally consistent

Yes. ADR-011 is internally consistent across the 16 amended documents.

The decision, schema, lineage, execution, matching, domain model, conservative matching guardrails, Run Comparison behavior, verification cases, delivery roadmap, and documentation index all agree on:

- two provenance values,
- provenance from the code path,
- no inference,
- one outcome per unit,
- no conversion,
- declared composition staying declared,
- evaluated coverage excluding `caller_declared`,
- Run Comparison never classifying provenance differences as `Changed Outcome`,
- historical provenance never inferred,
- and implementation not authorized by the amendment.

The single wording gap in §9.1 does not invalidate the decision; it only needs the tightening above to read consistently with the approved `NOT NULL` / no-default constraint.

### 4.4 Whether Phase 8.3 can proceed without further architectural decisions

Phase 8.3 implementation is still blocked by the correct guardrails, but **not by any new inconsistency found in this review**.

What is satisfied now:
- The provenance model is documented and internally consistent.
- The column requirement is defined: `NOT NULL`, no server default, `CHECK` in `caller_declared` / `engine_evaluated`.
- The migration constraint is defined: provenance is never inferred; unestablished rows stop-and-report; no backfill where no rows exist.
- The Run Comparison model already represents provenance mismatch without a new result category.
- The declared-outcome use case and bulk repository method are already described at the design level.

What still blocks or conditions Phase 8.3:

- The Project Owner must review and approve the documentation amendment, including the §9.1 wording correction above, before implementation starts. That is the approval gate, not an architecture gap.
- `ADR-006` (PostgreSQL) and `ADR-007` (Python/Polars) remain `Proposed`. Any persistence or processing code still waits on those technology decisions, per the delivery roadmap gates.
- `OQ-004`, `OQ-006`, and the other preserved Open Questions remain open. Phase 8.3 can implement the declared-outcome recording path and the provenance column without resolving them, but it must not invent matching rules, interaction surfaces, or evaluation behavior from them.

So: **Phase 8.3 can proceed on the provenance and declared-outcome work without a new architectural decision**, provided the documentation amendment is approved and the relevant technology gates are resolved for the code that touches them. The only required documentation fix before implementation is the §9.1 wording tightening.

### 4.5 Any required separate design decisions

One separate design decision is still required, and it is already correctly recorded as a separate issue rather than fixed:

- **`boundary_outcome_member` mapping inconsistency in `data-contracts-and-schemas.md` §3.1.**
  The Boundary Outcome Contract maps to a `boundary_outcome_member` relation that does not exist in the physical design or the current migration. This is already recorded as a separate issue and left unresolved, as requested. It does not block the provenance amendment. It only needs a future decision on whether the contract should reference the existing `comparison_unit_member` model, a new member model, or a different contract wording.

No other separate design decision is required by this review.

---

## Summary

- **Confirmed inconsistencies:** one wording issue in `physical-database-design.md` §9.1 only.
- **Exact sections requiring wording corrections:** `physical-database-design.md` §9.1 historical data policy.
- **ADR-011 internally consistent:** yes, across all 16 amended files.
- **Phase 8.3 can proceed without further architectural decisions:** yes for the provenance and declared-outcome work, conditional on Project Owner approval of the amendment (including the §9.1 wording fix) and on the existing technology gates for any code that depends on them.
- **Required separate design decisions:** only the already-recorded `boundary_outcome_member` contract mapping issue in `data-contracts-and-schemas.md` §3.1; no new one is needed.

No files were modified in this review.
