# Property Run Observation — 2026-12-31

## 1. Context

| Field | Value |
| :--- | :--- |
| **Date** | `2026-12-31` |
| **Hypothesis profile** | `mizan` (`max_examples=100`, `deadline=None`) |
| **Host** | `fedora`, Python `3.14.11` |
| **Command** | `pytest` against the Phase 8.16 property files and the existing ingestion property file |

A passing property is evidence only for the generated domain and the assertions written in the test.

## 2. Results

| Property | Status | Evidence | What the assertions establish | What they do not establish |
| :--- | :--- | :--- | :--- | :--- |
| `P-01` | Blocked | No money-total reporting path exists | — | Exact decimal totals |
| `P-02` | Partial / Passed for executed checks | Existing parse/ingest Hypothesis checks; new canonical Decimal scale check; PostgreSQL round-trip of selected amounts | Supplied decimal values survive parse, ingest, canonical transform, and selected PostgreSQL reads | Every representable amount; trailing-zero scale after `NUMERIC` storage |
| `P-03` | Partial | Missing required amount is never stored as zero and is not canonicalized | Unavailable required amount is not `0` | Contribution to a total, because no total path exists |
| `P-04` | Passed for generated non-`EGP` order currencies | `test_non_egp_record_never_reaches_a_canonical_financial_value` | Invalid non-`EGP` records are refused by the transformation engine | Out-of-scope payment channels |
| `P-05` | Partial | Existing immutability and preservation integration tests | Selected preserved records remain unchanged on covered paths | Every processing, failure, comparison, and review path as one property |
| `P-06` | Passed for generated order rows | `test_every_canonical_order_traces_to_exactly_one_valid_raw_record` | Each canonical order cites one valid raw location | Other source files as generated populations |
| `P-07` | Passed for generated mixed order rows | Same test refuses invalid rows | Canonical orders come only from valid raw orders | Full multi-file invalid populations |
| `P-08` | Passed for generated order values | `test_same_declared_input_produces_equal_canonical_order_values` | Two transforms of the same declared order record produce equal canonical values | Cross-environment determinism |
| `P-09` | Passed for generated amount/date pairs | `test_amount_and_date_alone_never_confirm_a_match` | Equal amount and near dates with different references never confirm | Other boundaries |
| `P-10` | Passed for generated candidate counts | `test_ambiguous_units_keep_a_complete_candidate_set_without_selection` | Ambiguous units keep every generated candidate and expose no selection field | Persisted candidate-set ordering |
| `P-11` | Passed for generated mixed dispositions | `test_confirmed_count_equals_confirmed_dispositions_and_excludes_ambiguous` | Engine summary confirmed counts equal recorded confirmed dispositions | `MatchingRunResult.confirmed_match_count`, which failed `VC-51` |
| `P-12` | Passed for generated `1:1` and `1:N` units | `test_unit_members_are_retained_once_and_match_the_recorded_composition` | Members are unique and retained | Every `N:1` and settlement composition |
| `P-13` | Passed for generated authorization-only inputs | `test_authorization_without_capture_asserts_neither_capture_nor_unpaid` | Authorization is excluded; recorded statements do not say unpaid or received | Later void sequences |
| `P-14` | Passed for generated evaluated populations | `test_evaluated_units_have_one_disposition_and_unevaluated_units_have_none` | Eligible engine units receive exactly one of the three dispositions | Interrupted persisted runs |
| `P-15` | Passed for generated ineligible and undetermined units | Same test | Unevaluated engine units receive no disposition and are not counted unmatched | Early-stop persistence paths |
| `P-16` | Passed for generated confirmed, ambiguous, and unmatched shapes | `test_disposition_and_evidence_shape_agree` | Match Group, Candidate Set, and neither agree with the three dispositions | Persisted packet completeness |
| `P-17` | Partial | Existing second-run integration tests | Covered second runs do not rewrite the first run | A generated second-run property |
| `P-18` | Partial | Existing repeated-execution tests | Covered repeats leave the first run unchanged | Open repeated-request handling |
| `P-19` | Partial | Existing append-only and capability tests | Covered update/delete attempts are refused | Enumeration of every reachable capability as one property |
| `P-20` | Passed for generated composition changes | `test_unchanged_anchor_with_changed_composition_is_regrouped` | Unchanged order anchor with added payment members is `Regrouped Outcome` | Settlement-boundary regrouping |
| `P-21` | Passed for generated added/dropped/shared identities | `test_each_identity_receives_one_classification_and_counts_match_items` | Each identity has one classification and counts match items | Collision and unidentifiable groups |
| `P-22` | Passed for generated added/dropped pairs | `test_reversing_the_ordered_pair_mirrors_added_and_dropped` | Reversing the pair mirrors `Added Outcome` and `Dropped Outcome` | Symmetry of `Changed`, `Regrouped`, or `Unchanged` |
| `P-23` | Passed | Existing ingestion property file from Phase 8.15 | Accepted, invalid, and rejected rows account for the supplied population | — |

## 3. Counterexamples

No Hypothesis counterexample was observed in this run. The `VC-51` failure is an example-based catalogue check, not a property counterexample.
