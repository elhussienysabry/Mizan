# MIZAN — Testing Strategy and Technical Verification

## 1. Document Purpose and Status

### 1.1 Document Metadata

| Attribute | Value |
| :--- | :--- |
| **Document Title** | MIZAN — Testing Strategy and Technical Verification |
| **Document Path** | `docs/06-technical-design/testing-strategy-and-technical-verification.md` |
| **Product Name** | **MIZAN** — Financial Reconciliation & Investigation Engine (`PD-01`) |
| **Case Study Context** | **Northstar Commerce** — fictional mid-sized Egyptian B2C e-commerce company (`PD-02`, `ASM-002`) |
| **Project Phase** | **`Technical Design`** (continuation of `Architecture & System Design`; baseline phase in `PD-01` / `CN-11` remains `Documentation and Discovery Phase`) |
| **Document Status** | `Approved` |
| **Approval State** | Approved |
| **Document Owner** | Project Owner |
| **Authoring Role** | Documentation / Coding Agent (Draft) |
| **Approval Authority** | Project Owner |
| **Last Updated** | `2026-12-31` |
| **Governing Standards** | [DOCUMENTATION_STANDARDS.md](../DOCUMENTATION_STANDARDS.md) (`Approved`) |
| **Governing Technical Design Documents** | [technical-design-overview.md](./technical-design-overview.md) and the component technical designs referenced in §8 (`Approved`) |
| **Primary Upstream Sources** | Product, Domain, Architecture, Data Architecture, and Business documents listed in §8 |

This document is `Approved`. It defines a proposed testing strategy and verification responsibilities, not final test cases, test code, coverage targets, or acceptance thresholds. Pytest and Hypothesis remain intended technology-stack candidates (`PD-13`), not mandatory implementation decisions; their specific use and scope remain implementation design.

### 1.2 Purpose and Scope

`[Verified Fact]` This document explains how MIZAN's technical behavior, data integrity, reconciliation outcomes, and reliability are to be verified. It translates the established requirements, domain rules, and technical designs into testing principles, levels, verification areas, and invariant checks.

`[Project Decision]` MIZAN is a local developer tool using synthetic CSV inputs, `EGP` only, and Online Card Payments only. All test data and expected outcomes are synthetic; no result is presented as real-world proof. Source evidence is immutable, Conservative Matching is mandatory, and financial and technical results remain separate.

`[Out of Scope]` Actual test cases, test code, fixtures, synthetic datasets, coverage percentages, performance targets, acceptance thresholds, CI/CD workflows, tool commands, and implementation details. Product acceptance criteria are referenced in [product-requirements.md](../03-product/product-requirements.md) rather than restated here.

---

## 2. Testing Principles

| Principle | Verification Meaning |
| :--- | :--- |
| **Evidence-based verification** | A behavior is verified only when observable outputs, retained records, and linked evidence demonstrate it. Passing execution alone or a plausible report is insufficient. |
| **Deterministic and reproducible tests** | Tests use controlled synthetic inputs, fixed declared rule/contract versions, and declared run context. Within a controlled implementation and dependency context, behavior is expected to be deterministic; across executions, the same declared inputs and versions provide a reproducible context. Neither claim asserts that identical declared context alone yields identical outputs when implementation or execution dependencies change. |
| **Source-evidence immutability** | Verification checks that original files, raw records, original values, and provenance are never modified, repaired, or deleted by any operation, including failures and review. |
| **Conservative Matching and ambiguity preservation** | Tests must confirm that unsupported relationships are never confirmed, ambiguity remains `Ambiguous Candidate`, and no ranking, scoring, or arbitrary candidate selection exists. |
| **Financial and technical outcome separation** | Verification confirms that stage outcomes, boundary dispositions, financial conditions, technical conditions, and run status remain distinct across processing, storage, and reporting. |
| **Synthetic-only scope** | All verification uses synthetic data and `EGP`/Online Card Payments scope; no live integrations or real financial records are assumed. |

`[Verified Fact]` Determinism and reproducibility are distinct and bounded. **Deterministic behavior** is expected only within a controlled implementation and dependency context. **Reproducibility** means re-executing with the same declared input snapshot, rule/configuration version, boundary scope, period context, and applicable contract and schema versions. Identical declared context alone does not guarantee identical outputs when implementation or execution dependencies change, and no cross-environment reproducibility or identical-output guarantee is asserted. Comparison of two runs is verified against [run-comparison-design.md](./run-comparison-design.md) §4; retained comparison context does not by itself establish comparison results.

---

## 3. Testing Levels

`[Assumption]` The levels below describe complementary purposes. They are not a mandated implementation structure or test-suite organization.

| Level | Purpose | Focus |
| :--- | :--- | :--- |
| **Unit testing** | Verify individual logic units against declared contracts in isolation. | Validators, exact-decimal amount handling, canonical mapping rules, outcome shape, evidence assembly, and status/condition separation. |
| **Integration testing** | Verify interactions across components and persistence boundaries. | Preserved input through validation, canonicalization, unit preparation, matching, outcome/evidence recording, run history, and retained comparison context. |
| **Property-based testing** | Verify general invariants across generated inputs rather than selected examples. | No unsupported confirmation, no arbitrary selection, valid outcome relationships, immutability, history preservation, and outcome isolation. |
| **End-to-end testing** | Verify complete declared run behavior through the available interaction boundary. | From input registration and run start through boundaries, evidence retrieval, review context, and access to preserved historical runs and recorded outcomes. |
| **Regression testing** | Confirm that resolved defects, rule changes, and schema changes do not silently alter preserved behavior or evidence. | Re-verification of invariants and preserved historical outcomes after changes; earlier results remain intact, and a comparison of the affected runs reports differences rather than hiding them. |

`[Verified Fact]` No coverage percentage, test count, or pass threshold is prescribed. Verification interest centers on demonstrated invariants and negative safety behavior as well as normal success paths.

---

## 4. Critical Verification Areas

| Verification Area | What Must Be Verified |
| :--- | :--- |
| **CSV ingestion and validation** | Supplied files and extractable records are preserved unchanged before validation; unreadable files yield explicit file-level failure and may have zero raw records; invalid or rejected records remain linked to source locations; validation errors are technical conditions, not boundary dispositions. |
| **Canonical conversion and exact decimal handling** | Only valid preserved records enter canonical processing; original source values remain on raw records; `EGP` amounts use exact decimal semantics without floating-point loss, silent rounding, or zero substitution; unavailable values remain explicit; shared lifecycle and financial concepts remain distinct. |
| **Comparison-unit and matching behavior** | Units respect declared composition (`1:1`, `1:N`, `N:1`); Conservative Matching never confirms from amount or date alone; contradictions and missing evidence remain visible; ambiguity yields `Ambiguous Candidate` with an intact Candidate Set; declared rules and versions are applied and recorded. |
| **Boundary outcomes and evidence traceability** | Every eligible comparison unit that reaches completed boundary evaluation receives exactly one disposition from `Confirmed Match`, `Ambiguous Candidate`, or `Unmatched / Exception`; an eligible unit not evaluated because of failure, interruption, or early stop receives no fabricated disposition, and a missing outcome due to incomplete evaluation is never interpreted as `Unmatched / Exception`. Boundaries remain separate; outcomes link to comparison units, canonical records, raw records, files, snapshots, run, and rule version; evidence packets retain available and missing markers without fabricated links. |
| **Exception and investigation handling** | Financial discrepancy conditions and technical processing conditions stay distinct; review records do not overwrite system outcomes or source evidence; human observations remain distinguishable from system results; unresolved states stay unresolved without invented authority or closure. |
| **Persistence, run history, and idempotency** | Runs bind to exactly one snapshot and rule version; prior runs, recorded outcomes, conditions, and comparisons remain available; new runs never overwrite history; intentional new runs remain distinct even when snapshot and rule context match an earlier run; repeating an execution request does not silently alter an existing run's snapshot, rule binding, or recorded outcomes. Idempotency is verified as an intended protection principle, not an approved mechanism, and final repeated-request behavior remains unresolved. |
| **Run comparison** | Comparison preconditions, comparability states, stable outcome identity, the four classifications, and repeat behavior are verified against [run-comparison-design.md](./run-comparison-design.md) §4: identical runs produce no differences; added, dropped, changed, regrouped, ambiguous, differing-snapshot, differing-rule-version, differing-identity-definition, incomplete-evidence, failed-run, repeated-comparison, reversed-pair, and immutability scenarios all behave as specified; comparison never writes to a run, never presents a difference as a financial discrepancy, and reports unidentifiable outcomes instead of pairing them. |
| **Partial failures and recovery behavior** | Failed or partial stages retain produced results and explicit limitations; unaffected records and boundaries proceed where dependencies exist; missing outputs are never treated as successful processing or financial outcomes; prior failure context and confirmed partial results remain preserved. Verification must not assume automatic retry, resume, compensation, or recovery mechanisms, and retry/resume implementation behavior remains undefined. |

`[Verified Fact]` These areas are verifiable structurally now, using provisional rules and declared technical contracts, even where final business rules remain open. Tests must distinguish structural guarantees from behaviors contingent on unresolved decisions.

### 4.1 Verification Categories

`[Verified Fact]` Verification effort falls into three categories that must not be conflated:

| Category | Basis | Testing Treatment |
| :--- | :--- | :--- |
| **Structural invariants** | Currently declared architecture, domain relationships, and technical contracts. | Verifiable now as properties and negative safety checks; failures indicate a defect against declared structure. |
| **Business-dependent behavior** | Unresolved business rules, matching criteria, eligibility, timing policies, or other Open Questions. | Verify preservation, explicit uncertainty, and non-assertion; expected classifications remain provisional until the relevant question is resolved. |
| **Performance and operational targets** | Approved requirements and measurable acceptance criteria. | Not asserted without approved requirements; no thresholds, volumes, or operational guarantees are invented here. |

`[Verified Fact]` Performance and operational targets remain unverified until approved requirements and measurable acceptance criteria exist; no threshold, volume, or operational guarantee is inferred from this document.

---

## 5. Domain Invariants

`[Assumption]` Domain invariants from [reconciliation-domain-model.md](../02-domain/reconciliation-domain-model.md) §9 and the technical designs should be checked directly as properties and negative safety checks, not only through happy-path scenarios.

All twelve invariants in [reconciliation-domain-model.md](../02-domain/reconciliation-domain-model.md) §9 have explicit coverage below. Each row names the invariant number it verifies.

| # | Domain Invariant | Verification Approach |
| :---: | :--- | :--- |
| 1 | **No universal cross-system identifier is assumed** | Generate inputs where supplied references are missing, truncated, differently formatted, or duplicated across systems. Assert that no output requires, fabricates, or assumes a shared key; assert that an unavailable reference is marked unavailable with its source location and is distinguishable from an empty value; assert that no matching, unit preparation, or comparison step joins records on a synthesised universal identifier. |
| 2 | **Source records remain read-only** | Compare preserved files, raw records, original values, and provenance before and after every processing, failure, retry, comparison, and review path; verify no update or delete path exists, and that no financial action is reachable. |
| 3 | **Authorization does not prove capture** | Generate authorization-only inputs; assert that no `Confirmed Match` treats an authorization as captured money and that the outcome does not assert the order is unpaid. |
| 4 | **Capture does not prove settlement or bank receipt** | Generate captured payments absent from settlement evidence; assert that capture creates no settlement or bank conclusion and that the missing counterpart stays visible. |
| 5 | **Settlement does not prove bank receipt** | Generate finalized settlement batches without a bank credit; assert that no bank receipt is asserted and that the payout is not reported as deposited. |
| 6 | **Gross-to-net differences require documented components** | Generate gross-to-net gaps with and without documented components; assert that documented components and unexplained residuals are recorded separately and that no fee, refund, or adjustment is invented to close the gap. |
| 7 | **Unmatched records do not prove financial loss** | Generate missing and unmatched counterparts; assert that no loss, fraud, failed payment, or root cause is stated, and that the case remains open. |
| 8 | **Ambiguous candidates are never confirmed matches** | Verify that ambiguous evidence produces `Ambiguous Candidate` with a complete Candidate Set, no rank, score, or selected candidate, no storage or output field enabling arbitrary selection, and that ambiguous candidates are excluded from confirmed-match counts. |
| 9 | **Reprocessing consistency does not prove reconciliation correctness** | Verify that a comparison with an empty difference set produces no correctness, completeness, approval, or audit claim for either run, and that a non-empty difference set produces a run-level technical condition only. Verify separately that repeatability is a structural property and that correctness remains an unevaluated question in every report and comparison output. |
| 10 | **Evidence packet completeness does not prove evidence sufficiency** | Verify that a packet containing every required element, including explicit unavailable markers, is never presented as sufficient, correct, or approved; assert that the boundary scope of a `Confirmed Match` is stated and that no claim extends beyond the evaluated boundary; assert that missing-evidence markers and empty values remain distinguishable. |
| 11 | **Stage outcomes and boundary dispositions remain separate** | Verify that each eligible unit reaching completed evaluation has exactly one disposition and that units not evaluated because of failure, interruption, or early stop have none; `Confirmed Match` associates only with a Match Group, `Ambiguous Candidate` only with a Candidate Set, and `Unmatched / Exception` with neither; run status, stage outcomes, financial conditions, and technical conditions never substitute for one another. |
| 12 | **Northstar Commerce is fictional and all data is synthetic** | Verify that every fixture is generated synthetic data, that no real or vendor-identifying data is required, and that outputs and reports label results as synthetic and never as real-world benchmarks. |

`[Verified Fact]` Two invariants need separate assertions because they are easy to blur. Invariant 9 asserts **repeatability is not correctness**. Invariant 10 asserts **packet completeness is not evidence sufficiency**. Neither may be verified by a passing run or a complete packet alone.

`[Verified Fact]` Invariant 9 and invariant 11 also have structural coverage in the run-history, boundary-outcome, and run-comparison areas of §4.

`[Verified Fact]` Verification of these invariants must not depend on invented thresholds, ranking heuristics, or assumed business policies. Where an invariant's exact trigger depends on an open question, verification covers the invariant's preservation without asserting an unapproved rule.

---

## 6. Test Data and Expected Results

`[Verified Fact]` Testing requires controlled synthetic scenarios with explicit expected outcomes, declared inputs, declared rule/contract versions, and known expected classifications. Expected results must state what must happen and what must remain unresolved or unavailable, not only a success value.

| Scenario Class | Verification Purpose |
| :--- | :--- |
| **Normal** | Well-formed inputs producing expected preservation, validation, canonical representation, supported matches, and complete evidence links across boundaries. |
| **Edge** | Boundary conditions such as partial or split/grouped relationships, unavailable optional fields, unusual but valid representations, and period-edge context without invented cutoff rules. |
| **Ambiguous** | Multiple plausible candidates with insufficient distinguishing evidence; verifies `Ambiguous Candidate`, complete Candidate Sets, no selection, and no false confirmation. |
| **Unmatched** | Missing or unsupported counterparts and documented versus unexplained settlement differences; verifies `Unmatched / Exception`, unexplained residuals, and no unsupported loss or cause claims. |
| **Failure** | Unreadable files, invalid records, uncanonicalizable records, partial stage failures, persistence difficulties, repeated execution requests, and retries; verifies preservation, technical-condition separation, limitation visibility, and non-destructive behavior. No automatic retry, resume, compensation, or recovery is assumed. |
| **Reprocessing and run history** | Repeated runs, changed snapshots or rule versions, and same-input re-execution; verifies distinct run identity, snapshot and rule/configuration bindings, preserved historical runs, and preservation of prior results after a new run. |
| **Run comparison** | Identical-condition pairs with and without differences; added, dropped, changed, and regrouped outcomes; ambiguous outcomes; differing snapshots; differing rule versions; differing identity definitions; missing comparison evidence; failed or partial runs; repeated comparison of the same pair; reversed pair; immutability of both runs after comparison. Expected behavior is defined in [run-comparison-design.md](./run-comparison-design.md) §4. |

`[Verified Fact]` Synthetic scenario design, fixture structure, and dataset parameters are the responsibility of [synthetic-data-generator-design.md](./synthetic-data-generator-design.md), and depend on `OQ-005`. This document does not define datasets or expected result values. Each controlled scenario must declare its expected results explicitly across the relevant dimensions; expected results must not be inferred from unresolved business policies, and structural expectations must remain distinguishable from rule-dependent expectations.

---

### 6.1 Upstream Traceability

No new identifier is introduced. Each mapping rests on the content of the named section.

| This Document | Product Requirement | Business Requirement | Capability | Decision |
| :--- | :--- | :--- | :--- | :--- |
| §2 Testing principles | `PR-050`, `PR-070` | `BR-022` | `CAP-028`, `CAP-030` | — |
| §3 Testing levels, §4 verification areas | `PR-001`–`PR-006`, `PR-047` | `BR-001`, `BR-002`, `BR-015`, `BR-017` | `CAP-005`–`CAP-010`, `CAP-026` | `ADR-004` (Recorded) |
| §4.1 Verification categories, §5 domain invariants | Domain model §9 invariants 1–12 | `BR-001`, `BR-013`, `BR-014`, `BR-018`, `BR-022` | `CAP-018`, `CAP-019`, `CAP-032` | `ADR-005` (Recorded) |
| §4 Run comparison area, §6 comparison scenario class | `PR-060`, `PR-061`, `PR-068` | `BR-018` | `CAP-039` | `ADR-010` (Proposed) |
| §6 Test data and expected results | `PR-069` | `BR-001`, `BR-018` | `CAP-035`–`CAP-039` | — (`OQ-005`) |

---

### 6.2 Local Verification Route: Approved First Phase 8.8 Deliverable

`[Project Decision]` On `2026-12-29`, the Project Owner approved the local verification route as the first Phase 8.8 deliverable. Phase 8.8 must begin, once separately authorized, by establishing the route before implementing matching evaluation logic. The route belongs to Phase 8.8 implementation, not to a later verification phase. The route is approved but not built or executed. This approval does not authorize Phase 8.8 start.

**Rationale.** Phase 8.8 will implement the two supported matching boundaries. Each implementation claim must rest on a check that ran. The route supplies the minimum way to run that check: synthetic inputs, expected outcomes, and a result record. If the route waits for a later phase, Phase 8.8 code would be accepted without evidence. A full verification phase still owns the complete catalogue, independent re-runs, failure scenarios, property-based checks, and benchmarks.

**Required acceptance criteria:**

1. Synthetic CSV inputs cover Orders↔Payments with and without `merchant_order_reference`, and Payments↔Gateway Settlements with and without line detail.
2. Inputs cover excluded events and batches, and multiple independent scopes per run. Each scope has trusted, validated gateway and bank-account metadata.
3. Expected outcomes cover `Confirmed Match`, `Ambiguous Candidate`, `Unmatched / Exception`, and `Undetermined`. They show no cross-scope candidate, no fallback key, and no free-text matching.
4. Each run records a fixed rule version and run context. Repeated execution with the same declared inputs and rule version is reproducible.
5. The route runs locally with the approved stack. It writes no source-system data and requires no network service. Polars remains optional.
6. A missing key or missing line detail gives `Undetermined`, not `Ineligible`. Excluded records stay preserved and are reported as outside scope.
7. Each result record states the command, date, commit, rule version, input checksums, expected result, actual result, pass or fail, and limits or excluded scope.
8. The route exists before the first Phase 8.8 implementation claim is accepted. It does not assert real-world correctness or performance.
9. A later verification phase can re-run the route, add cases from the catalogue, and report independent results.

---

### 6.3 Phase 8.13 End-to-End Acceptance Scenarios

`[Project Decision]` Phase 8.13 (End-to-End Integration) is approved (`ADR-013`). The approved verification includes real PostgreSQL end-to-end integration testing with synthetic CSV inputs.

`[Verified Fact]` The four scenarios live in `tests/integration/test_end_to_end_integration_postgres.py`. They use the actual application use-case chain and the isolated test database. They do not use the configured development database. This section records the implemented scenarios. It does not add a coverage percentage or a pass threshold.

| Scenario | Test | Purpose | Demonstrated behavior |
| :--- | :--- | :--- | :--- |
| **1. Full successful reconciliation** | `test_full_successful_reconciliation_flow_is_coherent` | Verify a complete successful path from synthetic CSV files through matching, discrepancy analysis, explicit stage recording, and result retrieval. | Five source files are ingested; eight records validate and canonicalize; four eligible units at Orders↔Payments and Payments↔Gateway Settlements receive engine-evaluated `Confirmed Match` outcomes with evidence packets. Discrepancy analysis returns no condition and remains safe on repeat. Five stage outcomes are recorded explicitly, one for each approved stage name. Source CSV bytes remain unchanged. A missing matching-run identifier returns `not_found` and writes nothing. |
| **2. Mixed financial and eligibility outcomes** | `test_mixed_scenario_covers_all_dispositions_conditions_and_exceptions` | Verify mixed confirmed, unmatched, ambiguous, ineligible, and undetermined cases together with discrepancy, exception, and technical records. | One invalid order amount is preserved, not canonicalized, and given no boundary outcome. Orders↔Payments includes `Confirmed Match`, `Unmatched / Exception` for no counterpart and for amount outside tolerance, `Ambiguous Candidate`, one `Ineligible` cancelled order, and one `Undetermined` payment with an unavailable merchant-order reference. Payments↔Gateway Settlements includes five confirmed matches and one unmatched extra line. Analysis records four financial conditions, including typed amount roles `400.00`, `350.00`, and `50.00` EGP for the amount difference, present-record amounts `80.00` and `200.00`, and missing-counterpart amounts marked missing. Exception creation is idempotent and stores one `created` history event, retrieved through the exception-detail query. A rejected stage outcome and a technical condition for the invalid raw record remain separate from financial records. Repeated analysis, exception creation, stage recording, and technical-condition recording reuse the existing rows. |
| **3. Partial processing and duplicate-execution safety** | `test_partial_processing_success_and_duplicate_execution_safety` | Verify partial processing success and safe handling of duplicate execution. | One invalid order is excluded from canonicalization; eight valid records complete matching with four confirmed matches. Source files remain unchanged. Re-executing or re-finalizing the same matching run fails at `run_state` and leaves the stored result unchanged. Re-running the workflow reuses the identical rule version, creates distinct snapshot, ingestion, canonicalization, and matching-run identities, and leaves the earlier run intact. Registering the same rule-version label with a conflicting definition is rejected. |
| **4. Run comparison between two finalized runs** | `test_run_comparison_between_two_finalized_real_runs` | Verify comparison of two finalized runs produced by the real workflow, and preservation of both source runs. | Baseline and target runs share one rule version and use different snapshots. Target payment `P2` is `190.00` EGP against order `200.00` EGP. Comparison completes under `Different Declared Condition`. Amount-difference conditions for `REF-2` and `GW-2` are `newly_observed`. `REF-2` and `GW-2` are classified `Changed Outcome` from `Confirmed Match` to `Unmatched / Exception`. `REF-1` and `GW-1` remain `Confirmed Match` on both runs and are classified `Regrouped Outcome` because the stored composition member identifiers differ across snapshots. That classification is the documented `Q-2` limitation; it is not a confirmed financial change. Comparison does not mutate either source run. Repeated comparison reuses the stored comparison. |

`[Verified Fact]` Scenario 4 does not claim that `Regrouped Outcome` means the underlying business relationship changed. `Q-1`, `Q-2`, and `Q-3` remain pending. Cross-snapshot identity normalization is outside Phase 8.13.

`[Verified Fact]` These scenarios do not establish a public API, CLI, dashboard, automatic stage-outcome recording, automatic comparison initiation, KPI coverage, or new financial conclusions.

---

## 7. Dependencies and Open Questions

`[Open Question]` No existing Open Question is resolved by this document.

| Open Question | Effect on Verification | What Can Be Verified Now |
| :--- | :--- | :--- |
| `OQ-004` | Final matching rules, comparison-unit definitions, candidate/ambiguity criteria, tolerances, and therefore the Run Comparison identity component list remain open. | Structural invariants, all twelve domain invariants, exactly one disposition for eligible units reaching completed evaluation, no fabricated outcome for unevaluated units, and every Run Comparison scenario in [run-comparison-design.md](./run-comparison-design.md) §4 with provisional expected dispositions. |
| `OQ-006` | Interaction model and interface surface remain open. | Interface-neutral behavior, error/feedback separation, and end-to-end verification through available boundary abstractions; no retry, resume, or recovery mechanism is assumed. |
| `OQ-012` | Refund, partial-capture, chargeback, and adjustment scope remains open. | Distinct lifecycle representation and amount concepts, preserved scope uncertainty, and separation of documented components from unexplained residuals. |
| `OQ-022` | Approved timing tolerances and delay thresholds remain open. | Timing observations recorded from available evidence; no breach classification or threshold asserted. |
| `OQ-023` | Period cutoff and in-flight handling remain open. | Supplied period context recorded and preserved; no cutoff or in-flight rule inferred. |
| `OQ-025` | Retained investigation status, notes, and retention scope remain open. | Review records distinct from system outcomes, history preserved, unresolved markers retained; no status lifecycle or retention rule asserted. |
| `OQ-003`, `OQ-005`, `OQ-010`, `OQ-011`, `OQ-024` | Source structures, dataset shapes, order eligibility, gateway/account scope, and lifecycle sequence remain open. | Preservation, structural validation, extensible scope handling, and explicit uncertainty; concrete rules and expected dataset shapes await resolution. |

`[Verified Fact]` Verifiable now: preservation and immutability, technical/financial separation, outcome relationships and unevaluated-unit distinction, traceability, run history and distinct run identity, ambiguity and uncertainty preservation, partial-failure behavior, interface-independent feedback, and the comparison mechanism with a declared provisional identity definition. Blocked or provisional: final validation rule sets, matching criteria, eligibility and sequence rules, event scope, timing classifications, retention policy, the comparison identity component list, retry/resume behavior, and concrete dataset expectations.

---

## 8. References

Governing and technical:
- [DOCUMENTATION_STANDARDS.md](../DOCUMENTATION_STANDARDS.md)
- [technical-design-overview.md](./technical-design-overview.md)
- [data-contracts-and-schemas.md](./data-contracts-and-schemas.md)
- [physical-database-design.md](./physical-database-design.md)
- [ingestion-and-validation-design.md](./ingestion-and-validation-design.md)
- [canonical-processing-design.md](./canonical-processing-design.md)
- [matching-engine-design.md](./matching-engine-design.md)
- [reconciliation-execution-design.md](./reconciliation-execution-design.md)
- [exception-and-investigation-design.md](./exception-and-investigation-design.md)
- [persistence-and-run-management-design.md](./persistence-and-run-management-design.md)
- [run-comparison-design.md](./run-comparison-design.md)
- [api-and-cli-design.md](./api-and-cli-design.md)
- [error-handling-and-idempotency-design.md](./error-handling-and-idempotency-design.md)
- [synthetic-data-generator-design.md](./synthetic-data-generator-design.md)

Product, domain, architecture, and business:
- [product-requirements.md](../03-product/product-requirements.md)
- [reconciliation-domain-model.md](../02-domain/reconciliation-domain-model.md)
- [conservative-matching-rules.md](../02-domain/conservative-matching-rules.md)
- [discrepancy-and-exception-taxonomy.md](../02-domain/discrepancy-and-exception-taxonomy.md)
- [architecture-overview.md](../04-architecture/architecture-overview.md)
- [data-flow-and-processing-architecture.md](../04-architecture/data-flow-and-processing-architecture.md)
- [persistence-and-storage-design.md](../05-data-architecture/persistence-and-storage-design.md)
- [business-requirements.md](../01-business/business-requirements.md)
- [assumptions-and-constraints.md](../01-business/assumptions-and-constraints.md)

---

## 9. Change History

| Date | Status | Author | Summary |
| :--- | :--- | :--- | :--- |
| `2026-12-19` | `Draft / Pending Review` | Documentation / Coding Agent | Initial creation of the proposed Testing Strategy and Technical Verification document. |
| `2026-12-19` | `Draft / Pending Review` | Documentation / Coding Agent | Distinguished deterministic behavior within a controlled implementation/dependency context from reproducibility using declared inputs and versions, without asserting cross-environment or identical-output guarantees; removed added/dropped/changed/regrouped comparison and reprocessing-inconsistency claims, keeping comparison provisional under `OQ-004` and verifying only run identity, preserved history/outcomes, bindings, prior-result preservation, and retained comparison context; distinguished eligible units with completed evaluation from unevaluated units that receive no fabricated outcome; aligned retry/recovery verification with no assumed automatic mechanisms; separated structural invariants, business-dependent behavior, and performance/operational targets; and aligned test-data expectations with `synthetic-data-generator-design.md`. No Open Question, ADR status, or document status changed. |
| `2026-12-19` | `Approved` | Project Owner | Approved this document on `2026-12-19`. No technical content, decisions, assumptions, or Open Questions changed. |
| `2026-12-19` | `Approved` *(revision pending re-review)* | Documentation / Coding Agent | Consistency remediation after the Cross-Document Consistency Review, including upstream traceability added to existing identifiers. Replaced the eight-row invariant summary with explicit coverage of all twelve domain invariants from `reconciliation-domain-model.md` §9, including invariant 1 (no universal cross-system identifier), invariant 9 (repeatability is not correctness), and invariant 10 (packet completeness is not evidence sufficiency); added the Run Comparison verification area and scenario class; narrowed the `OQ-004` effect to the identity component list. No decision, ADR status, Open Question, or approval status changed. Project Owner re-review required. |
| `2026-12-29` | `Approved` *(revision pending re-review)* | Documentation / Coding Agent | Phase 8.8 consistency sweep. Added §6.2: the local verification route is a Phase 8.8 implementation deliverable, with rationale and acceptance criteria. Updated active ADR status text for `ADR-006` and `ADR-007`. No approval, decision, Open Question, or implementation status changed. |
| `2026-12-29` | `Approved` *(revision pending re-review)* | Documentation / Coding Agent | Recorded the Project Owner decision on `2026-12-29`: the local verification route is approved as the first Phase 8.8 deliverable. Once separately authorized, Phase 8.8 begins by establishing the route before matching evaluation logic. The route is approved but not built or executed; the acceptance criteria are preserved. |
| `2026-12-31` | `Approved` *(revision pending re-review)* | Documentation / Coding Agent | Added §6.3 recording the four Phase 8.13 PostgreSQL end-to-end scenarios and the `Q-2` regrouping limitation. No coverage target, Open Question, or approval status changed. Project Owner re-review required. |
| `2026-12-31` | `Approved` *(revision pending re-review)* | Project Owner | Formal approval of Phase 8.13 and `ADR-013`, including PostgreSQL end-to-end verification with synthetic CSV inputs. `Q-1`–`Q-3` remain pending. |
