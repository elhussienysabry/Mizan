# MIZAN — Run Comparison Design

## 1. Document Purpose and Status

### 1.1 Document Metadata

| Attribute | Value |
| :--- | :--- |
| **Document Title** | MIZAN — Run Comparison Design |
| **Document Path** | `docs/06-technical-design/run-comparison-design.md` |
| **Product Name** | **MIZAN** — Financial Reconciliation & Investigation Engine (`PD-01`) |
| **Case Study Context** | **Northstar Commerce** — fictional mid-sized Egyptian B2C e-commerce company (`PD-02`, `ASM-002`) |
| **Project Phase** | **`Technical Design`** (continuation of `Architecture & System Design`; baseline phase in `PD-01` / `CN-11` remains `Documentation and Discovery Phase`) |
| **Document Status** | `Draft / Pending Review` |
| **Approval State** | Pending Review |
| **Document Owner** | Project Owner |
| **Authoring Role** | Documentation / Coding Agent (Draft) |
| **Approval Authority** | Project Owner |
| **Last Updated** | `2026-12-31` |
| **Governing Standards** | [DOCUMENTATION_STANDARDS.md](../DOCUMENTATION_STANDARDS.md) (`Approved`) |
| **Governing Technical Design Documents** | [technical-design-overview.md](./technical-design-overview.md), [persistence-and-run-management-design.md](./persistence-and-run-management-design.md), [data-contracts-and-schemas.md](./data-contracts-and-schemas.md), [physical-database-design.md](./physical-database-design.md), [error-handling-and-idempotency-design.md](./error-handling-and-idempotency-design.md), [api-and-cli-design.md](./api-and-cli-design.md) |
| **Primary Upstream Sources** | Product, Domain, Architecture, Data Architecture, and Business documents listed in §8 |

This document is **not** `Approved`. It defines the proposed technical structure and behavior of Run Comparison. PostgreSQL persistence and Python/Polars processing are accepted directions (`ADR-006`, `ADR-007`, `2026-12-29`). Explicit run identity and controlled reprocessing remain **Proposed** under `ADR-010`. Boundary-outcome provenance is **Accepted** under `ADR-011`, and §3.3 and §3.8 read it. Phase 8.12 is formally approved under `ADR-012`, including the separation of comparison-scoped technical conditions from stage-level technical conditions. Phase 8.13 is formally approved under `ADR-013`; it does not change comparison behavior and does not resolve `Q-1`, `Q-2`, or `Q-3`.

`[Verified Fact]` **Approval-record conflict.** This document's metadata, approval state, introductory sentence, and change history record `Draft / Pending Review`. The Implementation Readiness Assessment and Architecture Review Record also record that the Project Owner approved all 14 documents in `06-technical-design/` in the folder workflow. The repository holds no approval row in this file. This conflict is preserved and is not resolved by this sweep.

`[Verified Fact]` **Affected contracts.** The conflict affects reliance on the Comparison Result Contract and the `identity_definition_ref` field of the Reconciliation Run Context Contract in [data-contracts-and-schemas.md](./data-contracts-and-schemas.md) §4, the `run_comparison` and `run_comparison_item` structures in [physical-database-design.md](./physical-database-design.md) §3.2.2, and the interface-neutral behavior in §3.6. It does not change the matching contracts for Orders↔Payments or Payments↔Gateway Settlements.

`[Assumption]` **Smallest consistent resolution (proposal only).** The Project Owner records one decision on this document. If approved, add one dated approval or revision-review row, update the metadata and the "not Approved" sentence, and leave `Q-1`–`Q-3` pending. If not approved, correct the folder-level approval assertions in the readiness and review records. This document does not choose either path.

`[Project Decision]` On `2026-12-29`, the Project Owner deferred `Q-1`–`Q-3` and confirmed that the metadata and approval-record conflict remains preserved and unresolved. Run Comparison implementation and these decisions remain outside Phase 8.8. They do not block the two supported matching boundaries.

### 1.2 Purpose

`[Verified Fact]` Run Comparison is an approved MVP capability obligation, not an optional extra. `PR-060`, `PR-061`, and `PR-068` are `P0` `MUST` requirements for capability `CAP-039`, and `BR-018` is a baseline business requirement. Run Comparison stays in the MVP.

This document defines:

- when two runs may be compared, and what happens when they are not comparable (§3.1);
- how one outcome is identified across runs, including under a composition change (§3.2);
- the meaning and detection rules of **Added Outcome**, **Dropped Outcome**, **Changed Outcome**, and **Regrouped Outcome** (§3.3);
- the comparison result and its completion states (§3.4);
- how recorded outcome data and supporting evidence differ in determining completeness (§3.4.4);
- the executing component, initiation paths, automatic baseline selection, input identity, persistence, and failure handling (§3.5);
- interface-neutral observable behavior (§3.6);
- exactly which parts of `OQ-004` limit this design (§3.7);
- how differing outcome provenance is handled without implying a financial change (§3.3, §3.4);
- the domain guardrails that comparison must not break (§3.8);
- the verification scenarios (§4).

### 1.3 What This Document Does Not Do

`[Out Of Scope]` Comparison code, algorithms, SQL, API endpoint paths, CLI command names, UI screens, schedulers, retry schedules, concurrency mechanisms, and performance targets. Final matching rules, comparison-unit composition rules, tolerances, and ambiguity criteria (`OQ-004`). Resolution or downgrading of any Open Question. Any change to an existing run, outcome, or evidence packet.

`[Verified Fact]` No application code, schema migration, or test suite exists. This is a design document.

---

## 2. Scope and Basis

### 2.1 Requirement Basis

`[Verified Fact]` The capability rests on existing approved-scope sources:

| Source | Content Used Here |
| :--- | :--- |
| `PR-060` | MIZAN MUST compare two runs and identify added, dropped, changed, and regrouped outcomes under a declared stable outcome identity. |
| `PR-061` | MIZAN MUST report a run-level reprocessing inconsistency when identical snapshot and rules produce a difference, and MUST NOT present it as a financial discrepancy. |
| `PR-068` | MIZAN MUST report the comparison between runs, including added, dropped, changed, and regrouped outcomes. |
| `PR-062` | Run status stays separate from boundary dispositions. |
| `PR-058`, `PR-059` | Prior runs are preserved; reprocessing uses a declared snapshot and rule version. |
| `PR-056`, `PR-057` | A run binds to exactly one snapshot and one rule/configuration version; processing is repeatable. |
| `PR-048`, `PR-051` | Source-record traceability and per-outcome run context. |
| `BR-018`, `BR-022` | Repeatability and reprocessing consistency never prove correctness. |
| `CAP-035`–`CAP-039` | Repeatable processing, run identity binding, run history, controlled reprocessing, comparison. |
| `ADR-010` (Proposed) | Explicit run identity and controlled reprocessing; prior runs and outcomes retained. |
| Domain invariants 9 and 11 | Reprocessing consistency does not prove correctness; stage outcomes and boundary dispositions stay separate. |

`[Verified Fact]` Component `14. Reprocessing and Comparison` already exists in [component-architecture.md](../04-architecture/component-architecture.md) §5, and `run_comparison` / `run_comparison_item` structures already exist in [physical-database-design.md](./physical-database-design.md) §3.2.2. This document supplies the semantics those structures lack.

### 2.2 Position in the Run Lifecycle

```mermaid
flowchart LR
    A["Baseline run (terminal)<br/>snapshot · rule version · outcomes"] --> C{"Comparison<br/>preconditions §3.1"}
    B["Target run (terminal)<br/>snapshot · rule version · outcomes"] --> C
    T["Target run reaches<br/>terminal state"] -->|proposed automatic initiation<br/>Q-3 pending §3.5.1| C
    C -->|comparable| D["Comparison result<br/>identity items · classifications · coverage"]
    C -->|not comparable| E["Refused comparison<br/>reason · no difference set"]
    D --> F["Independent operation<br/>input identity · attempt · insert-once"]
    E --> F
    D -.->|never writes| A
    D -.->|never writes| B
```

`[Verified Fact]` The arrow from run completion is a **proposed initiation** path (Q-3 pending, §3.5.1), not part of reconciliation execution. Reconciliation execution never waits for, and never depends on, a comparison (§3.5).

`[Verified Fact]` Both inputs of the comparison node are terminal runs. A non-terminal run never reaches the classification step; precondition 6 refuses the pair (§3.1.1).

---

## 3. Main Content

### 3.1 Comparison Preconditions and Comparability

#### 3.1.1 Preconditions

`[Project Decision]` A comparison is a declared operation over two **existing** runs, an ordered pair, and a declared boundary scope. `Run A` is the **baseline**; `Run B` is the **target**. Order matters: reversing the pair produces a different comparison and mirrors Added and Dropped.

| # | Precondition | Required State | If Not Met |
| :---: | :--- | :--- | :--- |
| 1 | **Both runs exist and are retrievable** | Two distinct run identities, both present in preserved run history. | Comparison refused. Condition `Run Unavailable`. |
| 2 | **The declared boundary scope is stated and belongs to both runs' declared scope** | A non-empty scope, and each boundary in it was declared in both runs. | Comparison refused. Condition `Scope Undeclared` or `Scope Outside Run Declaration`. |
| 3 | **An identity definition is declared for both runs** | Each run records the identity definition reference that was in force when its outcomes were recorded (§3.2.8). | Comparison refused. Condition `Identity Definition Missing`. No default identity is invented. |
| 4 | **Both runs declare the same identity definition reference** | Identical `identity_definition_ref` on both runs. | Comparison refused. Condition `Identity Definition Mismatch`. No field mapping, no fuzzy alignment. |
| 5 | **Boundary evaluation status is recorded for every boundary in scope** | For each boundary, the run recorded boundary evaluation as completed, or recorded an explicit untested/excluded state. | That boundary is excluded from classification. Condition `Boundary Evaluation Incomplete` naming the boundary, the run, and the reason. Other boundaries in scope proceed. |
| 6 | **Both runs are terminal** | Each run of the pair records a terminal lifecycle status: the run finished. This precondition applies to the explicit request path and to the automatic path (§3.5). | Comparison refused. Condition `Run Not Terminal`, naming the run and its recorded status. No boundary is evaluated and no item is created. |

`[Verified Fact]` Snapshot equality and rule-version equality are **not** preconditions. `PR-060`, `PR-061`, and `PR-068` require comparison across runs, and `PR-059` explicitly allows a changed snapshot or rule version as a new declared run input. The design permits those comparisons and labels the condition (§3.1.2).

`[Project Decision]` **Terminal-state rule (precondition 6).** A comparison reads finished run history only. A run is **terminal** when its recorded lifecycle status is a final one and the run finished. A run that is still executing, or that stopped before a final status was recorded, is **non-terminal**. An interrupted run is non-terminal. Comparison never reads a non-terminal run, because its outcomes, dispositions, and boundary evaluation are still subject to change. `Completed with Limitations` is a terminal comparison state over terminal runs; it is not a run state and does not relax precondition 6. This design invents no new run status and no new run lifecycle state.

`[Project Decision]` **Refusal when either run is non-terminal.** If the baseline run or the target run is non-terminal, the comparison is **refused**. The result is `Refused (Not Comparable)` with condition `Run Not Terminal`, naming the run and its recorded status. No boundary is evaluated, no Comparison Item is created, and no diagnostic partial item is created. A refusal is never a partial result, a provisional result, or a preview, and it must never be shown as "no differences". The same request may be made again after both runs are terminal; the earlier refusal is retained as its own record and is never revised.

`[Project Decision]` **No waiting and no partial read.** Comparison does not queue behind a running run and does not wait for a run to finish. It does not read the outcomes of a running or interrupted run as if the run were finished. If an interrupted run later records a final status, a new request is required.

#### 3.1.2 Comparability States

| Comparability State | Definition | Difference Set Produced? | Reprocessing Inconsistency Possible? |
| :--- | :--- | :--- | :--- |
| **Identical Condition** | Same snapshot reference, same rule/configuration version reference, and same identity definition reference. | Yes | Yes, when coverage is complete and the difference set is non-empty (`PR-061`) |
| **Different Declared Condition** | Same identity definition reference, and a different snapshot reference and/or a different rule/configuration version reference, stated explicitly. | Yes, always labelled with the differing context | **No** |
| **Not Comparable** | Precondition 1, 3, 4, 6, or the scope precondition fails, or no boundary remains in scope. | No | No |

`[Project Decision]` **Which comparisons may classify.** `Added`, `Dropped`, `Changed`, and `Regrouped` are difference classifications between two recorded outcome sets. They are produced in `Identical Condition` **and** in `Different Declared Condition`. They describe what differs between two declared record sets. They do not describe an error, a fault, or a correctness failure.

`[Project Decision]` **Why a difference under changed declared conditions is not a reprocessing inconsistency.** `PR-061` is a repeatability statement: identical snapshot and rules producing different outcomes. When the snapshot or the rule version differs, the repeatability premise does not hold. The difference is expected to follow from the changed declared input. Labeling it an inconsistency would misstate a declared input change as an execution fault. The comparison therefore reports the difference and the changed context, and raises no inconsistency.

#### 3.1.3 Period Context and Scope Compatibility

`[Project Decision]` Period context is reported, never normalised.

| Situation | Behavior |
| :--- | :--- |
| **Same period context on both runs** | Period context recorded once as shared. No limitation added. |
| **Different period context, both supplied** | Both periods recorded on the comparison header and on every counted difference. Limitation `Period Context Mismatch` is recorded. Classification still applies. |
| **Period context absent on one or both runs** | Recorded as `Unavailable`. Limitation `Period Context Unavailable`. No period is inferred, and no cutoff or in-flight rule is applied (`OQ-023`). |
| **Requested boundary scope includes a boundary not declared in both runs** | Refused with `Scope Outside Run Declaration`. The caller must state a valid scope; the comparison never silently narrows the request. |
| **Requested boundary scope is valid but one boundary has incomplete evaluation** | That boundary is excluded per precondition 5, and the comparison continues in a limited state (§3.4). |

`[Verified Fact]` No cutoff semantics, in-flight treatment, or period alignment policy is inferred from a period mismatch. Inferring one would invent business policy and would pre-empt `OQ-023`.

`[Verified Fact]` A period mismatch never changes a classification into a discrepancy. Comparison remains analytical; a financial discrepancy condition remains a separate concern under `PR-041`, `PR-042`, and `BR-022`.

---

### 3.2 Stable Outcome Identity

#### 3.2.1 The Identity Problem

`[Verified Fact]` A comparison unit is composed of members, and composition can change between runs: a payout may be split **1:N** in one run and grouped **N:1** in the other, or a match group may gain or lose one member. If identity were computed from the set of members, then any composition change would change the identity. Every regrouped outcome would then appear as one Added plus one Dropped, and **Regrouped** could never be detected.

`[Project Decision]` The identity model therefore separates two layers:

| Layer | Content | Role |
| :--- | :--- | :--- |
| **Anchor layer** | One declared **anchor record** and its **anchor reference** | Identity. Used to pair outcomes across runs. |
| **Composition layer** | Counter-side member records, member count, and arity (`1:1`, `1:N`, `N:1`) | Mutable attribute. Compared and reported, never used to pair. |

#### 3.2.2 Identity Formula

```
outcome_identity = ( boundary , anchor_side , anchor_reference )
```

- **`boundary`** is one of the three declared adjacent boundaries. Outcomes at different boundaries are never compared with each other.
- **`anchor_side`** is the declared side of the comparison (for example the settlement side, or the order side) whose record founds the unit.
- **`anchor_reference`** is the reference value taken from the unit's single **anchor record** on that side, under the declared anchor rule.

`[Project Decision]` The anchor record is selected by a declared **anchor member role**, not by position, size, amount, or order of appearance. The role must select **exactly one** member record. If the declared role selects zero members or more than one member, the unit has no usable anchor and is not identifiable (§3.2.5).

`[Verified Fact]` Because the anchor record and its supplied reference do not change when other members are added or removed, identity survives a composition change. The composition change is then reported as **Regrouped** (§3.3), not as an add plus a drop.

`[Verified Fact]` **Naming note for the physical design.** The proposed column `run_comparison_item.comparison_unit_identity_key` ([physical-database-design.md](./physical-database-design.md) §3.2.2) holds this anchor identity: the boundary, the anchor side, and the anchor reference, serialised into one key. The physical design also stores `boundary` and `identity_state`. The anchor side and the anchor reference are the two values from which that key is built; splitting them into separate columns is a persistence detail and is not required by this design.

#### 3.2.3 Stable Business Anchors Versus Mutable Group Membership

| Aspect | Stable business anchor | Mutable group membership |
| :--- | :--- | :--- |
| Source | Supplied by the source export, or a declared reproducible discriminator | Derived by matching and grouping in one run |
| Stability | Same source record yields the same value in every run over the same snapshot | May differ between runs |
| Example | Settlement batch reference; gateway capture reference; order reference | Which bank credits a payout was split across; how many batches were grouped into one credit |
| Used in pairing | Yes | No |
| Reported as a difference | Only when the reference itself is unavailable or duplicated | Yes, as a composition difference |

`[Project Decision]` An anchor reference is usable only when it is: supplied or reproducibly derived; unique for its boundary within the run; and independent of processing order. A positional discriminator (file ordinal plus record ordinal) is acceptable only when declared, because snapshot membership is immutable and the position is therefore reproducible.

#### 3.2.4 Required Declarations

`[Open Question]` The exact anchor side and anchor member role per boundary are **comparison-unit definition content**. They remain open under `OQ-004` (§3.7). Until decided, a run declares them provisionally, and the declaration is part of the rule/configuration version.

`[Project Decision]` An identity definition must declare, for each boundary in scope:

1. the **anchor side**;
2. the **anchor member role** that selects exactly one member;
3. the **anchor reference category** (supplied reference, or declared positional discriminator);
4. the **collision discriminator** rule, if two anchors can share a reference value;
5. the **identity definition reference**, which is recorded on the run and on every comparison that uses it.

#### 3.2.5 When No Common Stable Anchor Exists

`[Project Decision]` Sometimes two outcomes cannot be paired at all. In each case below the comparison reports the condition. It never pairs by guesswork.

| Case | Detection | Reported As |
| :--- | :--- | :--- |
| **Anchor reference unavailable** in one or both runs | Declared reference absent from the anchor record, or marked unavailable | `Unidentifiable` outcome, per run, with reason; counted separately |
| **Anchor role selects zero or several members** in a unit | Declared role match count ≠ 1 | `Unidentifiable` outcome, with reason `Anchor Not Selectable` |
| **Anchor reference collides** within one run at one boundary | Two or more units derive the same anchor reference and no discriminator is declared | `Collision`; a technical condition `Identity Definition Collision` is recorded; affected units are `Unidentifiable` |
| **Different anchor sides** between runs at the same boundary | The two runs' identity definitions are identical, yet a unit in one run is founded on a different side than any candidate in the other | `Anchor Side Mismatch` pair condition; neither outcome is classified |
| **Composition change that moves the anchor** | The declared anchor record no longer belongs to the reconstituted unit, for example when a previously separate batch becomes part of a different grouping | The two outcomes have different identities, so they appear as separate `Added` and `Dropped` outcomes, or as `Unidentifiable` outcomes. **No `Regrouped` claim is made.** |
| **Member moves between two units** | A counter-side member leaves unit X and joins unit Y while both anchors remain | X and Y each report their own composition difference. The *move* is not reported as one event, because comparison does not track member history. |

`[Verified Fact]` **Limits of regrouping detection.** Not every regrouping can be detected, and this design does not claim that it can. Regrouping is detectable only when the anchor is stable, selectable, unique, and present in both runs. When the anchor itself changes, or when a member migration spans units, the comparison reports the outcomes it can identify and states, in its limitations field, that a regrouping may be present but is not identifiable. A regrouped outcome is never inferred from similar amounts, nearby dates, or shared composition.

#### 3.2.6 Forbidden Pairing Inputs

`[Project Decision]` Identity must **not** use, in any combination:

- generated database identifiers (`comparison_unit_id`, `boundary_outcome_id`, primary keys, UUIDs);
- run identity or any run-scoped surrogate;
- processing timestamps;
- the disposition, reason category, or unresolved marker;
- any compared amount value;
- the composition member set, the member count, or the arity;
- ordering or position of a record inside a match group or candidate set, unless it is a declared and reproducible positional discriminator on the anchor record itself.

`[Verified Fact]` Reason: those values are allocated per run, mutable across runs, or derived from the very composition that comparison must detect as a change.

#### 3.2.7 Identity States and Pairing Results

Two different things must not be confused: the state of one outcome's identity, and the result of trying to pair two outcomes.

| Identity State (per outcome) | Meaning |
| :--- | :--- |
| **Resolved** | The anchor is selectable, unique, and its reference is available. |
| **Unidentifiable** | The anchor is not selectable, or the reference is unavailable, or the reference collided. |
| **Collision** | The derived reference is shared by two or more units at the same boundary in the same run. |

| Pairing Result (per identity across runs) | Meaning | Classification Available? |
| :--- | :--- | :--- |
| **Paired** | Resolution found exactly one `Resolved` outcome in each run. | Yes |
| **Baseline only** | Resolved in the baseline; no resolved counterpart in the target. | `Dropped`, unless the target's boundary was not fully evaluated (§3.4) |
| **Target only** | Resolved in the target; no resolved counterpart in the baseline. | `Added`, unless the baseline's boundary was not fully evaluated |
| **Unpaired: unidentifiable** | One or both outcomes are `Unidentifiable` or `Collision`. | No classification; reported in an uncompared group |
| **Unpaired: anchor side mismatch** | The two runs founded the unit on different sides. | No classification; reported |

`[Project Decision]` `Unidentifiable`, `Collision`, and `Anchor Side Mismatch` outcomes are reported, counted, and listed. They are never dropped silently, and they are never counted as `Unmatched / Exception`.

---

### 3.3 Comparison Semantics

`[Project Decision]` Classification is per `outcome_identity`, per boundary, in a stated precedence order. **Each classifiable, resolved identity receives exactly one classification**, so the categories cannot overlap on one item. Every detected attribute difference is also recorded in that item's difference detail, so precedence hides nothing.

| Order | Classification | Detection Rule | Presence Shape |
| :---: | :--- | :--- | :--- |
| 1 | **Added Outcome** | Identity has a `Resolved` outcome in the target run, and the baseline run's boundary was fully evaluated, and no outcome exists for that identity. | Target only |
| 2 | **Dropped Outcome** | Identity has a `Resolved` outcome in the baseline run, and the target run's boundary was fully evaluated, and no outcome exists for that identity. | Baseline only |
| 3 | **Changed Outcome** | Identity is `Paired`, and any of these differ: disposition value; reason category or unresolved marker; the set of compared amount concepts and their values. | Both |
| 4 | **Regrouped Outcome** | Identity is `Paired`, disposition and reason are equal, compared amounts are equal, and the **composition** differs: counter-side member set differs, or member count differs, or arity differs (`1:1` ↔ `1:N` ↔ `N:1`). | Both |
| 5 | **Unchanged** | Identity is `Paired`, and no difference above is detected. | Both |

Additional rules:

- `[Project Decision]` **Composition is compared, not recomputed.** Comparison reads the recorded composition of each side. It never re-runs matching, never re-derives units, never repairs a recorded composition, and never adds a member the run did not record.
- `[Project Decision]` **Arity change is a regroup, not a change of outcome type.** A payout matched `1:1` in one run and split `1:N` in the other, with the same anchor and the same disposition, is `Regrouped`. It is not `Changed`, because the disposition and the compared amounts of the anchor relationship did not change. It is also not an add plus a drop, because the anchor is identical.
- `[Project Decision]` **Disposition precedence.** If the disposition changes and the composition also changes, the item is `Changed`, and the composition difference is recorded in detail. A confirmed match becoming ambiguous, or an ambiguous candidate becoming unmatched, is `Changed`, never `Regrouped`.
- `[Project Decision]` **Ambiguous outcomes are compared, not interpreted.** An `Ambiguous Candidate` in both runs with a different candidate set is `Regrouped`. An `Ambiguous Candidate` in one run and a `Confirmed Match` in the other is `Changed`. Comparison never resolves the ambiguity, never ranks candidates, and never treats a candidate set as a match group.
- `[Project Decision]` **Unmatched is not loss.** An identity that is `Unmatched / Exception` in both runs is `Unchanged`; a change into or out of `Unmatched / Exception` is `Changed`. Neither classification asserts loss, error, or root cause.
- `[Project Decision]` **No anchor, no classification.** When the anchor is not stable, selectable, and unique, no classification is produced for that identity, including `Regrouped`. A doubtful regrouping is reported as unidentifiable, not asserted (§3.2.5).
- `[Project Decision]` **Different provenance is never a changed outcome.** Each outcome carries `disposition_provenance`: `engine_evaluated` or `caller_declared` (`ADR-011`). When the baseline and target outcomes of a resolved identity hold different provenance values, the pair is **not classifiable**. It is reported in the `Provenance Mismatch` uncompared group, with both values, the identity, and the run references (§3.4.1). No `Changed Outcome`, `Regrouped Outcome`, `Unchanged`, `Added`, or `Dropped` item is produced for that identity. The comparison records this as an explicit declared limitation. A difference in provenance describes who produced each row, not a financial change, so it must never be shown as one.
- `[Verified Fact]` **Cross-snapshot regrouping limitation (Phase 8.13).** Separate snapshots produce different canonical record identifiers. The current comparator compares stored composition member identifiers. When two runs keep the same disposition and reason, and the stored member identifiers differ only because the snapshots generated different canonical identities, the item can be classified `Regrouped Outcome`. That classification follows the existing identity-resolution and composition-comparison behavior. It is not a confirmed financial change, and it does not by itself mean that the underlying business relationship changed. Phase 8.13 does not normalize cross-snapshot identities and does not modify comparison behavior. `Q-2` remains pending.
- `[Project Decision]` **Declared outcomes are compared as declared.** A `caller_declared` outcome may be paired with another `caller_declared` outcome. The classification then describes a difference between declared dispositions, and the item keeps the `caller_declared` value so no reader counts it as evaluated coverage. A `caller_declared` outcome is never labeled as an evaluated result.
- `[Verified Fact]` Classification categories describe **differences between recorded outcomes**. They are not boundary dispositions, not discrepancy categories, and not investigation statuses.

---

### 3.4 Comparison Result and Completion States

#### 3.4.1 Structure

`[Project Decision]` A comparison result is one MIZAN-derived record with a header, items, per-boundary summary, uncompared groups, and limitations.

`[Project Decision]` These five parts describe a `Completed` or `Completed with Limitations` result. A `Failed` attempt produces no Comparison Item. Any **diagnostic partial item** retained after a failure is a separate record kind, not part of this structure, and never a Difference Set (§3.4.2, §3.5).

| Part | Content |
| :--- | :--- |
| **Comparison header** | Comparison input identity (§3.5.4); attempt number; initiation origin (`Automatic` or `Requested`); baseline run identity; target run identity; baseline and target snapshot references; baseline and target rule/configuration version references; baseline and target `identity_definition_ref`; declared boundary scope; requested scope versus evaluated scope; period context for each run; comparability state; **completion state**; outcome coverage statement (boundary evaluation and identity resolution); evidence coverage statement (evidence packet retrievability); declared limitations; creation time. |
| **Comparison item** | Boundary; `anchor_side`; `anchor_reference`; identity state; pairing result; classification (`Added`, `Dropped`, `Changed`, `Regrouped`, `Unchanged`) where one applies; baseline disposition or `Absent`; target disposition or `Absent`; baseline `disposition_provenance` value; target `disposition_provenance` value; baseline composition (members and arity); target composition (members and arity); difference detail list (each differing attribute, both values, and whether a value is unavailable); baseline evidence packet reference and its availability state; target evidence packet reference and its availability state; baseline outcome reference; target outcome reference; reason or unresolved marker carried from the source outcomes. |
| **Per-boundary summary** | Counts per classification per boundary; unidentifiable and collision counts per run per boundary; anchor side mismatch count. Counts are never merged across boundaries (`BR-001`, `PR-063`). |
| **Uncompared groups** | `Unidentifiable (baseline)`, `Unidentifiable (target)`, `Collision (baseline)`, `Collision (target)`, `Anchor Side Mismatch`, `Provenance Mismatch`, each with identity or reference, reason, and count. A `Provenance Mismatch` entry names both provenance values and both outcome references. |
| **Limitations** | Boundaries excluded by incomplete evaluation; unidentifiable outcomes; collisions; anchor side mismatches; provenance mismatches, stated as "declared and evaluated outcomes are not compared"; unavailable evidence, named with the evidence packet reference, run, and affected item; period context mismatch or unavailability; the statement that regrouping detection is limited (§3.2.5) when that limit applies. |

#### 3.4.2 Completion States

`[Project Decision]` Five **comparison** states are distinct. They are not variations of one another, and none may be presented as another. A sixth row records a run-scoped condition that is not a comparison state.

| State | Meaning | Items Persisted | Classifications Shown | Inconsistency Possible? |
| :--- | :--- | :--- | :--- | :--- |
| **Refused (`Not Comparable`)** | A precondition failed; no boundary was evaluated for comparison. | None | None. Must not be shown as "no differences". | No |
| **Failed** | Comparison execution stopped with an error. | **Diagnostic partial items only** — the partial records captured before the failure, retained for diagnosis. They are not Comparison Items. | None. Never a Difference Set, and never a zero-difference result. Diagnosis only. | No |
| **Completed with Limitations** | Every boundary in scope was attempted, but coverage is not full: at least one boundary was excluded, or outcomes are unidentifiable, or a referenced evidence packet is unavailable (§3.4.4). | All classified items, plus uncompared groups | Yes, with both coverage statements and the limitation list, on every presentation | **Only when** comparability is `Identical Condition` **and outcome coverage is complete**. When only evidence is unavailable, a definitive `Present` or `Absent` stays permitted (§3.4.4). Otherwise `Undetermined` is recorded. |
| **Completed** | Every boundary in scope was fully evaluated on both runs, every outcome was identifiable, and every referenced evidence packet is retrievable. | All items, including `Unchanged` | Yes, with both coverage statements | Yes, when comparability is `Identical Condition` |
| **Boundary Evaluation Incomplete** | A run-scoped condition on one boundary, not a comparison state. It causes exclusion of that boundary. | Not a comparison record | Not applicable | No |

`[Project Decision]` Rules that follow from the states:

1. **Only fully evaluated boundaries are classified.** A boundary whose evaluation is incomplete on either run is excluded. Its outcomes are never classified as `Dropped` or `Added`.
2. **An item is persisted only for an identity actually classified**, or for an explicit uncompared entry. No item exists for an unevaluated identity.
3. **Classified partial items are visible only with** `Completed with Limitations`, the evaluated scope, and the excluded scope. Visible does not mean complete.
4. **A partial result is distinguished from a complete result** by `completion_state` plus the coverage fields. The distinction is carried in the record, not left to presentation.
5. **A comparison without complete outcome coverage does not raise a reprocessing inconsistency.** It records `Inconsistency Status: Undetermined` with the reason. It must never record "no inconsistency" and must never state "inconsistency present", because a difference may exist on an unclassified boundary. Evidence unavailability is not a lack of outcome coverage and is governed by §3.4.4.
6. **A failed comparison raises no finding of any kind.** It never produces a difference set, never a zero-difference result, and never an inconsistency.
7. **Excluded coverage is counted, not described vaguely.** The number of excluded boundaries and unidentifiable outcomes is stated.
8. **Two coverage dimensions are recorded separately.** **Outcome coverage** means boundary evaluation and identity resolution. It decides whether classifications are complete and whether an inconsistency may be stated definitively. **Evidence coverage** means whether supporting evidence packets can be retrieved. Evidence unavailability alone never makes an outcome undeterminable (§3.4.4).
9. **Diagnostic partial items are not Comparison Items.** A partial record captured before a failure is a **diagnostic partial item**. It is marked `Diagnostic` and `Incomplete`, and it stays under its own failed attempt. It is never counted, never classified, never summarised in a per-boundary summary, never placed in an uncompared group, and never presented as a Difference Set. It carries no classification (`Added`, `Dropped`, `Changed`, `Regrouped`, `Unchanged`) and no inconsistency status.
10. **Diagnostic retention does not weaken insert-once or history.** Retaining diagnostic partial items for a failed attempt does not make any record updatable. A diagnostic partial item is written once, inside its failed attempt, and is never revised, promoted, or merged into a later attempt. Baseline and target runs, outcomes, dispositions, and evidence packets stay unchanged.

`[Verified Fact]` The `Identical Condition` plus **complete outcome coverage** plus non-empty difference set is the **reprocessing inconsistency** of `PR-061`. It is recorded as a run-level technical condition referencing the comparison, is visible in comparison output, and is never presented as a financial discrepancy. Complete outcome coverage includes a `Completed with Limitations` result whose only limitation is unavailable evidence (§3.4.4).

#### 3.4.3 Separation Guardrails

`[Project Decision]` A comparison result:

- is **not** a financial discrepancy, and never appears in a discrepancy category, count, or report section;
- is **not** a boundary disposition, and never changes, adds, or removes a disposition;
- **never** modifies, overwrites, or supplements a historical run, outcome, comparison unit, or evidence packet;
- **never** auto-resolves an exception, closes a case, assigns an owner, or recommends a financial action (`PR-052`, `OQ-016`);
- carries no correctness verdict for either run (`BR-018`, `BR-022`, invariant 9);
- states that consistency does not prove correctness, per `PR-070`.

`[Verified Fact]` Only a new run can produce different boundary dispositions. Comparison is an analytical layer above immutable history.

`[Project Decision]` Comparison-scoped technical conditions stay in the comparison tables, as approved in `ADR-012` (Phase 8.12). A `run_comparison_technical_condition` row belongs to one comparison and records comparison-related technical facts, such as the `Identical Condition` difference or an unavailable evidence limitation. It has comparison-specific ownership and lifecycle. It is not a stage-level `technical_processing_condition` row and must not be stored there, and `technical_processing_condition` carries no comparison scope. The two models are not merged.

#### 3.4.4 Evidence Availability and Classification Completeness

`[Project Decision]` Comparison reads two kinds of data. They are kept apart, because they answer different questions.

| Data | Content | Role | If Unavailable |
| :--- | :--- | :--- | :--- |
| **Recorded outcome attributes** | The immutable outcome record of the run: boundary, recorded anchor side and anchor reference, disposition, reason or unresolved marker, compared amount concepts and values, recorded composition (members and arity), outcome reference, and boundary evaluation status | Decides identity, pairing, and classification (§3.2, §3.3) | The classification is affected. An absent anchor value makes the outcome `Unidentifiable`; an absent boundary evaluation status makes that boundary excluded (§3.1.1, §3.4.2). |
| **Supporting evidence** | The evidence packet and what it contains: source records, matching attempts, and the trace that explains a recorded outcome | Explains why a recorded outcome exists; available for inspection when an item is examined | The classification is **not** affected. The packet reference is retained and reported as `Unavailable`. |

`[Project Decision]` **A missing Evidence Packet does not block outcome classification.** When a referenced evidence packet cannot be retrieved:

- an item that is determinable from recorded outcome attributes is still classified as `Added`, `Dropped`, `Changed`, `Regrouped`, or `Unchanged`. The outcome difference is **not** hidden;
- the outcome is **not** reclassified as `Unidentifiable`, and the item is **not** moved to an uncompared group;
- the limitation `Evidence Unavailable` is recorded, with the evidence packet reference, the run, the affected item, and a count;
- the item's evidence references are presented with an explicit unavailable state, never omitted.

`[Project Decision]` **When evidence unavailability makes the comparison `Completed with Limitations`.** If at least one referenced evidence packet for an item in the evaluated scope cannot be retrieved, the comparison state is `Completed with Limitations`. This holds even when every boundary was fully evaluated and every outcome is identifiable, because the evidence coverage statement is then not full. Classifications and counts stand unchanged. If every referenced packet is retrievable, no evidence limitation is recorded.

`[Project Decision]` **What still prevents a definitive inconsistency finding.** `Inconsistency Status` stays `Undetermined`, and neither `Present` nor `Absent` is stated, only when one of these holds:

1. a boundary in scope has incomplete evaluation and is therefore excluded;
2. an outcome in scope is `Unidentifiable`;
3. an identity in scope is reported as `Collision`;
4. an identity in scope is reported as `Anchor Side Mismatch`;
5. the comparison is `Failed` or `Refused`.

**Unavailable evidence is not in that list.** When outcome coverage is complete, a difference set that is non-empty under `Identical Condition` is still recorded as `Present`, and an empty one as `Absent`, with the evidence limitation recorded beside the finding. The finding describes recorded outcomes; it does not claim that any packet was inspected.

`[Verified Fact]` This design invents no retention or evidence policy. It states no retention duration, no deletion rule, no re-derivation of a missing packet, and no replacement packet. Whether evidence is ever removed, and for how long it is kept, stays outside this document.

---

### 3.5 Execution, Initiation, and Persistence

| Aspect | Design |
| :--- | :--- |
| **Responsible component** | Component `14. Reprocessing and Comparison` ([component-architecture.md](../04-architecture/component-architecture.md) §5). It reads preserved run, outcome, unit, and evidence records; it writes only comparison records and comparison-scoped technical conditions. It is not part of the Matching Engine and does not re-run matching. |
| **Inputs** | Baseline run identity; target run identity; declared boundary scope; initiation origin. No other input affects classification. |
| **Outputs** | One comparison result (§3.4), or one refusal; zero or more comparison-scoped technical conditions; the reprocessing-inconsistency condition when §3.4.2 permits it. |
| **Synchronous or separate** | `[Project Decision]` **A separate operation.** It is not a step of reconciliation execution, not inline with run completion, and never awaited by a run. Justification: both runs must already be terminal (precondition 6, §3.1.1); comparison must be repeatable without mutating history; comparison failure must not affect a completed run; comparison cost must not be coupled to reconciliation cost. |
| **Persistence** | Comparison header and items are insert-once. A comparison has its own derived input identity (§3.5.4). Items reference baseline and target outcomes by composite key `(run_id, outcome_id)`, so an item cannot reference an outcome from a run other than its stated baseline or target. A `Completed` or `Completed with Limitations` attempt persists Comparison Items (§3.4.1). A `Failed` attempt persists no Comparison Item; it may persist **diagnostic partial items** under its own attempt, marked `Diagnostic` and `Incomplete` (§3.4.2). Diagnostic partial items are excluded from every count, per-boundary summary, Difference Set, and inconsistency statement, and are never merged with the items of another attempt. A `Refused` attempt persists the refusal header and reason, with no items. |
| **Failure isolation** | `[Project Decision]` A comparison failure affects **only** the comparison. The target run stays terminal with its recorded outcomes and dispositions. No run status changes, no outcome changes, and no investigation status changes. Diagnostic partial items, where retained, stay inside the failed attempt and change nothing in either run. |
| **Concurrency and scheduling** | Not defined here. No scheduler, no queue, no retry policy, and no concurrency guarantee is invented. `[Assumption]` Initiation is event-driven at a run's terminal transition, or driven by an explicit request; it is not a timed job. |

#### 3.5.1 Initiation Paths

`[Project Decision]` The operation has two defined initiation paths. Both produce the same operation and the same record structure; only the initiation origin differs. The **explicit request** path is decided. The **automatic initiation** path is **Proposed and pending Q-3** (§3.9). Until the Project Owner decides Q-3, this document does not treat automatic initiation as approved behaviour.

| Initiation path | Status | Trigger | Baseline Selection | Permitted Comparability |
| :--- | :--- | :--- | :--- | :--- |
| **Explicit request** | `[Project Decision]` | A caller states a baseline run, a target run, and a boundary scope | Caller supplied | `Identical Condition`, `Different Declared Condition`, or refused |
| **Automatic initiation** | `[Open Question]` Q-3 pending — Proposed only | The target run reaches a terminal state (completed, or completed with limitations) | System selected by the rule below | **Only** `Identical Condition` |

`[Open Question]` **Proposed automatic baseline selection rule** (pending Q-3), so the choice is deterministic and not invented at run time:

1. **The target run is never a candidate for its own baseline.** The baseline and the target must be two distinct run identities. A comparison of a run with itself is not a valid automatic comparison, and the automatic path never produces one.
2. **Only a run that precedes the target is a candidate.** A candidate must have a recorded run start time earlier than the target run's recorded run start time. A run that started at the same time or later is never an automatic baseline.
3. **A candidate must also be eligible on content.** It must be terminal, and it must have the same snapshot reference, the same rule/configuration version reference, the same identity definition reference, and a declared boundary scope containing the target's evaluated scope.
4. **Among eligible earlier candidates, take the run with the latest recorded run start time.** This is the deterministic latest-eligible-baseline rule.
5. **If exactly one eligible earlier candidate remains, compare the target against it.**
6. **If no eligible earlier run exists, no automatic comparison is initiated.** The reason is recorded on the target run's comparison context as `No Eligible Baseline`. This is not an error, not a limitation of the run, and not a finding. It covers every case: no earlier run at all, no earlier eligible run, and no run other than the target itself.
7. **No later attempt is made.** The design waits for no future run and schedules no re-evaluation when a later run appears. The absence is recorded once, at the target's terminal transition. A comparison can still be requested explicitly.
8. **If two eligible earlier candidates share the same recorded run start time, no automatic comparison is initiated.** The reason is recorded as `Ambiguous Baseline`. The comparison can still be requested explicitly.
9. **A failed, interrupted, or partial run is never used as an automatic baseline.**

`[Open Question]` **Proposed limit: automatic comparison is restricted to identical declared conditions** (pending Q-3). The proposed automatic path never compares across a different snapshot, a different rule version, or a different identity definition. A difference under changed inputs is a normal consequence of the change and is not the repeatability condition that `PR-061` describes. A caller who wants such a comparison states it explicitly as a `Different Declared Condition` request.

#### 3.5.2 Duplicate and Repeated Triggers

| Situation | Behavior |
| :--- | :--- |
| Same ordered pair and scope requested twice, first attempt `Completed` | The stored comparison is returned. No second record is created, and no second inconsistency is raised. |
| Automatic initiation (if enabled by Q-3) fires for a pair that already has a `Completed` comparison | Same as above; the stored comparison is returned and no new record is created. |
| Previous attempt `Completed with Limitations` or `Failed` | A new **attempt** is created under the same input identity, and both attempts are retained. The newer attempt is the current result. The older attempt is not deleted, because it records what was observed at that time. Items of the newer attempt are separate from any diagnostic partial items of an older `Failed` attempt; the two are never merged (§3.4.2). |
| Reversed pair (target and baseline swapped) | A different input identity. A distinct comparison is created, with `Added` and `Dropped` mirrored. |
| Different declared scope for the same pair | A different input identity. A distinct comparison is created. |

`[Project Decision]` At most one `Completed` comparison exists per input identity. That is a design property of the operation, not a database or concurrency guarantee.

#### 3.5.3 What Automatic Initiation Does Not Change

`[Open Question]` Whether Q-3 is approved or not, automatic initiation would not change the following (pending Q-3):

- adds no step to reconciliation execution and no dependency from a run to a comparison;
- creates no user-facing trigger, notification, or interaction assumption;
- creates no scheduling, retry, or recovery behavior;
- does not make comparison mandatory for a run to be complete or reviewable;
- does not change any run status, disposition, or evidence packet.

#### 3.5.4 Immutable Comparison Input Identity

`[Project Decision]` Every input that can change a classification is part of the comparison's input identity. The identity is a derived value, not a new stored object type and not a database key design.

```
comparison_input_identity =
    ordered( baseline_run_ref , target_run_ref )
  + ordered sorted( declared boundary scope )
  + baseline_identity_definition_ref
  + target_identity_definition_ref
  + baseline_snapshot_ref , target_snapshot_ref
  + baseline_rule_version_ref , target_rule_version_ref
```

| Element | Why it is included | Immutable? |
| :--- | :--- | :--- |
| **Ordered baseline and target runs** | Reversing the pair mirrors Added and Dropped, so order changes the result | Yes. Run identity is allocated once and never reassigned (`PR-056`). |
| **Boundary scope** | A different scope classifies a different population | Yes, as a declared value on the comparison |
| **Identity definition references** | A different identity law pairs different outcomes | Yes. The reference is part of the immutable rule/configuration version. |
| **Snapshot references** | Snapshot drives the comparability state | Yes. Snapshots are insert-once (§3.2 of the canonical model). |
| **Rule/configuration version references** | Rule version drives the comparability state and the recorded outcomes | Yes. A new rule version is a new run input (`PR-059`). |
| **Period context** | Reported and used in limitations, not used to reclassify | Excluded from identity. Reported on the record instead. |
| **Initiation origin and attempt number** | Explains why a comparison exists | Excluded from identity. Recorded on the record instead. |

`[Project Decision]` Because every included element is insert-once, the input identity is immutable once computed. A change to any included element is a **different** comparison, not a revision of the existing one.

`[Project Decision]` Repeat behavior when the context has changed:

| Situation | Behavior |
| :--- | :--- |
| A referenced run is no longer retrievable | Refused. Condition `Run Unavailable`. No cached result is reused. |
| A referenced run's recorded outcomes are intact and unchanged (the normal case) | Repeat resolves to the same input identity (§3.5.2). |
| A referenced run appears to have changed | Refused. Condition `Comparison Context Changed`. Historical outcomes are immutable, so this indicates a defect or a corrupted store, not a legitimate revision. Comparison never silently rebuilds itself against the new content. |
| Scope or pair differs | Different input identity. New comparison. |

`[Verified Fact]` No physical identifier or concurrency mechanism is specified here. How the derived identity is stored and enforced remains a persistence design concern ([physical-database-design.md](./physical-database-design.md)).

---

### 3.6 Interface Behavior

`[Open Question]` The Finance Operations interaction model is unresolved (`OQ-006`). This section defines **observable behavior only**. It names no endpoint, command, flag, screen, or layout.

| Observable Behavior | Requirement |
| :--- | :--- |
| **Request a comparison** | A caller states a baseline run, a target run, and a boundary scope. The interface never selects runs for the user and never defaults the pair. |
| **Request a comparison on a non-terminal run** | Refused with condition `Run Not Terminal`, naming the run and its recorded status. No partial, provisional, or preview result is shown, and the refusal is never shown as "no differences" (§3.1.1). |
| **See comparability before results** | The response states `Identical Condition`, `Different Declared Condition`, or `Not Comparable` **before** any difference, and names the differing context when it is not identical. |
| **See completion state before counts** | The response states `Completed`, `Completed with Limitations`, `Failed`, or `Refused`, with evaluated scope and excluded scope, before any count. |
| **See the difference set** | Differences are returned per boundary, each with identity, classification, both dispositions, both compositions, both evidence references, and the difference detail. Counts are per boundary and per classification. |
| **See what was not compared** | Unidentifiable outcomes, collisions, anchor side mismatches, excluded boundaries, and unavailable evidence are returned as explicit groups and limitations, not omitted. |
| **See the inconsistency state honestly** | The response states `Present`, `Absent`, or `Undetermined`. `Undetermined` is used when outcome coverage is not complete, or when the comparison failed or was refused. It is never shown as `Absent`. Unavailable evidence is stated as a separate limitation and does not by itself change the inconsistency state (§3.4.4). |
| **No implied action** | The interface offers no resolve, close, accept, assign, approve, or adjust action from a comparison result. There is no "correct run" control. |
| **No implied correctness** | Presentation states that a comparison describes differences between recorded outcomes, and that consistency is not correctness. |
| **Repeat safety** | Repeating the same request returns the same completed comparison; the interface does not present it as a new finding. |
| **No implied automatic behaviour** | The interface does not promise that a comparison exists for every run. A run may have no comparison, and the reason is visible when one was intended but not initiated. |

`[Project Decision]` Comparison output is a technical and analytical output available to both audiences, with boundary and evidence context. It is not a Finance Operations workflow surface until `OQ-006` is decided, and it never carries financial decision authority.

`[Verified Fact]` Automatic initiation (§3.5.1) is proposed only and pending Q-3. It introduces no interface commitment. It creates no notification, no inbox, and no prompt. It only means a comparison record may already exist when a caller asks for one.

---

### 3.7 What `OQ-004` Does and Does Not Block

`[Verified Fact]` `OQ-004` asks: *"What exact business rules, tolerance boundaries (if any), and ambiguity criteria constitute Conservative Matching in `02-domain/`?"* It is a matching-rules question. It does not ask how two recorded outcome sets are compared.

| Part of this design | Status | Reason |
| :--- | :--- | :--- |
| Comparison as an explicit capability with its own operation and identity | **Derivable now** | `PR-060`, `PR-061`, `PR-068`, `BR-018`, `CAP-039`, `ADR-010` (Proposed) |
| Preconditions, comparability states, refusal conditions | **Derivable now** | `PR-056`–`PR-062` |
| Identity structure: boundary plus anchor side plus anchor reference; composition excluded | **Derivable now** | `PR-060` declared identity; `ASM-013` no universal cross-source identifier; `BR-002`, `PR-048` provenance |
| Identity states, collision handling, unidentifiable reporting | **Derivable now** | `BR-013`, `BR-014`, `BR-022` (no arbitrary selection, no invention) |
| Four classifications with precedence, including arity change as regroup | **Derivable now** | `PR-060`, `PR-068` naming; `PR-061` scope |
| Comparison result, completion states, input identity, repeat behavior, failure isolation | **Derivable now** | `PR-058`, `PR-062`, `BR-017`; `ADR-010` (Proposed) |
| Interface-neutral observable behavior | **Derivable now** | `PR-068`; `OQ-006` respected |
| **Which anchor side and anchor member role each boundary declares** | **Blocked by `OQ-004`** | This is a comparison-unit definition question. |
| **Which supplied reference is the anchor reference, and how collisions are discriminated** | **Blocked by `OQ-004`** | Reference choice is part of the unit definition. |
| **Whether declared tolerances or ambiguity criteria affect which attributes count as a material change** | **Blocked by `OQ-004`** | Tolerance policy is a matching rule. |
| Final matching rules that produce the compared dispositions | **Blocked by `OQ-004`** | Comparison reads dispositions; it does not create them. |

`[Project Decision]` The design therefore resolves the mechanism and the identity structure, and leaves the rule content open. Until `OQ-004` is decided, a run declares a provisional identity definition, and a comparison is valid **relative to that declaration**. This is the provisional-rule labeling already allowed by `PR-020`.

`[Verified Fact]` Consequence to keep visible: with a provisional anchor rule, some regroupings will be reported as unidentifiable rather than detected. That is the correct outcome. Inventing an anchor rule would decide `OQ-004` by accident.

---

### 3.8 Domain Guardrails

These are mandatory and are not weakened by any later design.

1. `[Project Decision]` **Reprocessing consistency does not prove financial correctness.** A comparison with no differences is not evidence that either run is right (`BR-018`, `BR-022`, invariant 9).
2. `[Project Decision]` **A run-level inconsistency is not a financial discrepancy.** It is a technical condition about execution repeatability (`PR-061`).
3. `[Project Decision]` **Historical outcomes are immutable.** Comparison never writes to a run, outcome, unit, composition, or evidence packet.
4. `[Project Decision]` **No fabricated outcomes.** Missing outcomes from failed, interrupted, or partial runs stay `Unavailable`, never `Dropped`.
5. `[Project Decision]` **No automatic resolution.** Comparison results never close, resolve, approve, or escalate anything (`PR-052`, `OQ-016`).
6. `[Project Decision]` **No silent identity guessing.** Unidentifiable outcomes, collisions, and anchor side mismatches are reported, never paired.
7. `[Project Decision]` **No cross-boundary blending.** Counts and classifications stay per boundary (`BR-001`, `PR-063`).
8. `[Project Decision]` **No classification as financial severity.** `Added`, `Dropped`, `Changed`, and `Regrouped` carry no severity, impact, or risk rating.
9. `[Project Decision]` **No certainty about undetectable regrouping.** When the anchor is not stable and unique, the comparison states that a regrouping may exist but cannot be identified. It does not guess.
10. `[Project Decision]` **No partial result presented as complete.** `Completed with Limitations` and `Failed` are always labelled and always carry their excluded scope.
11. `[Project Decision]` **No financial meaning from provenance.** A difference in `disposition_provenance` is never classified as `Changed Outcome`, `Regrouped Outcome`, `Unchanged`, `Added`, or `Dropped`. It is reported as a `Provenance Mismatch` uncompared group and an explicit declared limitation (`ADR-011`).

### 3.9 Proposed Open-Question Entries (Identifier Not Assigned)

`[Open Question]` Three semantic choices are not derivable from existing approved documents. They are recorded here as **proposed register entries**. No new `OQ` identifier is assigned; assigning one is the Project Owner's decision (`DOCUMENTATION_STANDARDS.md` §5.6). Until decided, the recommended default in each row is used and is labelled provisional. **All three remain pending.**

| # | Exact Question | Impact If Unanswered | Recommended Default (provisional) |
| :---: | :--- | :--- | :--- |
| **Q-1** | When two runs declare **different** identity definitions, must comparison be refused, or may a declared mapping be applied? | Without an answer, a comparison could silently pair outcomes under two different identity laws. | Refuse as `Not Comparable`. No mapping. |
| **Q-2** | Must a boundary with `Unidentifiable` outcomes be excluded from classification, or only reported alongside it? | Excluding it hides a real difference set; including it without a statement overstates coverage. | Classify resolved identities and report `Unidentifiable` outcomes separately with counts and reasons. |
| **Q-3** | Should comparison be initiated automatically when a run completes, or only on explicit request? | The trigger point decides whether an inconsistency is reported without a human request. | `[Proposed, not approved]` Initiate automatically when exactly one eligible earlier baseline exists under `Identical Condition`; otherwise wait for an explicit request. |

`[Verified Fact]` **Affected contracts by question.** Q-1 affects `identity_definition_ref`, the comparability state, and the `Not Comparable` precondition in the Comparison Result Contract. Q-2 affects `identity_state = Unidentifiable`, per-boundary counts, excluded or uncompared groups, and `Completed with Limitations`. Q-3 affects only who starts the operation, creation and repeat handling of `run_comparison` records, and any automatic trigger contract. Q-3 does not change the comparison computation or the comparison result contract.

`[Assumption]` **Smallest consistent resolution (proposal only).** The Project Owner decides `Q-1`–`Q-3`, or explicitly defers them. Until then, the recommended defaults stay provisional, no new `OQ` identifier is assigned, and no implementation may treat automatic initiation as approved. Reconciling the document approval metadata does not resolve `Q-1`–`Q-3`. This sweep records the questions and does not decide them.

`[Project Decision]` On `2026-12-29`, the Project Owner deferred `Q-1`, `Q-2`, and `Q-3`. All three remain pending. Their recommended defaults stay provisional. No `OQ` identifier is assigned. Run Comparison implementation and these questions remain outside Phase 8.8, and they do not block the two supported matching boundaries.

`[Project Decision]` On `2026-12-31`, the Project Owner kept `Q-1`, `Q-2`, and `Q-3` pending for Phase 8.13. Phase 8.13 does not resolve different identity definitions (`Q-1`), unidentifiable outcomes, identity collisions, or cross-snapshot regrouping policy (`Q-2`), or automatic comparison initiation (`Q-3`). The cross-snapshot `Regrouped Outcome` limitation in §3.3 remains an implementation limitation, not a decided policy.

`[Project Decision]` **Status of automatic initiation in this document.** Automatic initiation is a **proposal**. It is pending Q-3 in every place it appears: §2.2 (lifecycle arrow), §3.5.1 (initiation paths and baseline selection rule), §3.5.2 (repeated triggers), §3.5.3 (what it does not change), §3.6 (no interface commitment), §4.3 (verification scenarios), §6 (assumption), and §9 (change history). No default here is approved, and no `OQ` identifier is assigned.

`[Project Decision]` **The comparison mechanism does not depend on Q-3.** Comparison is a separate operation with its own input identity, attempts, and persistence, whether it is initiated by a request or (if approved) by a run's terminal transition. Reconciliation execution never calls, waits for, or depends on a comparison (`§3.5`). Deciding Q-3 changes only who starts the operation, never what it computes.

`[Verified Fact]` `OQ-006` remains a separate open question for the interaction surface. Automatic initiation under Q-3 creates no interface commitment (§3.6).

---

## 4. Verification

`[Verified Fact]` These scenarios are verification obligations for the Testing Strategy. They are stated as scenarios and expected behavior, not as test code. Synthetic scenario construction remains with [synthetic-data-generator-design.md](./synthetic-data-generator-design.md) (`OQ-005`).

### 4.1 Identity and composition

| # | Scenario | Expected Behavior |
| :---: | :--- | :--- |
| 1 | Identical runs, identical outcomes | `Identical Condition`, `Completed`; every identity `Paired` and `Unchanged`; no inconsistency. |
| 2 | Added outcome | Resolved in target only, baseline boundary fully evaluated; `Added`; baseline side `Absent`; no fabricated baseline evidence. |
| 3 | Dropped outcome | Resolved in baseline only, target boundary fully evaluated; `Dropped`. |
| 4 | Changed disposition | Paired; different disposition; `Changed`; both dispositions recorded; no correctness judgement. |
| 5 | Changed attribute without disposition change | Paired; different reason category or compared amount; `Changed`; detail records the attribute. |
| 6 | Split payout: `1:1` becomes `1:N`, anchor stable | Paired by the anchor; same disposition; arity and member set differ; `Regrouped`. **Not** one Added plus one Dropped. |
| 7 | Grouped payout: `N:1` becomes `1:1`, anchor stable | Same identity; `Regrouped`; both compositions recorded. |
| 8 | Match group gains one member | Same anchor; `Regrouped`; the added member is not a separate `Added` outcome. |
| 9 | Anchor reference unavailable in the target | Target outcome `Unidentifiable`; reported in the uncompared group; no classification; no pairing by amount or date. |
| 10 | Anchor role selects two members | `Unidentifiable` with reason `Anchor Not Selectable`; no classification. |
| 11 | Anchor reference collision within one run | Technical condition `Identity Definition Collision`; affected units `Unidentifiable`; comparison does not pick one unit. |
| 12 | Anchor side mismatch between runs | Pairing result `Anchor Side Mismatch`; no classification; limitation recorded. |
| 13 | Regrouping that moves the anchor | Two different identities; reported as `Added` and `Dropped`, or as unidentifiable; the limitation states that a regrouping may be present but is not identifiable. **No `Regrouped` claim.** |
| 14 | Candidate sets differ, both ambiguous | `Regrouped`; no ranking; the ambiguity is not resolved. |
| 15 | Ambiguous in one run, confirmed in the other | `Changed`; no confirmation and no assumption that one run is right. |

### 4.2 Conditions, initiation, and states

| # | Scenario | Expected Behavior |
| :---: | :--- | :--- |
| 16 | Different snapshots | `Different Declared Condition`; classifications produced and labelled; **no** reprocessing inconsistency. |
| 17 | Different rule versions | `Different Declared Condition`; classifications labelled; no reprocessing inconsistency. |
| 18 | Different identity definitions | Refused as `Not Comparable`, reason `Identity Definition Mismatch`; no items; never presented as zero differences. |
| 19 | Different period context | Both periods recorded on the header and on every count; `Period Context Mismatch` limitation; no cutoff policy applied. |
| 20 | Period context absent | `Period Context Unavailable`; no period inferred. |
| 21 | Requested scope includes a boundary not declared in both runs | Refused with `Scope Outside Run Declaration`. |
| 22 | Automatic initiation, exactly one eligible earlier baseline | Comparison created with origin `Automatic`; baseline is the most recent eligible run that precedes the target. |
| 23 | Automatic initiation, no eligible baseline | No comparison created; context reason `No Eligible Baseline`; target run unaffected. |
| 24 | Automatic initiation, two candidates with the same start time | No comparison created; reason `Ambiguous Baseline`; explicit request still possible. |
| 25 | Automatic initiation would cross snapshots or rule versions | Not initiated. Only `Identical Condition` is eligible. |
| 26 | Partial run as a potential automatic baseline | Rejected as a candidate; a failed or partial run is never an automatic baseline. |
| 27 | Boundary with incomplete evaluation | Boundary excluded with `Boundary Evaluation Incomplete`; its outcomes never classified `Dropped` or `Added`; other boundaries still compared. |
| 28 | Comparison completed with limitations | State `Completed with Limitations`; excluded scope and uncompared groups visible; inconsistency status `Undetermined`, never `Absent`. |
| 29 | Comparison execution failed | State `Failed`; no difference set; no inconsistency; the target run remains terminal with unchanged outcomes and dispositions. |
| 30 | Refused comparison | State `Refused`; no items; cannot be read as zero differences. |
| 31 | Repeated request after `Completed` | The stored comparison is returned; no second record; no duplicate inconsistency. |
| 32 | Repeated request after `Completed with Limitations` or `Failed` | A new attempt is created under the same input identity; the earlier attempt is retained; the newer attempt is the current result. |
| 33 | Reversed pair | Distinct input identity; `Added` and `Dropped` mirrored; recorded as a separate comparison. |
| 34 | Repeat request after the comparison context changed | Either the same input identity resolves to the stored result, or the operation is refused with `Comparison Context Changed`. It never silently rebuilds. |
| 35 | Immutability under comparison | Baseline and target runs, outcomes, compositions, and evidence packets unchanged after comparison, including after a partial or failed comparison. |
| 36 | Inconsistency requires full coverage | `Identical Condition` with any excluded boundary or unidentifiable outcome does not raise an inconsistency; it records `Undetermined`. |

### 4.3 Baseline selection and evidence availability

| # | Scenario | Expected Behavior |
| :---: | :--- | :--- |
| 37 | Automatic initiation, and the target run is the only terminal run | The target is excluded from its own baseline candidates; no self-comparison; context reason `No Eligible Baseline`; an explicit request is still possible. |
| 38 | Automatic initiation, and the only eligible run started after the target | Not eligible, because a baseline must precede the target; context reason `No Eligible Baseline`; the absence is recorded once and not re-evaluated when a later run appears. |
| 39 | Automatic initiation with several eligible earlier runs | The run with the latest recorded run start time is selected; a later-starting run and the target itself are never selected. |
| 40 | Missing evidence packet, and a difference is determinable from recorded outcome attributes | The item stays classified (for example `Changed`); the difference is not hidden and the outcome is not moved to an uncompared group; limitation `Evidence Unavailable` with the packet reference and affected item; state `Completed with Limitations`. |
| 41 | Missing evidence packet, and no recorded difference under `Identical Condition` | Items stay `Unchanged`; limitation `Evidence Unavailable`; inconsistency recorded as `Absent`, **not** `Undetermined`; evidence references shown with an explicit unavailable state. |
| 42 | Missing evidence packet, and a boundary was excluded for incomplete evaluation | `Inconsistency Status: Undetermined`, and the stated cause is the excluded boundary, not the missing evidence. |

### 4.4 Terminal-state and failed-comparison behavior

| # | Scenario | Expected Behavior |
| :---: | :--- | :--- |
| 43 | Either run is non-terminal: still executing, or interrupted with no final status | Refused with condition `Run Not Terminal`, naming the run and its recorded status. No boundary evaluated, no Comparison Item, no diagnostic partial item, no inconsistency. The refusal is never shown as "no differences". The same request may be repeated after both runs are terminal. |
| 44 | Comparison execution fails after some partial records were captured | State `Failed`. The captured records are **diagnostic partial items** only, retained under that attempt and marked `Diagnostic` and `Incomplete`. They are not counted, not classified, not summarised, not placed in an uncompared group, and never presented as a Difference Set. No inconsistency is raised. A later attempt creates its own items and never merges with them. |

`[Project Decision]` Scenarios 1, 22–26, 29–44 are **structural** obligations and are verifiable now. Scenarios 2–21 depend on the declared identity definition and on provisional rules (`OQ-004`); their structural expectations are verifiable now, and their exact expected dispositions remain provisional until `OQ-004` is decided.

---

## 5. Traceability

| Technical Design Element | Product Requirement | Business Requirement | Capability | Decision |
| :--- | :--- | :--- | :--- | :--- |
| Preconditions, comparability states, period and scope handling (§3.1) | `PR-060`, `PR-068`, `PR-056`, `PR-059`, `PR-038` | `BR-018` | `CAP-039` | `ADR-010` (Proposed) |
| Anchor-based stable identity, declarations, identity states (§3.2) | `PR-060`, `PR-048`, `PR-051` | `BR-002`, `BR-013`, `BR-018` | `CAP-036`, `CAP-039` | `ADR-010` (Proposed) |
| Classification semantics and precedence (§3.3) | `PR-060`, `PR-061`, `PR-068` | `BR-018`, `BR-022` | `CAP-039` | — |
| Comparison result and completion states (§3.4) | `PR-061`, `PR-062`, `PR-070`, `PR-052` | `BR-001`, `BR-018`, `BR-022` | `CAP-029`, `CAP-039` | `ADR-008`, `ADR-010` (Proposed) |
| Evidence availability and classification completeness (§3.4.4) | `PR-048`, `PR-051`, `PR-068`, `PR-070` | `BR-002`, `BR-018` | `CAP-036`, `CAP-039` | `ADR-010` (Proposed) |
| Initiation paths, automatic baseline selection, input identity, persistence, failure isolation (§3.5) | `PR-058`, `PR-056`, `PR-057` | `BR-018` | `CAP-035`, `CAP-037`, `CAP-038`, `CAP-039` | `ADR-006` (Accepted), `ADR-010` (Proposed) |
| Interface behavior (§3.6) | `PR-068` | `BR-018` | `CAP-039` | `OQ-006` open |

---

## 6. Assumptions and Open Questions

- `[Assumption]` The identity definition is stored as part of the rule/configuration version rather than as a separate versioned artifact. This is the simplest structure consistent with `PR-056` and `PR-059`; a separate artifact would require a new identifier convention.
- `[Assumption]` One anchor record exists per unit under a declared anchor member role. Where the business grouping cannot supply one, the outcome is unidentifiable; this is a declared limitation of the model, not a defect to be worked around by guessing.
- `[Assumption]` Comparison is scoped to boundary outcomes. Stage-level processing outcomes are retained and visible but are not classified as Added, Dropped, Changed, or Regrouped, because `PR-060` and `PR-068` name outcome comparison and stage outcomes are a separate dimension (`BR-001`).
- `[Assumption]` If Q-3 approves automatic initiation, it would be event-driven at a run's terminal transition, and otherwise driven by an explicit request. No scheduler, queue, retry, or concurrency mechanism is proposed.
- `[Assumption]` A recorded outcome carries the attributes that classification needs. An evidence packet is a supporting artifact for inspection, not the source of classification (§3.4.4). No evidence retention policy is proposed here.
- `[Open Question][OQ-004]` Anchor side, anchor member role, anchor reference choice, and tolerances remain open; §3.7 states the split.
- `[Open Question][OQ-006]` Interaction surface remains open; §3.6 states observable behavior only.
- `[Open Question][OQ-023]` Period cutoff remains open; period context is reported, never normalised.
- `[Open Question]` Proposed entries Q-1, Q-2, Q-3 in §3.9 were deferred by the Project Owner on `2026-12-29` and remain **pending**; no identifier is assigned and no default is approved.

---

## 7. Relationship to Other Technical Design Documents

| Document | Alignment Made |
| :--- | :--- |
| [technical-design-overview.md](./technical-design-overview.md) | Adds Run Comparison as a primary design area and points here for comparison semantics. |
| [persistence-and-run-management-design.md](./persistence-and-run-management-design.md) | Run history stays separate from comparison; comparison is a defined mechanism, not a provisional one. |
| [error-handling-and-idempotency-design.md](./error-handling-and-idempotency-design.md) | Comparison-scoped technical conditions, including reprocessing inconsistency, are defined here. |
| [api-and-cli-design.md](./api-and-cli-design.md) | The historical-runs and comparison capability references real comparison behavior, with `OQ-006` still open. |
| [data-contracts-and-schemas.md](./data-contracts-and-schemas.md) | Holds the Comparison Result contract and the identity definition reference. |
| [physical-database-design.md](./physical-database-design.md) | Holds comparability state, completion state, identity definition references, identity key, and identity state columns. |
| [matching-engine-design.md](./matching-engine-design.md) | Matching produces dispositions; comparison consumes recorded dispositions. |
| [reconciliation-execution-design.md](./reconciliation-execution-design.md) | Run execution ends at outcomes; comparison is a separate operation afterwards. Automatic initiation is not an execution step. |
| [exception-and-investigation-design.md](./exception-and-investigation-design.md) | Comparison results are technical and analytical context, never investigation closure. |
| [testing-strategy-and-technical-verification.md](./testing-strategy-and-technical-verification.md) | §4 scenarios are verification obligations. |
| [synthetic-data-generator-design.md](./synthetic-data-generator-design.md) | The generator may produce repeated-run and differing-condition scenario inputs. |
| [canonical-data-model.md](../05-data-architecture/canonical-data-model.md) | Input Snapshot is the fixed input set that comparability relies on. |

`[Verified Fact]` Two points in this revision go beyond what the peer documents currently state, and they do not contradict them: anchor-based identity (§3.2) and automatic initiation (§3.5.1, proposed and pending Q-3). The peer documents describe comparison as a separate operation and comparison context as retained; both remain true.

---

## 8. References

Governing:
- [DOCUMENTATION_STANDARDS.md](../DOCUMENTATION_STANDARDS.md)
- [technical-design-overview.md](./technical-design-overview.md)

Product, business, and domain:
- [product-requirements.md](../03-product/product-requirements.md) (`PR-048`, `PR-051`, `PR-056`–`PR-062`, `PR-068`, `PR-070`)
- [product-scope-and-mvp.md](../03-product/product-scope-and-mvp.md) (`CAP-035`–`CAP-039`)
- [business-requirements.md](../01-business/business-requirements.md) (`BR-018`, `BR-022`)
- [assumptions-and-constraints.md](../01-business/assumptions-and-constraints.md) (`OQ-004`, `OQ-006`, `OQ-023`)
- [reconciliation-domain-model.md](../02-domain/reconciliation-domain-model.md) §6.4, §9
- [discrepancy-and-exception-taxonomy.md](../02-domain/discrepancy-and-exception-taxonomy.md)

Architecture and data architecture:
- [architecture-decisions.md](../04-architecture/architecture-decisions.md) (`ADR-008`, `ADR-010` Proposed)
- [component-architecture.md](../04-architecture/component-architecture.md) §5 component 14
- [data-flow-and-processing-architecture.md](../04-architecture/data-flow-and-processing-architecture.md) stage K
- [canonical-data-model.md](../05-data-architecture/canonical-data-model.md) §5.2, §5.6
- [persistence-and-storage-design.md](../05-data-architecture/persistence-and-storage-design.md)
- [data-lineage-and-provenance.md](../05-data-architecture/data-lineage-and-provenance.md)

Peer technical design:
- [persistence-and-run-management-design.md](./persistence-and-run-management-design.md)
- [data-contracts-and-schemas.md](./data-contracts-and-schemas.md)
- [physical-database-design.md](./physical-database-design.md)
- [matching-engine-design.md](./matching-engine-design.md)
- [reconciliation-execution-design.md](./reconciliation-execution-design.md)
- [error-handling-and-idempotency-design.md](./error-handling-and-idempotency-design.md)
- [api-and-cli-design.md](./api-and-cli-design.md)
- [exception-and-investigation-design.md](./exception-and-investigation-design.md)
- [testing-strategy-and-technical-verification.md](./testing-strategy-and-technical-verification.md)
- [synthetic-data-generator-design.md](./synthetic-data-generator-design.md)

---

## 9. Change History

| Date | Status | Author | Summary |
| :--- | :--- | :--- | :--- |
| `2026-12-19` | `Draft / Pending Review` | Documentation / Coding Agent | Initial creation of the Run Comparison Design to close critical finding CR-01. Defines comparison preconditions and comparability states, stable outcome identity (boundary plus declared comparison-unit key, excluding generated database identifiers and mutable attributes), identity states (Resolved, Unidentifiable, Collision), four non-overlapping classifications with precedence, comparison result structure, a separate insert-once comparison operation, interface-neutral behavior, fifteen verification scenarios, domain guardrails, and the `OQ-004` split. No application code, Open Question resolution, approval status, or Git history changed. |
| `2026-12-19` | `Draft / Pending Review` | Documentation / Coding Agent | Revision after the Run Comparison Design Review. Replaced the comparison-unit-key identity with an **anchor model**: identity is `(boundary, anchor_side, anchor_reference)`, derived from one declared anchor record, and composition membership and arity are attributes only. Added anchor declarations, identity states, pairing results, six documented cases where no common stable anchor exists, and an explicit statement that regrouping detection is limited and cannot always be claimed. Moved arity change from `Changed` to `Regrouped`. Added five completion states with coverage rules and `Inconsistency Status: Undetermined` for limited comparisons. Added two initiation paths, a deterministic automatic baseline selection rule limited to `Identical Condition`, duplicate-trigger and attempt behavior, failure isolation from the run, and an immutable comparison input identity. Added comparability rules for different snapshots, rule versions, period context, and scope. Expanded verification from 15 to 36 scenarios. `Q-1`, `Q-2`, `Q-3` remain pending and no identifier was assigned. No other file, status, or Git history changed. |
| `2026-12-20` | `Draft / Pending Review` | Documentation / Coding Agent | Revision after two further review findings. **MJ-01, terminal-state precondition:** added precondition 6 to §3.1.1 (both runs must be terminal), with a terminal-state rule, an explicit refusal behavior (condition `Run Not Terminal`), no waiting and no partial read, and no invented run status. Aligned §2.2, §3.1.2 (`Not Comparable`), §3.5, §3.6, and the lifecycle statement. **MJ-02, failed comparison diagnostic items:** reconciled the `Failed` row in §3.4.2, added rules 9 and 10, and updated §3.4.1 and §3.5 persistence so diagnostic partial items are a separate record kind: retained for diagnosis, never counted, classified, or presented as a Difference Set, insert-once, and never merged into another attempt. Failure isolation and historical immutability kept. Added §4.4 with scenarios 43 and 44. Q-1, Q-2, Q-3, Document Status, Approval State, IDs, traceability, and Git history unchanged. |
| `2026-12-20` | `Draft / Pending Review` | Documentation / Coding Agent | Revision after the remaining review findings. **Automatic baseline selection:** the target run is now explicitly excluded from its own baseline candidates, a baseline must be a distinct run whose recorded start time precedes the target, and the deterministic latest-eligible-baseline rule is kept. A new rule defines the outcome when no eligible earlier run exists: `No Eligible Baseline`, recorded once, with no waiting and no later re-evaluation. **Evidence availability:** added §3.4.4, which separates recorded outcome attributes (which decide classification) from supporting evidence (which does not), states that a missing Evidence Packet never hides a determinable outcome difference, defines when evidence unavailability alone makes the state `Completed with Limitations`, and keeps a definitive inconsistency finding blocked only by excluded boundaries or unidentifiable, colliding, or anchor-side-mismatched outcomes. No evidence retention policy is introduced. **Q-3 consistency:** automatic initiation is now labelled Proposed and pending Q-3 in every place it appears (§2.2, §3.5.1, §3.5.2, §3.5.3, §3.6, §3.9, §4.3, §6, §9); no default is approved and no `OQ` identifier is assigned. The comparison mechanism is stated as independent of the initiation question. Verification expanded from 36 to 42 scenarios. Document Status, Approval State, existing Open Questions, and Git history unchanged. |
| `2026-12-21` | `Draft / Pending Review` | Documentation / Coding Agent | Minor wording corrections only. §3.3 now states that each classifiable, resolved identity receives exactly one classification. §3.4.2 rule 3 now states that classified partial items are visible only with `Completed with Limitations`, the evaluated scope, and the excluded scope, keeping diagnostic partial items from a `Failed` attempt separate. No identifier, decision, assumption, Open Question, traceability item, or approval metadata changed, and no test or benchmark was executed. |
| `2026-12-28` | `Draft / Pending Review` | Documentation / Coding Agent | Recorded the `ADR-011` provenance rule: §3.3 adds a rule that different provenance values are never classified as changed, a rule for comparing two declared outcomes, both provenance values on the comparison item, a `Provenance Mismatch` uncompared group, and a limitation statement; §3.8 adds guardrail 11. No classification changed meaning, no `Q-1`–`Q-3` entry or Open Question changed, and no verification scenario was executed. |
| `2026-12-29` | `Draft / Pending Review` | Documentation / Coding Agent | Phase 8.8 consistency sweep. Recorded the approval-record conflict, affected contracts, and a proposed smallest resolution in §1.1. Added affected contracts and a proposed resolution for `Q-1`–`Q-3` in §3.9. No status, approval, Open Question, or Project Decision changed. |
| `2026-12-29` | `Draft / Pending Review` | Documentation / Coding Agent | Recorded the Project Owner decision on `2026-12-29`: `Q-1`, `Q-2`, and `Q-3` are deferred and remain pending; Run Comparison and these questions stay outside Phase 8.8; the metadata/approval-record conflict is preserved and not resolved; the questions do not block the two supported matching boundaries. |
| `2026-12-31` | `Draft / Pending Review` | Documentation / Coding Agent | Recorded `ADR-012` Phase 8.12 direction: comparison-scoped technical conditions stay in the comparison tables (`run_comparison_technical_condition`) and remain separate from stage-level `technical_processing_condition`, which has no comparison scope. No classification, `Q-1`–`Q-3` entry, Open Question, or approval state changed. |
| `2026-12-31` | `Draft / Pending Review` | Project Owner | Formal approval of Phase 8.12 and `ADR-012`. Confirmed that comparison-scoped technical conditions stay in `run_comparison_technical_condition` with comparison-specific ownership and lifecycle and are not merged with stage-level `technical_processing_condition`. No classification, `Q-1`–`Q-3` entry, or Open Question changed. |
| `2026-12-31` | `Draft / Pending Review` | Documentation / Coding Agent | Recorded the Phase 8.13 cross-snapshot regrouping limitation. `Regrouped Outcome` across snapshots with unchanged dispositions is not documented as a confirmed financial change. Comparison behavior, `Q-1`–`Q-3`, Open Questions, and approval state are unchanged. |
| `2026-12-31` | `Draft / Pending Review` | Project Owner | Formal approval of Phase 8.13 and `ADR-013`. Confirmed that comparison behavior is not modified, cross-snapshot identities are not normalized, and `Q-1`, `Q-2`, and `Q-3` remain pending. |
