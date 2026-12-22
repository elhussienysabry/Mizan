# MIZAN — Financial Reconciliation & Investigation Engine

MIZAN is a financial reconciliation and investigation engine. It reads synthetic source
exports for a fictional Egyptian e-commerce company, **Northstar Commerce**, and traces one
workflow:

**Orders → Payments → Gateway Settlements → Bank Transactions**

The project matches records conservatively, keeps every run traceable, and leaves source
data unchanged. It never makes automatic financial adjustments, refunds, or journal entries.

**Status: initial foundation.** The design documentation is complete for most areas. No
business logic, database table, API endpoint, CLI command, dataset, or test evidence exists yet.

## Architecture

MIZAN is a **Modular Monolith**. Code is organized in layers, and each layer has one job:

| Layer | Responsibility | Must not depend on |
| :--- | :--- | :--- |
| `src/mizan/domain/` | Entities, value objects, enums, exceptions, and domain services. Pure Python. | FastAPI, Typer, PostgreSQL, Polars |
| `src/mizan/application/` | Commands, queries, use cases, and ports that coordinate domain behavior. | FastAPI, Typer, PostgreSQL, Polars |
| `src/mizan/infrastructure/` | Database, ingestion, processing, persistence, and logging adapters. | — |
| `src/mizan/interfaces/` | Entry points: `api/` for FastAPI and `cli/` for Typer. No business logic. | — |
| `src/mizan/shared/` | Configuration, constants, and small utilities. | — |

Dependency direction: `interfaces` → `application` → `domain`. Infrastructure implements the
ports that `application` defines.

### Note on the layout

The target structure also named a `modules/` tree with one folder per feature (ingestion,
matching, reconciliation, and so on). That tree would hold the same responsibilities as
`domain/`, `application/`, and `infrastructure/`, so it is not created here. Duplicating a
layered tree is the ambiguity the design rules forbid. When a feature is implemented, its code
goes into the layer that owns it, for example `infrastructure/ingestion/` for readers and
`application/use_cases/` for the coordinating use case. A feature folder can be added later if
a real need appears.

## Technologies

Python 3.11 or newer, PostgreSQL, Polars, FastAPI, Typer, Pytest, Hypothesis, and Docker for
local development. This list follows the intended stack in `PD-13`.

`ADR-006` (PostgreSQL persistence) and `ADR-007` (Python and Polars) are still **Proposed**.
The configuration uses them as the intended direction. It adds no ORM, no schema, and no
driver, because that choice belongs to the persistence design.

## Local environment

Prerequisites: Python 3.11+, Docker, and Docker Compose.

```bash
# 1. Create local settings from the example. The values are placeholders.
cp .env.example .env

# 2. Install the package and the development tools in a virtual environment.
make install

# 3. Start PostgreSQL.
make up

# 4. Run the checks.
make lint
make test
```

Useful commands: `make help`, `make down`, `make logs`, and `make psql`.

The application container is optional and does not start by default. Use
`docker compose --profile app up` only when you need it.

## Documentation

The approved documentation is the source of truth and stays unchanged:

- [`docs/DOCUMENTATION_INDEX.md`](docs/DOCUMENTATION_INDEX.md) — navigation and per-folder status.
- [`docs/DOCUMENTATION_GOVERNANCE.md`](docs/DOCUMENTATION_GOVERNANCE.md) — approval and status rules.
- [`docs/DOCUMENTATION_STATUS_SNAPSHOT.md`](docs/DOCUMENTATION_STATUS_SNAPSHOT.md) — current status and readiness.
- [`docs/10-delivery/implementation-readiness-assessment.md`](docs/10-delivery/implementation-readiness-assessment.md) — readiness rating and entry criteria.

Implementation is not authorized. The Project Owner must record the start authorization first.
