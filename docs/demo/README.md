# MIZAN demonstration

This guide runs a **synthetic Northstar Commerce** scenario against the real Application API, Web UI, and PostgreSQL database. It does not use production data, customer data, or a mock interface.

The demonstration is a local developer walkthrough. It is not a production deployment, and it does not resolve `OQ-005` or `OQ-006`.

## 1. Business problem

Northstar Commerce sells online and collects card payments through a gateway. Finance Operations need to see:

- which orders, payments, and settlement lines the matching engine could confirm
- which relationships remain unmatched, ambiguous, or financially different
- which source rows support each outcome
- which records failed validation before matching

MIZAN reads the source files, keeps them unchanged, and stores engine-evaluated results with evidence. It does not post refunds, ledger adjustments, or bank matches.

## 2. Isolation and data safety

| Item | Value |
| :--- | :--- |
| Demonstration database | `mizan_demo` |
| Protected databases | configured development database, `<POSTGRES_DB>_test`, `postgres`, `template0`, `template1` |
| Demo input root | `data/demo/input` |
| Demo batch directory | `northstar-week` |
| Snapshot name | `northstar-demo-week` |
| Rule version label | `northstar-demo-v1` |

`scripts/demo/setup.py` creates and migrates only `mizan_demo`. It does not change the development database.

`scripts/demo/reset.py` drops only `mizan_demo`. It refuses protected database names. It does **not** delete:

- the development database `mizan`
- the integration-test database
- the CSV files under `data/demo/input`
- Docker volumes

The CSVs are synthetic demonstration files. Amounts use exact decimal text. The invalid order amount `12O.50` is intentional.

## 3. Source data

`data/demo/input/northstar-week/` contains five CSV files:

| File | Role in the scenario |
| :--- | :--- |
| `orders.csv` | Five valid orders and one invalid amount |
| `payments.csv` | Confirmed capture, two payments for one order, an amount mismatch, and an unavailable merchant-order reference |
| `gateway_settlements.csv` | One settlement batch |
| `gateway_settlement_lines.csv` | Payment-linked lines plus one extra `80.00` line |
| `bank_transactions.csv` | A `1220.00` credit for the settlement payout |

Matching covers **Orders → Payments** and **Payments → Gateway Settlements**. Bank transactions are ingested and canonicalized. Matching Gateway Settlements to Bank Transactions remains deferred. The bank narrative is not a matching key.

## 4. Startup

Prerequisites: Python 3.11+, Docker Compose, and the local `.env` used for development.

```bash
cp .env.example .env   # only if .env does not already exist
make up
python -m pip install -e ".[dev]"
```

Create the isolated demonstration database:

```bash
PYTHONPATH=src python3 scripts/demo/setup.py
```

Start the Application API against `mizan_demo`. Replace the URL with the local credentials and port from `.env`:

```bash
export DATABASE_URL="postgresql://mizan:mizanpass@localhost:5433/mizan_demo"
export POSTGRES_DB=mizan_demo
export MIZAN_API_INGESTION_ROOT="$PWD/data/demo/input"
export MIZAN_API_CORS_ORIGINS="http://127.0.0.1:5173"
PYTHONPATH=src python3 -c "from mizan.interfaces.api.app import main; main()"
```

In a second terminal, start the Web UI. If the project volume is mounted `noexec`, run frontend commands from a copy on an executable filesystem:

```bash
cd frontend
cp .env.example .env
npm install
npm run dev
```

Open `http://127.0.0.1:5173`. Leave `VITE_API_BASE_URL` empty so Vite proxies to the API.

The same isolated database can be prepared and executed from the CLI:

```bash
mizan demo setup
mizan demo run
```

`mizan demo run` uses the real application use cases against `mizan_demo`. It does not write the development database.

Load the scenario through the real API:

```bash
PYTHONPATH=src python3 scripts/demo/run_scenario.py
```

The script prints stored identifiers. Operators select work in the UI by batch name, rule version, date, and status. Internal identifiers remain available for traceability and change on every new run.

Repeating `run_scenario.py` without reset creates another ingestion, additional matching runs, and additional stored results. Reset first when a clean demonstration is required.

## 5. Reset

Stop the API if it is still connected to `mizan_demo`, then:

```bash
PYTHONPATH=src python3 scripts/demo/reset.py
PYTHONPATH=src python3 scripts/demo/setup.py
```

Restart the API after setup. Reset deletes **only** the `mizan_demo` database.

## 6. Walkthrough

These observations come from an actual run of the demonstration against `mizan_demo`. Counts and dispositions are stable for this dataset. UUIDs are not.

### 6.1 Ingestion and canonicalization

On **Ingestion**, `northstar-week` is listed because the API ingestion root is `data/demo/input`.

After `run_scenario.py`:

- the ingestion run `northstar-demo-week` is **Finalized**
- 18 records are valid and 1 order amount is invalid
- the UI reports 24 validation results because file-level checks are stored with record-level checks
- one technical condition is stored: `amount_invalid` on `orders.csv` field `order_amount` for value `12O.50`
- canonicalization is **Completed**: 18 eligible, 18 successful, 0 failed, 18 canonical records

The invalid order never becomes a canonical record. Source files remain unchanged.

### 6.2 Matching

The first matching run uses rule `northstar-demo-v1` and boundaries Orders to payments and Payments to gateway settlements.

`run_scenario.py` executes matching with `finalize: false`. After execute, and before finalize, the run stays `RUNNING` / **Open**. That open state is inspectable. MIZAN does not auto-finalize, retry, or resume.

After finalize, both stored matching runs are `PARTIALLY_COMPLETED`. The UI labels that status **Completed with limitations** because one unit remains undetermined: the payment whose merchant-order reference is unavailable.

Stored first-run results:

| Measure | Value |
| :--- | :--- |
| Comparison units | 12 |
| Eligible units | 10 |
| Engine-evaluated outcomes | 10 |
| Caller-declared outcomes | 0 |
| Confirmed matches | 6, counted from engine-evaluated `Confirmed Match` only |

Orders to payments:

- `NS-REF-1001` / `100.00` EGP: Confirmed Match
- `NS-REF-1002` / `200.00` EGP: Unmatched / Exception, `no_exact_key_counterpart`
- `NS-REF-1003` / two `300.00` EGP payments: Ambiguous Candidate, `multiple_exact_key_candidates`
- `NS-REF-1004` / order `400.00` EGP vs payment `350.00` EGP: Unmatched / Exception, `amount_outside_tolerance`
- cancelled `NS-REF-1005`: ineligible
- unavailable merchant-order payment: undetermined

Payments to gateway settlements: five Confirmed Matches and one Unmatched extra `80.00` EGP settlement line.

### 6.3 Evidence

Each of the 10 engine-evaluated outcomes has a stored evidence packet. Open a packet from **Results**.

The amount-mismatch packet cites `orders.csv` row 5 (`NS-REF-1004`, `400.00` EGP) and `payments.csv` row 5 (`350.00` EGP, `GW-1004`). It records a contradictory marker: exact decimal comparison failed at the approved `0.00` EGP tolerance.

### 6.4 Financial discrepancy analysis

Financial analysis runs only after finalization. The first run stores four conditions. Amounts are Decimal strings:

| Category | Observed amounts |
| :--- | :--- |
| Amount difference observed | `400.00` EGP, `350.00` EGP, difference `50.00` EGP |
| Ambiguous relationship unresolved | no financial comparison |
| Missing counterpart observed | present amount `200.00` EGP |
| Missing counterpart observed | present amount `80.00` EGP |

The demonstration creates one exception from the amount-difference condition. Assignment, review notes, and closure are not implemented.

### 6.5 Run comparison

The second matching run uses the same snapshot and rule version. Both runs are analyzed before comparison.

The stored comparison is **Completed with Limitations**, comparability **Identical Condition**, and `has_differences` false. Evaluated order-to-payment identities are **Unchanged**. Financial condition comparisons for `NS-REF-1002`, `NS-REF-1003`, and `NS-REF-1004` are **Unchanged**.

Limitations remain visible:

- Period Context Unavailable
- Regrouping Detection Limited
- Unidentifiable Outcome Classification Pending Q-2, which excludes Payments to gateway settlements from evaluated comparison scope

Comparison does not infer a period, regrouping, or a Q-2 classification.

### 6.6 Technical processing and operational status

**Technical processing** lists matching-run stage outcomes and technical conditions. Matching execution does not write those records automatically, so the collection is empty after this scenario. The ingestion technical condition is inspected on **Ingestion**.

**Overview** shows API liveness, readiness, database health, and open-run counts from `GET /system/operational-status`. After the scenario, open matching and ingestion counts are 0. An interrupted or unfinished run remains non-terminal until an operator inspects it. MIZAN does not automatically retry or resume that run.

## 7. Screenshots

These screenshots were captured from the live local UI against `mizan_demo`. They are not mockups.

| Screen | File |
| :--- | :--- |
| Overview | [screenshots/01-overview.png](./screenshots/01-overview.png) |
| Ingestion | [screenshots/02-ingestion.png](./screenshots/02-ingestion.png) |
| Results summary | [screenshots/03-results.png](./screenshots/03-results.png) |
| Financial conditions | [screenshots/04-financial-conditions.png](./screenshots/04-financial-conditions.png) |
| Evidence packet | [screenshots/05-evidence-packet.png](./screenshots/05-evidence-packet.png) |
| Exceptions | [screenshots/06-exceptions.png](./screenshots/06-exceptions.png) |
| Run comparison | [screenshots/07-comparison.png](./screenshots/07-comparison.png) |
| Technical processing | [screenshots/08-technical.png](./screenshots/08-technical.png) |

## 8. Operator CLI

Install the package, then use the same application layer as the API:

```bash
python -m pip install -e ".[dev]"
mizan --help
mizan health
mizan ingest data/demo/input/northstar-week --snapshot-reference northstar-demo-week
mizan canonicalize --ingestion-run-id <ingestion-run-id>
mizan matching start --snapshot-id <snapshot-id> --ingestion-run-id <ingestion-run-id> --canonicalization-run-id <canonicalization-run-id> --rule-version-id <rule-version-id>
mizan matching execute <matching-run-id> --no-finalize
mizan matching show <matching-run-id>
mizan matching finalize <matching-run-id>
mizan evidence list <matching-run-id>
mizan analyze <matching-run-id>
mizan exceptions list --matching-run-id <matching-run-id>
mizan compare request --baseline-run-id <first-run-id> --target-run-id <second-run-id>
```

Default output is human-readable. Confirmed matches count engine-evaluated outcomes only. Bank matching remains deferred.

## 9. Product film

The rendered demonstration film is [`demo/video/mizan-demo.mp4`](../../demo/video/mizan-demo.mp4). Production notes are in [video-production.md](./video-production.md).

## 10. What remains outside the supported scope

- Gateway Settlements to Bank Transactions matching
- authentication and authorization
- file upload
- exception assignment and closure
- automatic retry, resume, or crash detection
- idempotency keys for creating a new matching or ingestion run
- production hosting, backup retention, RTO, and RPO

Reliability details and remaining owner decisions are in [phase-8.20-closure-2027-01-01.md](../05-implementation/phase-8.20-closure-2027-01-01.md).
