# Phase 8.3 Implementation Plan — Boundary Outcome Provenance

**Status:** plan only. No code, migration, test, or Git change was made for this document.
**Prepared by:** Senior Data Engineer and Software Architect review
**Date:** 2026-12-28

This plan describes what Phase 8.3 can implement safely, what it must not touch, and what still blocks it. It is grounded in:

- `docs/04-architecture/architecture-decisions.md` ADR-011 (Accepted)
- the ADR-011 consistency review at `docs/review/adr-011-consistency-review.md`
- the approved documentation amendment across 16 files
- the current `src/mizan` application, domain contracts, persistence repository, models, and migration `20261228_0004`
- the existing use-case surface for matching: `create_matching_run` and `record_declared_comparison_units`

---

## 1. Findings from Inspection

### 1.1 What already exists

- **`BoundaryOutcome` is persisted**, but without provenance.
  - Model: `src/mizan/infrastructure/database/models/matching.py` `BoundaryOutcome`
  - Migration: `src/mizan/infrastructure/database/migrations/versions/20261228_0004_matching_persistence.py`
  - Current columns: `boundary_outcome_id`, `matching_run_id`, `comparison_unit_id`, `boundary`, `disposition`, `reason_code`, `unresolved_marker`, `recorded_at`
  - Current constraints include the one-outcome-per-unit unique constraint `uq_boundary_outcome_run_unit` and the disposition CHECK with `DISPOSITION_VALUES`.
- **Caller-declared comparison units can already be recorded.**
  - Use case: `src/mizan/application/use_cases/record_comparison_units.py`
  - This records *structure only*. It does not record outcomes.
- **Outcome recording exists for evaluated outcomes only.**
  - Repository method: `MatchingRepository.record_boundary_evaluation(...)`
  - This builds `BoundaryOutcome` from `BoundaryEvaluation` and writes the outcome plus the disposition-allowed composition (`match_group` or `candidate_set`).
  - It does **not** set provenance today. It also asserts one outcome per unit by checking `existing_outcome`.
- **Domain contract `BoundaryOutcome` has no provenance field yet.**
  - `src/mizan/domain/matching/contracts.py`
  - Today it carries `boundary_outcome_id`, `run_id`, `boundary`, `disposition`, `reason_code`, `unresolved_marker`.

### 1.2 What Phase 8.3 must add, not mutate

- A stored provenance field with exactly two values:
  - `caller_declared`
  - `engine_evaluated`
- The field is `NOT NULL`, has no server default, and is CHECK-restricted to those two values.
- A new use case / command and repository path for *caller-declared outcome recording*.
- A provenance accounting rule: the application code path sets provenance; no existing field absorbs it.

### 1.3 What the approved model already forbids

- Do not convert existing rows between provenance types.
- Do not store provenance from a user role.
- Do not let the repository insertion method alone imply `engine_evaluated`.
- Do not emit `Changed Outcome` for mixed-provenance Run Comparison cases.

---

## 2. Scope

### 2.1 In scope

#### 2.1.1 Schema and migration

- Add `disposition_provenance` to `boundary_outcome`.
- This field is mandatory: no valid `BoundaryOutcome` may exist without provenance.
- CHECK constraint on exactly the two approved values only: `caller_declared` and `engine_evaluated`, with no server default.
- Migration guard for historical rows: do not assume any historical provenance source exists. Do not perform automatic, inferred, or invented backfills. If existing rows cannot be established through an explicitly approved and identifiable source, abort and report `found_set` and `found_set_ids`.
- Do not infer provenance from the presence of outcomes, dispositions, reasons, markers, or compositions.
- Downgrade path that can remove the column when needed.

#### 2.1.2 Domain contracts

- Add `ProvenanceSource` to the matching domain contracts.
- Add `disposition_provenance` to `BoundaryOutcome`.
- Add provenance validation to `BoundaryOutcome.__post_init__`.
- Do not add optional provenance to `BoundaryEvaluation` without a clear domain justification.

#### 2.1.3 Repository

- Update `record_boundary_evaluation` so the application/domain constructs the provenance-bearing `BoundaryOutcome`; the repository persists the explicit value. The repository must not hardcode or infer `engine_evaluated`.
- Add a new repository path for *caller-declared outcome recording*.
- Keep the one-outcome-per-unit invariant as a persistence-level assertion, not a soft guideline.

#### 2.1.4 Application use cases / commands

- Add a new backend command or use case for caller-declared outcome recording. Do not expose this as a user-facing interaction.
- Request contract should carry:
  - `matching_run_id`
  - one or more declared outcomes, each with:
    - `comparison_unit_id`
    - `disposition`
    - `reason_code` or `unresolved_marker`
    - `disposition_provenance = caller_declared` by construction
    - optional disposition-aligned composition (`match_group` or `candidate_set`)
- Result contract should return the recorded outcome identities, provenance, and recorded timestamp.

#### 2.1.5 Composition persistence

- Persist `match_group` or `candidate_set` for a caller-declared outcome when the caller supplies disposition-aligned composition.
- Keep the same structural rules that already exist: `Confirmed Match` only with a match group, `Ambiguous Candidate` only with a candidate set, `Unmatched / Exception` with neither.
- Important nuance: the approved model lets a caller-declared outcome carry a *disposition-aligned* group/set. That composition is declared and does not establish evaluation, evidence sufficiency, or coverage.

#### 2.1.6 Verification / read-back

- In integration tests, use direct PostgreSQL reads to confirm provenance, IDs, and timestamps on recorded outcomes.
- In the use-case result, return sufficient IDs, provenance, and timestamps for the recorded outcomes.
- Do not add general read APIs unless an actual application consumer requires them.

### 2.2 Out of scope

- Any engine evaluation logic, rule application, candidate generation, ranking, tolerance, or ambiguity criteria.
- Any change to `OQ-004`, `OQ-006`, or any other Open Question.
- Any change to Run Comparison representation of provenance mismatch. That is already designed.
- Any definition of coverage KPIs inside code. KPI-002 remains a contract-level statement: only `engine_evaluated` outcomes count as evaluated coverage.
- Any change to existing evaluated-outcome behavior except adding provenance to it.

### 2.3 Blocked by unresolved Open Questions

These are **not resolved** by Phase 8.3:

- `OQ-004` — matching rules, candidate criteria, ambiguity criteria, tolerances.
- `OQ-006` — interaction surface.
- `OQ-010`, `OQ-012`, `OQ-014`, `OQ-022`, `OQ-023`, `OQ-024`, `OQ-025` — unchanged and open.

Phase 8.3 implements a *recording* path, not an evaluation policy. It does not wait on those questions for the recording path itself, but any later feature that relies on evaluation policy, presentation, or coverage reporting will still wait on them.

### 2.4 Blocked by `boundary_outcome_member` mapping

The Boundary Outcome Contract currently maps to a `boundary_outcome_member` relation that does not exist.

- Documented in `docs/06-technical-design/data-contracts-and-schemas.md` §3.1.
- Recorded as a separate issue and left unfixed.
- This plan does not fix it.

This is **not a blocker for Phase 8.3 recording**, because declared composition support is already approved and Phase 8.3 continues with the existing `match_group_member` and `candidate_set_member` relations. Phase 8.3 does not introduce `boundary_outcome_member`.

The `boundary_outcome_member` contract mapping remains a separate unresolved issue. It does not block Phase 8.3 as long as the existing composition relations satisfy the implementation.

---

## 3. Database Plan

### 3.1 Schema changes

Add one column to `boundary_outcome`:

- `disposition_provenance`
  - type: `VARCHAR` / text-like, same style as `boundary` and `disposition`
  - `NOT NULL`
  - no server default
  - CHECK constraint permitting only `caller_declared` and `engine_evaluated`

No other table changes are required to satisfy ADR-011. Composition tables remain as they are.

### 3.2 Historical migration policy

- Do not assume any historical provenance source exists.
- Do not perform automatic, inferred, or invented backfills.
- If existing rows cannot be established through an explicitly approved and identifiable source, the migration must abort and report `found_set` and `found_set_ids`, using the same `found_set` / `found_set_ids` wording from ADR-011.
- The currently inspected empty databases do not justify assuming that all environments are empty. The migration must be safe on environments that already contain outcome rows.
- Do not invent historical provenance sources to make the migration succeed.

Important: the check for establishable provenance must be an explicit operation in the migration, not hidden behind a silent assumption. The migration should surface the row set when it stops.

### 3.3 Migration downgrade behavior

- Downgrade should remove the column and the CHECK constraint.
- Downgrade does not reinstate inferred provenance, because inference was never allowed.

### 3.4 Constraints and indexes

- CHECK constraint on `disposition_provenance` with only the two approved values.
- One outcome per `(run_id, comparison_unit_id)` is enforced by the existing unique constraint on `boundary_outcome`. That stays.
- Existing `uq_boundary_outcome_run_outcome` still applies.
- The migration can keep or extend indexes depending on read patterns, but the Phase 8.3 recording path does not require new indexes for correctness.

### 3.5 Transaction boundaries and atomicity

- Schema change: a migration is its own transaction boundary. The upgrade should be structured so that historical-row failure happens well before the column is made `NOT NULL`, and the column and constraint are added only when the data is safe.
- Application recording: the existing `record_boundary_evaluation` already writes within `session_scope`. The new caller-declared recording path should also run in one transaction per batch.
- One outcome per unit must be enforced at the persistence level. The database unique constraint is the ultimate enforcement. The application path should also assert it before insert.

### 3.6 Behavior across environments

Do not assume the local database inspection covers every environment. The migration must be safe on at least these categories:

1. **Empty `boundary_outcome` table** — column added `NOT NULL` with no default; no backfill needed. This is the current inspected state for `mizan` and `mizan_test`.
2. **Outcome rows exist but cannot be established through an explicitly approved and identifiable source** — abort and report the affected row set, using the same `found_set` / `found_set_ids` wording from ADR-011.

The migration must not hardcode the current empty-outcome observation as a permanent fact.

The migration should not hardcode "no rows exist". It should branch on what it finds.

---

## 4. Application and Domain Plan

### 4.1 Proposed command / use-case name

Recommended command or use-case name:

- `record_declared_boundary_outcomes`

Not in scope: `evaluate_units`, `run_matching`, `apply_rules`.

Implementation form: a backend use case or command, not a user-facing interaction. The existing recording surface shows the pattern: `record_declared_comparison_units` is an application use case. Phase 8.3 should follow the same pattern for the outcome recording path.

### 4.2 Proposed request contract

Recommended request shape:

- `matching_run_id`
- `outcomes: tuple[DeclaredBoundaryOutcome, ...]`

Each declared outcome:

- `comparison_unit_id`
- `disposition`: one of the three approved dispositions
- `reason_code` or `unresolved_marker`
- `composition`: optional declared composition
  - if `disposition` is `Confirmed Match`, the caller may supply a match group member set
  - if `disposition` is `Ambiguous Candidate`, the caller may supply a candidate set member set
  - if `disposition` is `Unmatched / Exception`, no composition is expected
- Provenance is **not** a free input. The request contract should fix provenance to `caller_declared` by construction, because the request is a caller-declared outcome recording request.

### 4.3 Proposed result contract

Recommended result shape:

- `matching_run_id`
- `recorded_at`
- `outcomes: tuple[RecordedBoundaryOutcome, ...]`

Each recorded outcome:

- `boundary_outcome_id`
- `comparison_unit_id`
- `disposition`
- `disposition_provenance` — always `caller_declared` in this path
- `recorded_at` for each outcome
- optional composition references, if persisted

### 4.4 Domain changes

Minimum domain changes:

1. Add `ProvenanceSource` enum in domain matching contracts:
   - `caller_declared`
   - `engine_evaluated`
2. Add `disposition_provenance: ProvenanceSource` to `BoundaryOutcome`. This field is mandatory: no valid `BoundaryOutcome` may exist without provenance.
3. Add a provenance validation rule:
   - exactly one provenance value
   - no third value
4. Recommended: add provenance to the recording domain object or command contract when the outcome is constructed for recording. Do not add optional provenance to `BoundaryEvaluation` without a clear domain justification.

Do **not** overload fields like `unresolved_marker`, `reason_code`, `boundary`, or `disposition` to carry provenance. That is explicitly rejected by ADR-011.

### 4.5 Provenance ownership

This is the most important correction for Phase 8.3.

- Application and domain processing paths determine provenance explicitly.
- Repository persistence must receive and persist an explicit provenance-bearing outcome.
- Repository insertion must not infer or default provenance.

The current `record_boundary_evaluation` design constructs `BoundaryOutcome` inside the repository and writes it without provenance. That design is not ADR-011-compatible as-is, because provenance is not passed through as an explicit value and the repository cannot safely infer it.

Required correction:

- The domain object used for recording must carry provenance before it reaches the repository.
- Either:
  - add provenance to the recording domain object or command contract at the point provenance is already known, then pass an explicit provenance-bearing outcome to the repository, or
  - keep the existing `record_boundary_evaluation` signature only if provenance is added at the domain layer and passed explicitly; do not leave provenance to be inferred inside the repository.
- Do not add optional provenance to `BoundaryEvaluation` without a clear domain justification. If provenance belongs on the outcome, it should be mandatory on the outcome, not optional on the evaluation object.

For the evaluated path, provenance is `engine_evaluated` by the producing application/domain path, not by the repository insertion method.

For the caller-declared path, provenance is `caller_declared` by construction.

Preserve existing behavior where possible, but do not violate ADR-011. If preserving existing behavior would leave provenance inferable or defaultable in the repository, the existing behavior must change.

### 4.6 How invalid or duplicate outcomes are handled

- If the `comparison_unit_id` already has an outcome for that run, the operation must fail clearly.
  - The existing `record_boundary_evaluation` already asserts this. The new path should do the same.
- If a caller-supplied composition does not match the disposition rules:
  - `Confirmed Match` with no match group: reject
  - `Ambiguous Candidate` with no candidate set: reject
  - `Confirmed Match` with a candidate set, or `Ambiguous Candidate` with a match group: reject
  - composition members must belong to the unit
- If provenance is ever supplied as anything other than the two approved values, reject at the domain or schema level, preferably both.

### 4.7 Repository methods

Recommended repository additions/changes:

1. Update `record_boundary_evaluation` so the application/domain constructs the provenance-bearing `BoundaryOutcome`; the repository persists the explicit value and does not hardcode or infer `engine_evaluated`.
   - This keeps the existing evaluated path, now provenance-aware.
2. Add a method for caller-declared outcome recording, for example:
   - `record_declared_boundary_outcomes(...)`
   - One transaction per batch.
   - Assert one outcome per unit.
   - Persist the outcome and any supplied composition.
   - Return recorded identities.
3. Do not add general read APIs. Return sufficient IDs, provenance, and timestamps from the use-case result, and use direct PostgreSQL reads in integration tests. Add a read helper only if an actual application consumer requires it.
   - Keep `assert_no_duplicate_outcome_for_unit(...)` as a pre-insert check, or rely on the unique constraint plus a pre-insert check.

The repository should not be where provenance policy is invented. It should persist provenance that the application layer already fixed.

---

## 5. Testing Plan

### 5.1 Unit tests

#### Domain contract tests

- `BoundaryOutcome.disposition_provenance` is mandatory.
- No valid `BoundaryOutcome` may exist without provenance.
- `BoundaryOutcome` accepts only `caller_declared` and `engine_evaluated`.
- `BoundaryOutcome` rejects any other provenance value.
- `BoundaryOutcome` still enforces the reason_code / unresolved_marker rule.
- If provenance is modeled on the recording domain object rather than `BoundaryEvaluation`, test that the recording path sets provenance explicitly.

#### Repository unit-style tests (where a real DB is needed, these move to integration)

- Evaluated outcome recording persists `engine_evaluated`, constructed by the application/domain path, not by the repository.
- Caller-declared outcome recording persists `caller_declared`.
- Reporter/result contract returns provenance correctly.

### 5.2 Integration tests

#### Provenance persistence

- Insert one evaluated outcome; read it back; confirm `disposition_provenance = engine_evaluated`.
- Insert one caller-declared outcome; read it back; confirm `disposition_provenance = caller_declared`.
- Insert both types in the same run; confirm they coexist and remain distinguishable.

#### Caller-declared recording

- Record a caller-declared outcome with a `Confirmed Match` disposition and a match group.
- Record a caller-declared outcome with an `Ambiguous Candidate` disposition and a candidate set.
- Record a caller-declared outcome with an `Unmatched / Exception` disposition and no composition.
- Verify the declared-composition rules still apply: the composition is declared, not evaluated.

#### Composition validation

- Reject caller-declared outcome with `Confirmed Match` and no match group.
- Reject caller-declared outcome with `Ambiguous Candidate` and no candidate set.
- Reject mismatched composition, for example a declared match group on an `Ambiguous Candidate`.
- Reject composition members not belonging to the unit.

#### Duplicate outcome prevention

- Record an outcome for a unit, then attempt another outcome for the same unit in the same run; verify failure.
- Verify the database unique constraint is the ultimate safety net.

#### Cross-run isolation

- Record outcomes in one run, confirm they do not appear as outcomes in another run.
- Confirm provenance is bound to the outcome row and does not leak across runs.

#### Transaction rollback

- Attempt a batch where one outcome is invalid; verify no partial outcome rows are left for that run/unit.
- Attempt a caller-declared batch with an invalid composition; verify rollback.

### 5.3 Migration tests

These belong in the PostgreSQL integration suite, because they need Alembic plus real data states.

- Migration succeeds on an empty `boundary_outcome` table and leaves `disposition_provenance` NOT NULL with no default and the two-value CHECK.
- Migration on a table with historical rows that cannot be established through an explicitly approved and identifiable source fails and reports the affected row set, using the same `found_set` / `found_set_ids` wording from ADR-011.
- Downgrade removes the column and CHECK constraint.

### 5.4 Regression tests

- Existing evaluated outcome recording still works and now carries `engine_evaluated`.
- Existing comparison unit recording still works.
- Existing matching run creation still works.
- Existing composition persistence rules are unchanged.
- Existing test suite still passes; add to the run that already passed at baseline.

---

## 6. Dependencies and Execution Order

Recommended implementation sequence:

1. **Document and design lock**
   - Declared composition support for caller-declared outcomes is already approved and does not need a separate approval gate.
   - The `record_boundary_evaluation` redesign is already required by ADR-011, so it is implementation work, not a new Project Owner direction.

2. **Domain contracts**
   - Add `ProvenanceSource` and `disposition_provenance` to `BoundaryOutcome` as mandatory with no valid outcome existing without provenance.
   - Add provenance validation.
   - Do not add optional provenance to `BoundaryEvaluation` without a clear domain justification.

3. **Migration**
   - Add the migration that:
     - detects unestablishable historical rows
     - stops and reports using the `found_set` / `found_set_ids` wording from ADR-011 when they exist
     - does not infer, backfill, add a third value, or invent historical provenance sources
     - adds the column with NOT NULL, no server default, and a CHECK on exactly the two approved values
   - Write migration tests first or alongside.

4. **Repository**
   - Update `record_boundary_evaluation` so provenance is constructed by the application/domain path and persisted as the explicit value by the repository.
   - Add `record_declared_boundary_outcomes`.

5. **Application use case / command**
   - Add `record_declared_boundary_outcomes` use case or command.
   - Keep provenance fixed to `caller_declared` at the request/build layer.

6. **Tests**
   - Domain tests
   - Repository integration tests
   - Migration tests
   - Regression run
---

## 7. Files Expected to Change

Likely files, by area:

### Domain contracts

- `src/mizan/domain/matching/contracts.py`

### Database model

- `src/mizan/infrastructure/database/models/matching.py`

### Migration

- `src/mizan/infrastructure/database/migrations/versions/<new_migration>_matching_provenance.py`

### Repository

- `src/mizan/infrastructure/database/repositories/matching.py`

### Application use case / command

- `src/mizan/application/use_cases/record_declared_boundary_outcomes.py` (proposed)
- or a command in `src/mizan/application/commands/`

### Tests

- `tests/unit/test_matching_contracts.py` or a new unit test file
- `tests/integration/test_matching_persistence_postgres.py`
- `tests/unit/test_matching_persistence_models.py`
- possibly `tests/integration/test_create_matching_run_postgres.py` if cross-run isolation touches run creation

### Documentation references

This plan should link back to:

- `docs/04-architecture/architecture-decisions.md` ADR-011
- `docs/review/adr-011-consistency-review.md`
- `docs/06-technical-design/physical-database-design.md`
- `docs/06-technical-design/data-contracts-and-schemas.md`
- `docs/06-technical-design/matching-engine-design.md`
- `docs/10-delivery/delivery-roadmap-and-milestones.md`

No documentation changes are made by this plan itself.

---

## 8. Proposed Migration

### 8.1 Upgrade

1. If `boundary_outcome` has rows, inspect them for provenance establishability. Do not assume any historical provenance source exists.
   - If existing rows cannot be established through an explicitly approved and identifiable source, abort the migration and report `found_set` and `found_set_ids`, matching the ADR-011 wording.
   - Do not infer provenance.
   - Do not add a third value.
   - Do not silently backfill.
   - Do not invent historical provenance sources.
2. If no rows exist, continue. If rows exist, they must be established through an explicitly approved and identifiable source before the column is added; otherwise abort per step 1.
3. Add `disposition_provenance` column.
   - `NOT NULL`
   - no server default
   - CHECK constraint restricted to exactly the two approved values: `caller_declared` and `engine_evaluated`, with no default.
4. Add the CHECK constraint explicitly.

### 8.2 Downgrade

- Drop the CHECK constraint.
- Drop the `disposition_provenance` column.
- Downgrade does not reinstate inferred provenance, because inference was never allowed.

### 8.3 Safety rules

- Do not infer provenance.
- Do not add a third value.
- Do not silently backfill.
- Do not invent historical provenance sources.
- Do not rely on the current empty-outcome state as a permanent assumption.

---

## 9. Test Plan

Short form:

- Domain: provenance enum, provenance validation, no third value.
- Repository: evaluated path writes `engine_evaluated`; declared path writes `caller_declared`.
- Integration: both provenance values in one run; composition validation for declared outcomes; duplicate outcome rejection; cross-run isolation; transaction rollback.
- Migration: empty-table success; unestablishable-history failure with row report; downgrade.
- Regression: existing matching persistence and run creation tests still pass.

---

## 10. Risks and Unresolved Blockers

### 10.1 Risks

- **Provenance ownership in the current repository design.** The current `record_boundary_evaluation` builds `BoundaryOutcome` inside the repository without provenance. That is the central technical risk. Provenance must be mandatory on the outcome, so the evaluated recording path must be updated so provenance is explicit before persistence. This should be done carefully so existing evaluated-outcome behavior stays correct.
- **Empty-database assumption.** The currently inspected databases are empty for `boundary_outcome`. That does not justify assuming all environments are empty. The migration and tests must still cover environments with existing outcome rows.
- **Declared composition confusion.** A caller may record a `Confirmed Match` with a match group. That is allowed as declared composition, but readers may misread it as evaluated coverage unless provenance is always checked. Recommend that any coverage or KPI read path key off `disposition_provenance`, not just `disposition`.
- **`boundary_outcome_member` contract mapping.** This contract mapping issue remains separate and unresolved. This plan does not touch it and continues with the existing `match_group_member` and `candidate_set_member` relations.

### 10.2 Unresolved blockers

- `OQ-004`, `OQ-006`, and other Open Questions remain open. They do not block the recording path, but they still block any later evaluation policy, presentation, or coverage reporting work.

---

## 11. Remaining Decisions and Blockers

Declared-composition support is already approved and requires no further approval.

- Command surface: backend command or use case, following the existing recording pattern in `record_declared_comparison_units`. Not a user-facing interaction. A future user-facing command is a separate decision shaped by `OQ-006`.
- Read APIs: no general read APIs. Return sufficient IDs, provenance, and timestamps from the use-case result; use direct PostgreSQL reads in integration tests. Add a read API only if an actual application consumer requires it.
- `record_boundary_evaluation` redesign: already required by ADR-011. It is implementation work, not a new Project Owner direction. It remains the main technical risk.
- Open Questions (`OQ-004`, `OQ-006`, `OQ-010`, `OQ-012`, `OQ-014`, `OQ-022`, `OQ-023`, `OQ-024`, `OQ-025`) remain open. They do not block the recording path, but they block later evaluation policy, presentation, and coverage reporting work.
- `boundary_outcome_member` contract mapping remains a separate unresolved issue. It does not block Phase 8.3 if existing composition relations satisfy the implementation.
---

## 12. Stop Condition

This document is a plan only.

Phase 8.3 should not begin implementation until:

- the Open Questions and technology gates relevant to persistence or processing are resolved or explicitly scoped out according to the delivery roadmap,
- and the blockers in Section 11 are either resolved or accepted as out of scope for the recording path.

No file, migration, test, or code change was made to prepare this plan.
