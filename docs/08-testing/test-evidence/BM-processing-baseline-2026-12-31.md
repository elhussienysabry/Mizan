# Benchmark Record — Ingestion and Canonicalization Baseline

## 1. Record

| Field | Value |
| :--- | :--- |
| **Title** | Existing processing baseline harness, sizes `100`, `1000`, `5000` |
| **Status** | Observed |
| **Date** | `2026-12-31` |
| **Script** | `scripts/development/benchmark_processing.py` |
| **Raw result** | `BM-processing-baseline-2026-12-31.json` |

This result is descriptive. It creates no target, service level, or capacity claim.

## 2. Context

| Field | Observed value |
| :--- | :--- |
| Host | `fedora` |
| Platform | `Linux-7.3.11-200.fc44.x86_64-x86_64-with-glibc2.43` |
| CPU count | `8` |
| Memory bytes | `33288892416` |
| Python | `3.14.11` |
| SQLAlchemy | `2.0.54` |
| PostgreSQL | `18.6` |
| Database | `mizan_benchmark` on `127.0.0.1:55436` |
| Cache state | `Unknown / Uncontrolled` |
| Store history | Empty per size after truncate |
| Warm-up | None |
| Repetitions | `1` |
| Concurrent host load | Not established |

The configured development database was not used.

## 3. Dataset

| Field | Observed value |
| :--- | :--- |
| Synthetic | Yes |
| Scenario | `normal` |
| Seed | `42` |
| Generator version | `0.1.0` |
| Currency | `EGP` |
| Size ladder | `100`, `1000`, `5000` orders |
| Composition | Sizes above `500` orders were composed from independent generator runs of at most `500` orders. The harness JSON records `generations` and only the first three `orders_per_generation` values; for size `5000` that observed list is `[500, 500, 500]` with `generations` `10`. |

The measured dataset is not a supported volume.

## 4. Execution Method

The existing harness generated synthetic files, ingested them, and canonicalized them. It did not measure matching, evidence assembly, or comparison.

The first unmodified run failed during `TRUNCATE ... CASCADE` because later migrations added immutability guards on comparison and related tables. User triggers were disabled only on the isolated `mizan_benchmark` database so the existing harness could truncate. Application code was not changed.

## 5. Observed Metrics

| Orders | Raw records | Ingestion seconds | Canonicalization seconds | Ingestion + canonicalization seconds | Canonicalization status |
| ---: | ---: | ---: | ---: | ---: | :--- |
| `100` | `500` | `0.4103` | `2.1752` | `2.5854` | `COMPLETED` |
| `1000` | `5000` | `4.8682` | `20.7692` | `25.6373` | `COMPLETED` |
| `5000` | `25000` | `24.0579` | `114.1766` | `138.2345` | `COMPLETED` |

Each size is one observation. No average or dispersion across repetitions is available.

Validation outcomes were all valid for every measured size. Canonical records equalled raw records.

## 6. Mapping to Named Scenarios

| Scenario | Status | Note |
| :--- | :--- | :--- |
| `BM-03` | Partial | Volume steps `100`, `1000`, `5000` were measured for ingestion and canonicalization only |
| `BM-11` | Partial | Ingestion duration was recorded; validation was not isolated from ingestion |
| `BM-01`, `BM-02`, `BM-04`–`BM-10`, `BM-12` | Planned | Not executed; the existing harness does not measure those shapes |

## 7. Limitations

- Single observations only
- Cache state unknown
- Matching, packets, comparison, history, and failure-path cost were not measured
- Peak resident memory was not collected by the existing harness
- Trigger disable was required on the isolated benchmark database
- Results do not transfer to another host, dataset, or version
- The harness abbreviates `orders_per_generation` to the first three chunks; the JSON is stored as emitted
