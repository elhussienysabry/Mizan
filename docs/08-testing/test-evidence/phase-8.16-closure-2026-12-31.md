# Phase 8.16 Closure Record — 2026-12-31

## 1. Record Identity

| Field | Value |
| :--- | :--- |
| **Record kind** | Phase closure observation with documented limitations |
| **Date** | `2026-12-31` |
| **Branch** | `test/phase-8.16-verification-coverage` |
| **HEAD at closure inspection** | `738727dc172b7071933d6cd057bd67f89d559ecf` |
| **Baseline** | `484b0a7d5448f827003bc96046142c5bad37d707` |
| **Host** | `fedora`, Linux `7.3.11-200.fc44.x86_64` |
| **Python** | `3.14.11` |
| **PostgreSQL** | Isolated cluster on `127.0.0.1:55436` |
| **Test database** | `mizan_test` |
| **Configured development database** | Not used. Port `5433` was not started. Port `5432` was not modified. |

This record states observed evidence only. It approves no case, property, benchmark, Open Question, or readiness claim.

**Closure does not mean every catalogue item is verified.**

## 2. Phase Objective and Scope

Phase 8.16 completed remaining approved verification coverage after Phase 8.15, recorded executed evidence, and later corrected the `VC-51` confirmed-match count.

In scope for this closure:

- Reconcile every `VC-01`–`VC-53`, `FS-01`–`FS-32`, `P-01`–`P-23`, and `BM-01`–`BM-12` item against executed evidence.
- Preserve historical results, including the original `VC-51` failure.
- Record remaining limitations.

Out of scope for this closure, and not implemented here:

- Review-note or audit capabilities
- Retry functionality
- Financial total reporting
- Host-restart experiments
- New benchmark measurements
- Open Question resolution
- Application behavior or schema changes

## 3. Status Vocabulary

| Status | Meaning in this record |
| :--- | :--- |
| **Verified** | Passing tests from the closure suite establish the stated objective for the covered path. Remaining limitations are named and do not leave a material clause of that objective untested on the covered path. |
| **Partially Verified** | Related passing tests exist, but at least one material clause, boundary, generated domain, or diagnostic path is not established. |
| **Blocked** | A required capability, reporting path, or owner decision is absent. |
| **Not Executed** | The check could be attempted, but it was not run. |
| **Out of Scope** | Prior Phase 8.16 records and the current implementation leave the required capability unimplemented as out of the current product path. |

A passing suite is not a catalogue pass. Historical Phase 8.16 wording (`Passed`, `Partial`, `Failed`, `Planned`) is preserved in the earlier records and is mapped here without rewriting those records.

`P-03` is `Partially Verified` for the unavailable-amount clause. Its totaling clause remains blocked because no total path exists.

## 4. Implemented Verification Coverage

Phase 8.15 already covered input safety and ingestion properties, including `VC-06`, `VC-07`, `FS-04`, `FS-27`, parse/ingest `P-02`, and `P-23`.

Phase 8.16 added:

- Canonical properties in `tests/property/test_canonical_properties.py`
- Matching properties in `tests/property/test_matching_properties.py`
- Comparison properties in `tests/property/test_comparison_properties.py`
- Unit catalogue checks in `tests/unit/test_phase_8_16_verification_gaps.py`
- PostgreSQL checks in `tests/integration/test_phase_8_16_persistence_postgres.py`
- Persisted `VC-51` query checks in `tests/integration/test_record_evidence_packet_postgres.py`
- End-to-end `confirmed_match_count` assertions in `tests/integration/test_end_to_end_integration_postgres.py`

Existing earlier-phase tests remain supporting evidence only for the assertions they contain. This record does not treat an earlier test as a newly written Phase 8.16 case.

## 5. Final Test and Lint Results

Closure rerun on `2026-12-31`:

| Check | Observed result |
| :--- | :--- |
| `ruff check src tests` | Passed |
| `ruff format --check src tests` | Passed |
| `pytest` | `853` passed, `1` warning |

The warning is the existing SQLAlchemy `SAWarning` for a fully NULL primary-key lookup when `rule_version_id` is `None` in `test_missing_rule_version_writes_no_matching_run`.

Historical suite results, preserved:

| Run | Result | Record |
| :--- | :--- | :--- |
| Phase 8.16 verification run | `846` passed, `1` failed | `phase-8.16-verification-run.md` |
| `VC-51` post-fix suite | `853` passed | `VC-51-post-fix-2026-12-31.md` |
| Phase 8.16 closure rerun | `853` passed | this record |

## 6. VC-51 Defect and Resolution

Original observation, preserved in `VC-51.md`:

- One `engine_evaluated` `Confirmed Match` plus one `caller_declared` `Confirmed Match`
- `confirmed_match_count` observed as `2`
- Status: Failed

Root cause: `MatchingRunResult.confirmed_match_count` counted every `Confirmed Match` and ignored provenance.

Resolution in commit `738727dc172b7071933d6cd057bd67f89d559ecf`: count only outcomes that are both `Confirmed Match` and `engine_evaluated`. Provenance groups remain separately represented. Matching decisions and `ADR-011` semantics were not changed.

Post-fix observation: `VC-51-post-fix-2026-12-31.md`. Closure rerun: the original failing test and the added regression tests passed.

Current `VC-51` status: **Verified** for the executed constructed and persisted assertions. The original failure record is unchanged and remains linked from this closure record.

## 7. Benchmark Measurements and Limitations

The only executed benchmark remains the isolated ingestion-and-canonicalization observation in `BM-processing-baseline-2026-12-31.md` and `.json`.

| Orders | Ingestion seconds | Canonicalization seconds | Combined seconds |
| ---: | ---: | ---: | ---: |
| `100` | `0.4103` | `2.1752` | `2.5854` |
| `1000` | `4.8682` | `20.7692` | `25.6373` |
| `5000` | `24.0579` | `114.1766` | `138.2345` |

These are single observations. Cache state is `Unknown / Uncontrolled`. Peak resident memory was not collected. Matching, packets, comparison, history, and failure-path cost were not measured. The result creates no target, service level, or capacity claim. No new benchmark was run for this closure.

## 8. Verification Case Reconciliation

| ID | Status | Evidence | Remaining limitation |
| :--- | :--- | :--- | :--- |
| `VC-01` | Verified | `test_ingestion_workflow_postgres` stores preserved `file_content`; ingestion tests compare `sha256` to supplied bytes | — |
| `VC-02` | Verified | Malformed CSV, invalid encoding, and empty-file tests record file-level failure and do not treat the file as empty-valid | — |
| `VC-03` | Verified | Mixed valid/invalid ingestion tests preserve rejected rows and continue valid rows | — |
| `VC-04` | Partially Verified | Required-field validation refuses empty and unavailable markers; missing required amounts are not stored as zero | Catalogue expects a missing required value to stay marked unavailable; current tests treat required absence as an invalid-record condition |
| `VC-05` | Partially Verified | Duplicate rows stay distinct raw records | Duplicate-review condition remains rule-dependent |
| `VC-06` | Verified | Phase 8.15 input-safety tests, rerun in the closure suite | — |
| `VC-07` | Verified | Phase 8.15 crafted-name tests, rerun in the closure suite | — |
| `VC-08` | Partially Verified | Invalid encoding and NUL content are reported | Delimiter and quoting ambiguity are not fully enumerated |
| `VC-09` | Partially Verified | Repeated ingestion creates a new run and leaves the first run unchanged | Catalogue precondition is a resubmission after a failed attempt |
| `VC-10` | Partially Verified | Decimal parse, transform, and selected PostgreSQL amounts keep supplied values | No total path exists; drift in a total is untested |
| `VC-11` | Partially Verified | Unavailable required amount is not stored or canonicalized as zero | Contribution to a total is untested |
| `VC-12` | Verified | Canonical transform and persistence keep raw cells and provenance links | — |
| `VC-13` | Verified | Invalid and rejected records are not canonicalized | — |
| `VC-14` | Partially Verified | Non-`EGP` records are refused and not converted | Out-of-scope payment channels are not a generated population |
| `VC-15` | Partially Verified | Amount and near dates without a shared reference never confirm | Orders-to-payments engine only |
| `VC-16` | Partially Verified | Ambiguous units keep a complete candidate set and no selection field | Other boundaries and persisted candidate-set order are not fully generated |
| `VC-17` | Not Executed | Amount-mismatch tests assert `Unmatched / Exception` with `amount_outside_tolerance` | No executed assertion records mutually inconsistent candidates as a contradiction with no confirmation and no arbitrated winner |
| `VC-18` | Partially Verified | One-sided units stay unmatched with missing-evidence markers | Investigation “case stays open” is not a review-note path |
| `VC-19` | Partially Verified | `1:N` members are retained | `N:1` and settlement compositions are not fully generated |
| `VC-20` | Partially Verified | Authorization-only payment is excluded and does not assert unpaid or received | Later-void sequence is not tested |
| `VC-21` | Partially Verified | End-to-end confirmed matches carry evidence packets | Packet completeness of every missing-element statement is not one catalogue assertion |
| `VC-22` | Partially Verified | Matching properties and local route: evaluated units receive one disposition | Interrupted persisted populations are not generated |
| `VC-23` | Partially Verified | Comparison and mixed-run tests keep other-boundary outcomes visible | A dedicated injected one-boundary matching failure is not a named case |
| `VC-24` | Partially Verified | `PARTIALLY_COMPLETED` runs keep recorded dispositions | Every limitation/status pairing is not enumerated |
| `VC-25` | Partially Verified | Unevaluated, ineligible, and undetermined units receive no disposition | Early-stop persistence paths remain incomplete |
| `VC-26` | Partially Verified | Engine summary states eligibility, dispositions, and excluded counts | Query view does not expose every excluded-scope clause as one report |
| `VC-27` | Partially Verified | Mixed end-to-end run records financial and technical conditions separately | Every mixed input shape is not generated |
| `VC-28` | Partially Verified | Settlement components remain separate fields | `OQ-012` and `OQ-014` remain open; classification stays provisional |
| `VC-29` | Blocked | No review-note capability exists | Capability absent; `OQ-025` unresolved |
| `VC-30` | Blocked | No human-note capability exists | Capability absent; `OQ-025` unresolved |
| `VC-31` | Partially Verified | Use-case and CLI name inventory exposes no refund, adjustment, journal, approval, or closure action | Inventory of current names only; not every reachable operation is enumerated |
| `VC-32` | Partially Verified | Matching-run creation stores one snapshot and one rule version | A later-change attempt against those bindings was not a named assertion; `ADR-010` remains Proposed |
| `VC-33` | Partially Verified | Repeated matching-run creation and repeated ingestion/canonicalization keep prior records | Every later-run structure is not one generated property |
| `VC-34` | Partially Verified | Earlier runs remain stored after later runs | No dedicated history-query surface exists while `OQ-006` is open |
| `VC-35` | Partially Verified | Covered repeats leave the first run unchanged | Repeated-request handling remains open |
| `VC-36` | Partially Verified | Unknown-run execution creates no matching state | No dedicated retry command exists |
| `VC-37` | Partially Verified | Matching-run creation reports database-initialization failure | Unreachable-store diagnostic for every start path is not fully executed |
| `VC-38` | Partially Verified | Non-terminal comparison is refused with `Run Not Terminal` and no items | Tests do not assert that the refusal is never presented as “no differences”; `has_differences` is false whenever items are empty |
| `VC-39` | Verified | Comparison leaves both runs unchanged | — |
| `VC-40` | Partially Verified | Comparison results carry no correctness judgement | No reporting surface presents comparison as a financial finding, and none was added |
| `VC-41` | Partially Verified | Comparison records identify baseline and target runs | Every identifier pairing is not a generated population |
| `VC-42` | Partially Verified | CLI and use-case failures name the stage and do not print success | Interaction surface remains open (`OQ-006`) |
| `VC-43` | Partially Verified | Secret and connection-string redaction tests hide credentials | Rejected-record feedback is not shown to omit every source value |
| `VC-44` | Partially Verified | Persistence guards refuse update/delete of preserved records | Enumeration of every reachable capability is not one property |
| `VC-45` | Partially Verified | End-to-end lineage traces canonical records to raw records and files | A missing-link statement for every broken chain is not separately asserted |
| `VC-46` | Out of Scope | Full audit implementation remains unimplemented | No audit-agreement check can be executed |
| `VC-47` | Not Executed | Tests and fixtures use synthetic data | No executed assertion shows that run, comparison, or report output labels data as synthetic |
| `VC-48` | Out of Scope | Stage-outcome recording exists as an explicit path | Automatic one-outcome-per-eligible-source-record recording was left out of scope |
| `VC-49` | Partially Verified | Ingestion limitations state that valid records are not proven financially correct; missing-counterpart analysis does not call unmatched a loss | Other applicable guardrails are not asserted on run, comparison, or report output; reporting surface remains limited by `OQ-006` |
| `VC-50` | Verified | Persistence stores explicit `engine_evaluated` and `caller_declared` values; missing/invalid provenance is refused | — |
| `VC-51` | Verified | Post-fix constructed, persisted, and finalization assertions; closure suite passed | Historical failure remains in `VC-51.md` |
| `VC-52` | Verified | A unit that already holds an outcome rejects a second outcome | — |
| `VC-53` | Verified | Provenance mismatch is uncompared and names both values | — |

## 9. Failure Scenario Reconciliation

| ID | Status | Evidence | Remaining limitation |
| :--- | :--- | :--- | :--- |
| `FS-01` | Partially Verified | Malformed and unreadable files fail at file level and preserve bytes | Diagnostic clause when durable evidence cannot be written is not separately executed |
| `FS-02` | Partially Verified | Missing required columns fail structurally | Store-unavailable diagnostic clause not separately executed |
| `FS-03` | Partially Verified | Header-only files report zero rows and are not full coverage | Store-unavailable diagnostic clause not separately executed |
| `FS-04` | Partially Verified | Phase 8.15 crafted-name tests | Store-unavailable diagnostic clause not separately executed |
| `FS-05` | Not Executed | Invalid encoding and NUL content are explicit file failures | Ambiguous encoding, delimiter, quoting, or line endings are not reported as ambiguity; the reader uses fixed UTF-8 and comma CSV |
| `FS-06` | Partially Verified | Rejected rows stay preserved with counts | Store-unavailable diagnostic clause not separately executed |
| `FS-07` | Partially Verified | Missing required values are refused and are not stored as zero | Catalogue expects the value to stay explicitly unavailable; required absence is currently an invalid-record condition; store-unavailable diagnostic clause not separately executed |
| `FS-08` | Partially Verified | Duplicate rows stay distinct | Duplicate-review condition remains rule-dependent |
| `FS-09` | Partially Verified | Matching-run creation reports database-initialization failure | Unreachable PostgreSQL at matching-run start is not a dedicated execution |
| `FS-10` | Partially Verified | Persistence failure rolls back matching writes | Mid-run store loss and later incomplete-coverage write are not fully injected |
| `FS-11` | Blocked | Missing packet currently blocks finalization | Dedicated unconfirmed-packet injection is unimplemented |
| `FS-12` | Blocked | No dedicated preserved-file retrieval failure injection exists | Capability/injection path absent |
| `FS-13` | Partially Verified | Finalization failure leaves the run `RUNNING` with written outcomes | Process-kill without shutdown was not executed |
| `FS-14` | Not Executed | Host restart was not run | Uncontrolled host-restart experiments were excluded from this closure |
| `FS-15` | Partially Verified | Non-terminal comparison is refused with `Run Not Terminal` and no items | Tests do not assert that the refusal is never shown as “no differences”; durable refusal record is not claimed |
| `FS-16` | Partially Verified | Covered repeats leave the first run unchanged | Duplicate-request shape remains open |
| `FS-17` | Partially Verified | Unknown-run execution creates no matching state | No dedicated retry command exists |
| `FS-18` | Partially Verified | Separate runs can be created for a later declared context | Changed-context duplicate handling is not a named scenario execution |
| `FS-19` | Partially Verified | Deferred or unevaluated boundaries do not fabricate unmatched outcomes | Injected one-boundary dependency failure is incomplete |
| `FS-20` | Partially Verified | Partial matching runs record incomplete coverage | Early-stop persistence paths remain incomplete |
| `FS-21` | Partially Verified | Prepared but unevaluated units receive no disposition | Every non-evaluated reporting path is not enumerated |
| `FS-22` | Partially Verified | Snapshot membership is fixed at ingestion persistence | A dedicated “add file to existing snapshot” refusal test is not named |
| `FS-23` | Partially Verified | Missing rule version is refused and writes no matching run | Refusal occurs at persistence lookup after the use case forwards `None`; diagnostic clause when durable evidence cannot be written is not separately executed |
| `FS-24` | Partially Verified | Update/delete attempts against preserved rows are refused | Not every application capability is enumerated |
| `FS-25` | Partially Verified | Identity-definition mismatch is refused as `Not Comparable` with no items | Tests do not assert that the refusal is never shown as zero differences; `Q-1` remains pending in the refusal detail |
| `FS-26` | Partially Verified | Empty password and missing database password fail closed | Every missing secret path is not enumerated |
| `FS-27` | Partially Verified | Phase 8.15 injection-content tests treat cells as data | Store-unavailable diagnostic clause not separately executed |
| `FS-28` | Partially Verified | Redaction tests hide secrets | Rejected-record source values in every feedback path are not shown omitted |
| `FS-29` | Partially Verified | Tampered stored file content is refused on reread | General detection of host/database modification is not claimed |
| `FS-30` | Out of Scope | Full audit write path is unimplemented | Audit-write failure cannot be executed |
| `FS-31` | Out of Scope | Full audit implementation remains unimplemented | Absence of an audit trail cannot be executed |
| `FS-32` | Out of Scope | Full audit implementation remains unimplemented | Missing audit-evidence retrieval cannot be executed |

## 10. Property Reconciliation

Hypothesis checks cover only the generated domain and the written assertions. No counterexample was observed in the Phase 8.16 property run. The closure suite reran those properties successfully.

| ID | Status | Evidence | Remaining limitation |
| :--- | :--- | :--- | :--- |
| `P-01` | Blocked | No money-total reporting path exists | Exact decimal totals cannot be executed |
| `P-02` | Partially Verified | Parse/ingest Hypothesis checks; canonical scale check; PostgreSQL round-trip of selected amounts | Trailing-zero scale after `NUMERIC` storage was not asserted; every representable amount was not generated |
| `P-03` | Partially Verified | Unavailable required amount is never zero and is not canonicalized | Totaling clause remains blocked because no total path exists |
| `P-04` | Partially Verified | Generated non-`EGP` order records never reach a canonical financial value | Other source files and payment channels are not the generated population |
| `P-05` | Partially Verified | Covered immutability and preservation tests | Not every processing, failure, comparison, and review path is one generated property |
| `P-06` | Partially Verified | Generated order rows trace to one valid raw location | Other source files are not the generated population |
| `P-07` | Partially Verified | Generated mixed order rows produce canonical orders only from valid raw orders | Full multi-file invalid populations are not generated |
| `P-08` | Partially Verified | Two transforms of the same declared order record produce equal canonical values | Cross-environment determinism is not claimed |
| `P-09` | Partially Verified | Generated amount/date pairs never confirm | Other boundaries are not generated |
| `P-10` | Partially Verified | Generated ambiguous units keep every candidate and expose no selection field | Persisted candidate-set ordering is not generated |
| `P-11` | Partially Verified | Engine summary confirmed counts equal recorded confirmed dispositions and exclude ambiguous units | `MatchingRunResult.confirmed_match_count` is provenance-aware under `VC-51` and is not the same count as every stored `Confirmed Match` |
| `P-12` | Partially Verified | Generated `1:1` and `1:N` members are unique and retained | Every `N:1` and settlement composition is not generated |
| `P-13` | Partially Verified | Generated authorization-only inputs assert neither capture nor unpaid | Later void sequences are not generated |
| `P-14` | Partially Verified | Generated evaluated units receive exactly one disposition | Interrupted persisted runs are not generated |
| `P-15` | Partially Verified | Generated unevaluated units receive no disposition | Early-stop persistence paths are not generated |
| `P-16` | Partially Verified | Generated disposition and evidence shape agree | Persisted packet completeness is not generated |
| `P-17` | Partially Verified | Covered second runs do not rewrite the first run | No generated second-run property |
| `P-18` | Partially Verified | Covered repeats leave the first run unchanged | Repeated-request handling remains open |
| `P-19` | Partially Verified | Covered update/delete attempts are refused | Enumeration of every reachable capability is not one property |
| `P-20` | Partially Verified | Generated unchanged order anchor with changed payment members is regrouped | Settlement-boundary regrouping is not generated |
| `P-21` | Partially Verified | Generated identities receive one classification and counts match items | Collision and unidentifiable groups are example-tested, not generated |
| `P-22` | Partially Verified | Generated reverse pair mirrors `Added` and `Dropped` | Symmetry of `Changed`, `Regrouped`, or `Unchanged` is not claimed |
| `P-23` | Partially Verified | Phase 8.15 ingestion properties account for accepted, invalid, and rejected order rows and preserve them | Other source files are not the generated population |

## 11. Benchmark Reconciliation

| ID | Status | Evidence | Remaining limitation |
| :--- | :--- | :--- | :--- |
| `BM-01` | Not Executed | Existing harness does not measure this shape | — |
| `BM-02` | Not Executed | Full three-boundary run cost was not measured | — |
| `BM-03` | Partially Verified | Volume steps `100`, `1000`, `5000` measured for ingestion and canonicalization only | Matching and later stages unmeasured; one repetition; cache unknown |
| `BM-04` | Not Executed | Relationship-mix cost was not measured | — |
| `BM-05` | Not Executed | Ambiguity-rate cost was not measured | — |
| `BM-06` | Not Executed | Invalid-row-rate cost was not measured | — |
| `BM-07` | Not Executed | Packet-assembly cost was not measured | — |
| `BM-08` | Not Executed | History-size and cache-state comparison was not measured | — |
| `BM-09` | Not Executed | Repeated-run cost was not measured | — |
| `BM-10` | Not Executed | Comparison cost was not measured | — |
| `BM-11` | Partially Verified | Ingestion duration was recorded | Validation was not isolated from ingestion |
| `BM-12` | Not Executed | Failure-path cost was not measured | — |

## 12. Remaining Blocked, Partial, and Unexecuted Items

Blocked:

- `P-01`
- `P-03` totaling clause
- `VC-29`, `VC-30`
- `FS-11`, `FS-12`

Out of Scope:

- `VC-46`, `VC-48`
- `FS-30`, `FS-31`, `FS-32`

Not Executed:

- `VC-17`, `VC-47`
- `FS-05`, `FS-14`
- `BM-01`, `BM-02`, `BM-04`–`BM-10`, `BM-12`

Partially Verified items remain listed in the tables above. They are incomplete catalogue obligations.

## 13. Deferred Capabilities and Dependencies

| Capability or dependency | Effect on closure |
| :--- | :--- |
| Review notes | `VC-29` and `VC-30` stay blocked |
| Full audit recording | `VC-46` and `FS-30`–`FS-32` stay out of scope |
| Automatic stage-outcome recording for every eligible source record | `VC-48` stays out of scope |
| Retry command | `VC-36` and `FS-17` stay partial |
| Money-total reporting | `P-01` stays blocked; `P-03` totaling stays blocked |
| Dedicated unconfirmed-packet and missing preserved-file injections | `FS-11` and `FS-12` stay blocked |
| Host restart | `FS-14` stays not executed |
| Interaction surface | `VC-42`, `VC-43`, `VC-47`, and `VC-49` remain limited by `OQ-006` |
| Matching, packet, comparison, and failure-path benchmark harness | Most `BM-*` scenarios stay not executed |

## 14. Unresolved Open Questions

The following remain unresolved:

- `OQ-004`, `OQ-005`, `OQ-006`
- `OQ-010`, `OQ-012`, `OQ-014`
- `OQ-016`–`OQ-025`
- `Q-1`, `Q-2`, `Q-3`
- Repeated-request handling
- Audit-write blocking behavior
- Interrupted-run detection mechanism

This closure resolves none of them.

## 15. Historical Records Preserved

These records were left as written:

- `phase-8.16-verification-run.md` — original suite `846` passed, `1` failed
- `VC-51.md` — original `VC-51` failure
- `property-run-2026-12-31.md`
- `failure-and-gap-observations-2026-12-31.md`
- `BM-processing-baseline-2026-12-31.md` and `.json`
- `VC-51-post-fix-2026-12-31.md`

`VC-51.md` remains the Failed observation. This closure record and the post-fix observation link that failure to the later passing evidence.

## 16. Final Closure Status

**Phase 8.16 is CLOSED WITH DOCUMENTED LIMITATIONS.**

The closure suite passed. The `VC-51` defect is resolved and rechecked. Incomplete catalogue, property, failure, and benchmark items remain visible in this record. Closure is not a statement that every approved verification item is verified, and it is not a production-readiness claim.
