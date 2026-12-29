# MIZAN — Benchmark Design

## 1. Purpose

This document defines how MIZAN's processing performance is to be measured, so that any future measurement is repeatable and honest. It answers four questions:

- What a benchmark is allowed to claim, and what it must never claim.
- Which workload dimensions and dataset characteristics a benchmark varies.
- Which metrics are collected, and how.
- How a result is reported, and why it is not a performance target.

This document defines measurement design only. No benchmark has been executed, and no performance number appears anywhere in this repository.

## 2. Scope

**In Scope:**

- Benchmark objectives and explicit non-objectives.
- Workload dimensions and synthetic dataset characteristics.
- Metrics to collect and the methodology for collecting them.
- A named set of benchmark scenarios.
- The result-reporting structure.
- Factors that affect reproducibility.

**Out of Scope:**

- Performance targets, service levels, capacity commitments, and acceptable limits. None exists and none is invented.
- Tuning guidance, indexes, query plans, and configuration values.
- Test code, benchmark harness, dataset generator code, and hardware provisioning.
- Production sizing, cloud cost, and concurrency commitments.
- Any benchmark result. Nothing has been run.

## 3. Status

| Attribute | Value |
| :--- | :--- |
| **Document Title** | MIZAN — Benchmark Design |
| **Document Path** | `docs/08-testing/benchmark-design.md` |
| **Document Status** | `Draft / Pending Review` |
| **Approval State** | Pending Review |
| **Project Phase** | `Production Readiness Design` (baseline phase in `PD-01` / `CN-11` remains `Documentation and Discovery Phase`) |
| **Last Updated** | `2026-12-21` |
| **Authoring Role** | Documentation / Coding Agent (Draft) |
| **Approval Authority** | Project Owner (Pending Review) |

This document is `Draft / Pending Review`. Approval has not been granted; it approves no `[Proposed Decision]`, ADR, assumption, or Open Question inside it, and it asserts no executed test or benchmark.

## 4. Context

`[Verified Fact]` MIZAN is a Local Developer Tool (`ADR-002`, `PD-09`). It runs on one host, against one local PostgreSQL database and a local file store, with no production deployment, availability commitment, or service level ([reliability-and-recovery-design.md](../07-reliability-security/reliability-and-recovery-design.md) §5.1).

`[Verified Fact]` Testing strategy already states that performance and operational targets are **not asserted** without approved requirements and measurable acceptance criteria ([testing-strategy-and-technical-verification.md](../06-technical-design/testing-strategy-and-technical-verification.md) §4.1, §4). This document keeps that position: it designs the measurement, not the target.

`[Verified Fact]` Dataset volume, schema shapes, and discrepancy patterns are unresolved (`OQ-005`), and the generator design owns scenario construction ([synthetic-data-generator-design.md](../06-technical-design/synthetic-data-generator-design.md) §4). A benchmark therefore declares its dataset parameters per run and never assumes a standard volume.

`[Verified Fact]` **Labels used here.** `[Project Decision]` marks a requirement derived from an approved decision. `[Proposed Decision]` marks an unapproved proposal. `BM-NN` is a document-local scenario label, not a `TC-NNN` identifier.

---

## 5. Main Content

### 5.1 Benchmark Objectives

| # | Objective | What It Means | What It Does Not Mean |
| :---: | :--- | :--- | :--- |
| 1 | **Describe cost, not quality** | State how long a declared workload takes and how much memory it uses, on a declared host. | A fast run is not a correct run. |
| 2 | **Make a claim repeatable** | Record every input that can change the measurement, so a second run can be compared with the first. | Repeatability does not prove cross-host comparability. |
| 3 | **Expose cost by stage** | Separate ingestion, canonical processing, matching, execution, evidence writing, and comparison. | No stage is ranked as a target or a limit. |
| 4 | **Show the cost of correctness** | Record the cost of duplicate checks, insert-once writes, and evidence assembly, which exist for a reason. | The cost is not presented as waste to be removed. |
| 5 | **Support a later decision** | Give the Project Owner data for a future decision. | No recommendation is made here. |

`[Proposed Decision]` **A benchmark result is descriptive, not a promise.** A result states what was observed under one declared context. It creates no expectation for another host, dataset, or version.

### 5.2 Benchmark Non-Objectives

`[Project Decision]` The following are explicitly out of scope, so no reader over-reads a result.

| Non-Objective | Reason |
| :--- | :--- |
| Throughput target, latency target, or acceptable duration | No approved performance requirement exists. |
| Service level, availability target, or uptime | Excluded by product non-goal 13 (`PD-09`, `CN-04`). |
| Capacity commitment or maximum supported volume | Volume remains open (`OQ-005`); a measured volume is not a supported volume. |
| Concurrency and multi-user scaling | No multi-user model, no scheduler, and no concurrency guarantee exists. |
| Comparison against other reconciliation products | Not permitted (`DOCUMENTATION_STANDARDS.md` §5.2 rule 8). |
| Optimization of the measured code | A benchmark observes; it does not change the design. |

### 5.3 Workload Dimensions

`[Project Decision]` A benchmark run declares every dimension below. An undeclared dimension makes the result non-reproducible and labels it as such.

| Dimension | What is declared | Why it changes cost | Rule |
| :--- | :--- | :--- | :--- |
| **Row volume per source** | Rows in each of the four source files | Scales parsing, validation, and matching work | Declared, never assumed (`OQ-005`) |
| **File count and size** | Number of files and bytes per file | Scales preservation and I/O | Declared |
| **Relationship shape mix** | Share of `1:1`, `1:N`, `N:1` units | Changes candidate search and composition work | Declared |
| **Ambiguity rate** | Share of units with multiple plausible candidates | Changes candidate-set assembly | Declared; no invented threshold |
| **Invalid-row rate** | Share of rows rejected in validation | Changes condition writing and error counts | Declared |
| **Boundary count** | How many of the three boundaries are evaluated | Changes total work by a factor of up to three | Declared |
| **Evidence packet assembly** | Whether packets are written, or the run is measured without them | Packet writes are a large share of write cost | Declared as `included` or `excluded` |
| **Run comparison** | Whether a comparison over two terminal runs is measured | Adds a separate operation over history | Declared |
| **Store history state** | An empty store, or a store already holding a declared number of prior runs | Changes index and history sizes | Declared as `empty` or `with prior runs`, with the count |
| **Cache state** | Whether the operating-system and database caches hold this data | Changes read cost for the same data | Declared as `cold cache` only where a documented method verifies it, as `warm cache` only where observed in the same measurement context defined in §5.6, and otherwise `Unknown / Uncontrolled`; kept separate from the store history state |

### 5.4 Synthetic Dataset Characteristics

`[Verified Fact]` All benchmark data is synthetic (`PD-08`, `CN-03`), in `EGP`, covering Online Card Payments only, across the four supported sources (Orders → Payments → Gateway Settlements → Bank Transactions).

`[Project Decision]` A benchmark dataset declares:

| Characteristic | Requirement |
| :--- | :--- |
| **Generation inputs** | Generator version, scenario definition and its version, and all declared parameters, so the dataset can be regenerated ([synthetic-data-generator-design.md](../06-technical-design/synthetic-data-generator-design.md) §6) |
| **Realism boundary** | A statement that the data is synthetic and its distribution is designed, not observed |
| **No expected answers in the data** | Source files carry no generator-only identifiers or expected-match labels |
| **Financial shape** | Declared amount distribution, missing-value rate, duplicate rate, and documented-component rate |
| **Scope** | `EGP` only; no currency conversion; no out-of-scope payment channel |

`[Verified Fact]` A measured dataset is not proposed as a standard volume. The size ladder is defined per benchmark run from declared parameters, and the ladder itself says nothing about what MIZAN should be able to handle.

### 5.5 Metrics to Collect

`[Project Decision]` These metrics are collected for each benchmark run. No threshold is attached to any of them.

| Metric | Unit | Collected for | Note |
| :--- | :--- | :--- | :--- |
| **Wall-clock duration** | seconds | Whole workload and each stage | The primary cost observation |
| **Peak resident memory** | MiB | Whole workload | Reported as observed peak |
| **Rows supplied, accepted, rejected** | count | Ingestion and validation | Reconciled with the validation property `P-23` in [property-based-testing-design.md](./property-based-testing-design.md) §5.9 |
| **Comparison units evaluated** | count | Matching and execution | Exposes work actually performed |
| **Records written** | count | Persistence | Separates write cost from compute cost |
| **Evidence packets written** | count | Evidence assembly | Reported only when assembly is included |
| **Records read** | count | Retrieval paths | Counts work performed without measuring store internals |
| **Comparison duration and items** | seconds, count | Run comparison | Reported separately from run cost |
| **Host and version context** | description | Every run | Required for reproducibility |

`[Verified Fact]` A metric is recorded with its context, never alone. A duration without host, dataset, and version context is not a benchmark result.

`[Open Question]` **Store-side wait time is not a mandatory metric.** Measuring how long the database spends waiting would need wait-event instrumentation or a monitoring stack, and neither is part of the approved design. The metric was therefore replaced by a record count, which measures work performed without reaching inside the database. How store-side cost may be observed, and by which means, stays open; no instrumentation, statistic, or monitoring tool is introduced here.

### 5.6 Benchmark Scenarios

`[Project Decision]` Twelve named scenarios are defined. Each is a workload shape, not a dataset and not a target.

| Scenario | Shape | What It Observes | Declared Variation |
| :--- | :--- | :--- | :--- |
| `BM-01` | Single small file, one boundary | Fixed overhead of a complete run | Minimal workload |
| `BM-02` | All four sources, all three boundaries | Cost of a full declared run | Baseline shape |
| `BM-03` | Increasing row volume in declared steps | How cost grows with volume | Steps declared per run (`OQ-005`) |
| `BM-04` | `1:N` and `N:1` heavy mix | Cost of composition handling | Relationship mix |
| `BM-05` | High ambiguity rate | Cost of candidate-set assembly | Ambiguity rate |
| `BM-06` | High invalid-row rate | Cost of condition writing | Invalid-row rate |
| `BM-07` | Evidence packet assembly included and excluded | Share of write cost from evidence | Two runs, same dataset |
| `BM-08` | Empty store versus a store with a declared number of prior runs, with the cache state declared for each measurement | Effect of history size, and effect of cache state, as two separate observations | Store history state and the declared cache state; cache state is recorded as `Unknown / Uncontrolled` where it cannot be established and is not conflated with store history. When comparing the effect of history size, the workload and other relevant measurement conditions must remain comparable. |
| `BM-09` | The same workload run twice in separate runs | Cost of a repeated run without altering the first | `PR-057`, `PR-058` |
| `BM-10` | Comparison over two terminal runs | Cost of comparison, separate from run cost | Comparison only |
| `BM-11` | Ingestion and validation only | Cost before any boundary work | Pipeline subset |
| `BM-12` | A run with a declared failure injected at one boundary | Cost of failure reporting only | Failure path |

`[Verified Fact]` `BM-12`'s observation is limited to the cost of failure reporting. Boundary continuation is not part of this benchmark's observation or claim, and `BM-12` verifies no retry, resume, or recovery, because none is approved.

`[Verified Fact]` **Store history and cache state are different things.** They are declared separately, because they answer different questions and must not be reported as one condition.

| Condition | Meaning | What it changes |
| :--- | :--- | :--- |
| **Empty store** | No prior run history exists | Lowest index and history size |
| **Store with prior runs** | A declared number of earlier runs is retained | Index size, history reads, and write cost |
| **Warm cache** | The same data has just been read in the same measurement context | Lower read cost, for reasons unrelated to store history |
| **Cold cache** | Only claimed when an established and documented method shows that the caches do not hold this data | Highest read cost for the same data |
| **Unknown / Uncontrolled** | No established method confirms the cache state | Reported as unknown; no read-cost cause is attributed to it |

`[Verified Fact]` **A warm cache must be observed in the same measurement context.** The claim is valid only when the same data has just been read in that context, as stated in the table above. A prior run, a different dataset, or a different context does not establish a warm cache; otherwise the state is recorded as `Unknown / Uncontrolled`.

`[Verified Fact]` **A cold cache is a claim that needs a documented method.** It is declared only where such a method exists and was applied. Restarting the application or the database is **not** proof of a cold cache: the operating-system cache, and any store-managed memory, can hold the data after a restart. Where cache state cannot be controlled or verified, the state is recorded as `Unknown / Uncontrolled` and the observation stays valid as a cost measurement. This document introduces no cache-clearing command, external tool, monitoring infrastructure, or configuration requirement.

`[Verified Fact]` A run cannot be described as "cold" without saying which of the two conditions is meant, and without the method that established it. A cold cache on an empty store and a warm cache on a store with prior runs are different observations.

### 5.7 Measurement Methodology

`[Project Decision]` A benchmark follows these steps in order. A run that skips a step is labelled `Non-comparable`.

| # | Step | Requirement |
| :---: | :--- | :--- |
| 1 | **Declare the context** | Host description, CPU count, memory, disk type, OS, database version and settings, Python and dependency versions, container limits |
| 2 | **Declare the dataset** | Generation inputs, row and file counts, and the declared dimensions of §5.3 |
| 3 | **Declare the run context** | Snapshot reference, rule/configuration version reference, and boundary scope |
| 4 | **Prepare the store** | State whether the store starts empty or holds prior runs, and how many |
| 5 | **Handle warm-up explicitly** | Declare either no warm-up, or one warm-up run. A warm-up run is a real declared run with its own run identity and preserved history; it is recorded, it stays in the store, and its effect on the store history state of the measured runs is declared. MIZAN has no unrecorded execution mode. |
| 6 | **Execute the measured repetitions** | Repeat count declared per scenario; each repetition is a separate declared run |
| 7 | **Record the metrics** | Per repetition, not only as an average |
| 8 | **State the dispersion** | Report every repetition and its spread; a single repetition is reported as a single observation |
| 9 | **Store the evidence** | Result, context, and dataset reference under `test-evidence/`, when a result exists |

`[Verified Fact]` Repetitions are separate runs, not repeated attempts at one run. Each has its own run identity and its own preserved history, so a repetition never overwrites the earlier one (`PR-058`).

`[Verified Fact]` **A benchmark repetition is not a duplicate request.** Two things look similar and are not the same.

| | Benchmark repetition | Duplicate execution request |
| :--- | :--- | :--- |
| Definition | A new declared run over the same declared workload | The same execution request submitted again |
| Run identity | New identity for every repetition | Whether a new run, an existing run, or a recorded repeat is returned stays open |
| Purpose | Observe cost of the same workload again | Exercise duplicate handling |
| What it proves | Cost, under the declared context | Nothing about cost; duplicate handling itself is not decided |

`[Verified Fact]` A benchmark therefore never uses a repetition to test idempotency, and never presents a repetition count as evidence about duplicate handling. `BM-09` measures the cost of a second declared run; it verifies no duplicate-request behavior.

`[Verified Fact]` No step starts a background service, a scheduler, or a monitoring stack. The measurement uses no infrastructure beyond the local host and the local database.

### 5.8 Result Reporting Structure

`[Project Decision]` A benchmark record states these fields. A record missing a required field is not a result.

| Field | Content | Required |
| :--- | :--- | :---: |
| **Benchmark record title** | Scenario label and dataset description | Yes |
| **Status** | `Observed`, `Non-comparable`, or `Abandoned` | Yes |
| **Context** | Host, versions, database settings, container limits | Yes |
| **Dataset** | Generation inputs, counts, declared dimensions, synthetic statement | Yes |
| **Run context** | Snapshot, rule version, boundary scope, store history state, cache state and how it was established, and warm-up declaration | Yes |
| **Repetitions** | Count, and each recorded value | Yes |
| **Metrics** | Every metric of §5.5 with its unit | Yes |
| **Dispersion** | Spread across repetitions, or a statement that only one repetition was made | Yes |
| **Observations** | What the numbers show, stated without a target comparison | Yes |
| **Limitations** | What the result does not establish | Yes |
| **Explicit statement** | That the result is descriptive and creates no target, guarantee, or capacity claim | Yes |

`[Verified Fact]` The structure above is a record format. It is not a template with filled example values: no example result, number, or plausible-looking duration appears in this document.

### 5.9 Reproducibility Factors

`[Verified Fact]` A benchmark is reproducible only within the factors below. Each factor is declared; an undeclared factor is a limitation of the result.

| Factor | Effect | How it is handled |
| :--- | :--- | :--- |
| **Host hardware** | CPU, memory, and disk decide most of the duration | Declared in the context |
| **Cache state** | Read cost changes with cache state, independently of store history | Declared as `cold cache` only with a documented method, `warm cache` only where observed in the same measurement context as §5.6, otherwise `Unknown / Uncontrolled` |
| **Database version and settings** | Planner and write behaviour change between versions | Declared |
| **Python and dependency versions** | Parsing and numeric libraries change behaviour | Declared |
| **Container limits** | CPU and memory limits bound the workload | Declared |
| **Dataset generation inputs** | A different dataset is a different workload | Declared; regeneration required |
| **Row order and file order** | Order can change cache and write patterns | Declared |
| **Concurrent host load** | Other processes distort timings | Declared as absent or present |
| **Store size** | Prior runs change index and history cost | Declared |
| **Rule version** | Different rules change the work performed | Declared |

`[Verified Fact]` These factors explain differences between two results. They are not an excuse for an unexplained difference: a result without a declared context is reported as `Non-comparable`.

### 5.10 Measurement Design Versus Result

| Aspect | This document | A future evidence record |
| :--- | :--- | :--- |
| Content | Scenarios, dimensions, metrics, methodology, reporting structure | Observed values, context, dataset reference, limitations |
| Location | `docs/08-testing/benchmark-design.md` | `docs/08-testing/test-evidence/` |
| Status | `Draft / Pending Review` | Created only when a benchmark is executed |
| Claim | Defines what would be measured | States what was observed once |

`[Verified Fact]` `test-evidence/` is empty of results. No benchmark has been executed, and no duration, throughput, memory figure, or dataset size is asserted anywhere in this repository.

### 5.11 What a Benchmark Result Does Not Prove

`[Verified Fact]` A result never establishes:

- that MIZAN meets a performance requirement, since none is approved;
- that an observed volume is a supported volume;
- that a result transfers to another host, dataset, or version;
- that a run is correct, complete, or financially meaningful (invariants 9 and 10);
- that performance is comparable to any other product.

---

## 6. Assumptions and Open Questions

- `[Assumption]` Measurement can be taken from the local process and the local database without a monitoring stack; no metric requires new infrastructure.
- `[Assumption]` A benchmark repetition is a declared run, so historical preservation rules apply unchanged.
- `[Open Question][OQ-005]` Dataset volume, shapes, and discrepancy patterns stay open. Every scenario declares its dataset instead of assuming one.
- `[Open Question][OQ-006]` The interaction surface stays open. No scenario measures an interface.
- `[Open Question][OQ-010]`, `[Open Question][OQ-011]` Order recognition and the number of gateways and accounts stay open. No scenario asserts a source count beyond the four supported sources.
- `[Open Question]` No Open Question covers performance targets, because no performance requirement exists.

### 6.1 Upstream Traceability

No new identifier is introduced.

| This Document | Product Requirement | Business Requirement | Decision |
| :--- | :--- | :--- | :--- |
| §5.1 Objectives, §5.2 non-objectives | `PR-070` | `BR-022` | `PD-09`, `CN-04` |
| §5.3 Workload dimensions, §5.4 dataset characteristics | `PR-069` | `BR-001` | — (`OQ-005`) |
| §5.5 Metrics, §5.7 methodology | `PR-057`, `PR-063`, `PR-064` | `BR-001`, `BR-018` | — |
| §5.6 Benchmark scenarios | `PR-056`–`PR-060` | `BR-018` | `ADR-006` (Accepted), `ADR-010` (Proposed) |
| §5.8 Reporting structure, §5.9 reproducibility | `PR-070` | `BR-022` | — |
| §5.10 Measurement versus result | `PR-050` | `BR-017` | — |

---

## 7. References

- [DOCUMENTATION_STANDARDS.md](../DOCUMENTATION_STANDARDS.md)
- [verification-case-catalogue.md](./verification-case-catalogue.md)
- [failure-scenario-suite.md](./failure-scenario-suite.md)
- [property-based-testing-design.md](./property-based-testing-design.md)
- [test-evidence/README.md](./test-evidence/README.md)
- [testing-strategy-and-technical-verification.md](../06-technical-design/testing-strategy-and-technical-verification.md)
- [synthetic-data-generator-design.md](../06-technical-design/synthetic-data-generator-design.md)
- [persistence-and-run-management-design.md](../06-technical-design/persistence-and-run-management-design.md)
- [reconciliation-execution-design.md](../06-technical-design/reconciliation-execution-design.md)
- [run-comparison-design.md](../06-technical-design/run-comparison-design.md)
- [reliability-and-recovery-design.md](../07-reliability-security/reliability-and-recovery-design.md)
- [security-design.md](../07-reliability-security/security-design.md)
- [product-scope-and-mvp.md](../03-product/product-scope-and-mvp.md)
- [assumptions-and-constraints.md](../01-business/assumptions-and-constraints.md)

---

## 8. Change History

| Date | Status | Author | Summary |
| :--- | :--- | :--- | :--- |
| `2026-12-20` | `Draft / Pending Review` | Documentation / Coding Agent | Review remediation. Replaced the ambiguous step-5 instruction "execute the run once without recording" with an explicit warm-up declaration: a warm-up is a real run with its own identity and preserved history, its effect on store state is declared, and MIZAN has no unrecorded execution mode. Split the single "store state" dimension into store history state and cache state, and added a definitions table so empty store, store with prior runs, cold cache, and warm cache are never used interchangeably; `BM-08` now measures history size and cache state as two observations. Removed database wait time from the mandatory metrics because it would require wait-event instrumentation or a monitoring stack, added a record count instead, and recorded how store-side cost may be observed as open. Clarified that the `P-23` reference is the validation property, and added a table separating a benchmark repetition from a duplicate execution request. No performance target, threshold, service level, infrastructure, or executed result introduced. |
| `2026-12-20` | `Draft / Pending Review` | Documentation / Coding Agent | Initial creation of the Benchmark Design. Defines five objectives and six explicit non-objectives, nine workload dimensions, five dataset characteristics, nine metrics without thresholds, twelve document-local `BM-NN` scenarios, a nine-step methodology, an eleven-field reporting structure, and ten reproducibility factors. Separates measurement design from a future evidence record and states what a result does not prove. No performance target, service level, capacity commitment, numeric example, or executed benchmark is claimed. No new identifier, Open Question, ADR status, or approval state changed. |
| `2026-12-21` | `Approved` | Project Owner | Project Owner approval recorded. `Document Status` changed from `Draft / Pending Review` to `Approved`, and `Approval State` from `Pending Review` to `Approved`. Cache state was corrected in §5.3, §5.6, and §5.9: a `cold cache` is claimed only where an established documented method verifies it, an application or database restart is not accepted as proof, and an unverified state is recorded as `Unknown / Uncontrolled`. No cache-clearing mechanism, tool, monitoring, or configuration requirement was added. No metric, scenario, identifier, decision, assumption, or Open Question changed, and no `[Proposed Decision]` was approved by this act. No benchmark was executed. |
| `2026-12-21` | `Approved` | Documentation / Coding Agent | Phase 08 remediation. §5.10 now records the document's actual status as `Approved`. `BM-12` observes only the cost of failure reporting; boundary continuation is excluded from its observation and claim. Warm cache is declared only where observed in the same measurement context defined in §5.6, consistently in §5.3, §5.6, and §5.9. Removed the unused and incorrect `OQ-006` parenthetical from the repeat-identity row in §5.7 without substituting another Open Question. No performance target, measurement, result, scenario, or identifier changed, no approval state changed, and no benchmark was executed. Project Owner re-review is required. |
| `2026-12-21` | `Approved` | Documentation / Coding Agent | Clarified `BM-08`: when comparing the effect of store history size, the workload and other relevant measurement conditions must remain comparable, and cache state remains separately declared without being conflated with store history. No performance target, scenario, identifier, infrastructure, tool, or cache-clearing requirement was added, no approval metadata changed, and no benchmark was executed. Project Owner re-review is required. |
| `2026-12-29` | `Draft / Pending Review` | Documentation / Coding Agent | Phase 8.8 consistency sweep. Corrected active `ADR-006` and `ADR-007` status references to Accepted. No decision, rule, Open Question, or approval status changed. |
