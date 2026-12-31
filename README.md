# MIZAN — Financial Reconciliation & Investigation Engine

> **Local Developer Tool.** MIZAN implements ingestion, canonicalization, matching,
> discrepancy analysis, exception management, run comparison, and technical processing
> against PostgreSQL. A local Application API adapter and a local Web UI are available
> for Finance Operations workflows. There is no public API, no implemented authentication,
> and no approved production deployment platform. The Northstar Commerce scenario below
> is fictional and illustrative.
>
> **Portfolio overview:** [elhussieny.site/projects/mizan](https://elhussieny.site/projects/mizan)

MIZAN is a financial reconciliation and investigation engine. It reads synthetic source
exports for a fictional Egyptian e-commerce company, **Northstar Commerce**, and traces one
workflow:

**Orders → Payments → Gateway Settlements → Bank Transactions**

The project matches records conservatively, keeps every run traceable, and leaves source
data unchanged. It never makes automatic financial adjustments, refunds, or journal entries.

**Status: implemented local workflows, not a production service.** Operators use the
Typer CLI, the local Application API, the local Web UI, and PostgreSQL. The API binds
to loopback by default, has no authentication, and does not resolve `OQ-006`. Backup
retention, availability targets, and a production platform remain owner decisions.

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
local development. This list follows the intended stack in `PD-13`. The local Web UI uses
React, TypeScript, and Vite.

`ADR-006` (PostgreSQL persistence) and `ADR-007` (Python and Polars) are **Accepted**.
SQLAlchemy 2.x, Psycopg 3, and Alembic implement the database foundation.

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

Useful commands: `make help`, `make down`, `make logs`, `make psql`, `make migrate`,
`make health`, and `make backup`.

The application container is optional and does not start by default. Use
`docker compose --profile app up` only when you need it.

## Database foundation

PostgreSQL runs in Docker, SQLAlchemy 2.x talks to it through the Psycopg 3 driver, and
Alembic manages the schema version. Apply migrations before running workflows.

| Layer | File |
| :--- | :--- |
| Settings | `src/mizan/infrastructure/database/settings.py` |
| Engine and session factory | `src/mizan/infrastructure/database/engine.py` |
| Declarative base | `src/mizan/infrastructure/database/base.py` |
| Health check | `src/mizan/infrastructure/database/health.py` |
| Migrations | `src/mizan/infrastructure/database/migrations/` and `alembic.ini` |

Database commands:

```bash
docker compose up -d postgres      # start PostgreSQL
python -m alembic current          # show the applied revision
python -m alembic upgrade head     # apply pending migrations
python -m mizan.interfaces.cli.main db-health
python -m mizan.interfaces.cli.main health
python -m mizan.interfaces.cli.main ingest DIRECTORY
python -m mizan.interfaces.cli.main canonicalize --ingestion-run-id UUID
python -m mizan.interfaces.cli.main matching --help
python -m mizan.interfaces.cli.main demo --help
mizan-api                          # local Application API on 127.0.0.1:8000
pytest -m integration              # run database integration tests
```

The local API requires `MIZAN_API_INGESTION_ROOT` before it can ingest a directory.
See [`docs/05-implementation/phase-8.17-application-api.md`](docs/05-implementation/phase-8.17-application-api.md).

## Web UI

The local Web UI talks only to the Application API. It does not access PostgreSQL. Finance Operators select stored runs, rules, and ingestion sources by name, date, and status. Internal identifiers stay optional. Overview and Analytics use real API reads. There is no dashboard aggregate endpoint, so the UI documents that gap instead of inventing totals. The interface uses the portfolio-inspired chalkboard design, a shared motion system, searchable selectors, and interactive charts over those same API reads. Phase 8.18 is closed with documented limitations: authentication is not implemented, the API remains local-only, analytics stay limited by available API data, and this is not a production service.

```bash
# Start the API first, then:
cd frontend
cp .env.example .env
npm install
npm run dev
```

Open `http://127.0.0.1:5173`. Leave `VITE_API_BASE_URL` empty to use the Vite proxy.
See [`docs/05-implementation/phase-8.18-web-ui.md`](docs/05-implementation/phase-8.18-web-ui.md), [`docs/05-implementation/phase-8.18-closure-2027-01-01.md`](docs/05-implementation/phase-8.18-closure-2027-01-01.md), and [`docs/05-implementation/phase-8.19-closure-2027-01-01.md`](docs/05-implementation/phase-8.19-closure-2027-01-01.md). Phase 8.19 completes the local API and UI workflows, including stored evidence-packet and comparison-context reads. Authentication is still not implemented.

To run the isolated synthetic demonstration, follow [`docs/demo/README.md`](docs/demo/README.md). The rendered product film is [`demo/video/mizan-demo.mp4`](demo/video/mizan-demo.mp4). Phase 8.20 records open-run visibility, the operator CLI, and local reliability limits in [`docs/05-implementation/phase-8.20-closure-2027-01-01.md`](docs/05-implementation/phase-8.20-closure-2027-01-01.md).

Settings come from environment variables. The code reads `.env` at the repository root when it
exists, and the real environment wins. The local development password is a placeholder for this
machine only. Never commit a real credential and never use the local values in production.

Integration tests use a separate database named `<POSTGRES_DB>_test` on the same server. They
create it when it is missing. They never point at the developer database.

## Documentation

The approved documentation is the source of truth. Operational procedures added in
Phase 8.14 are draft until the Project Owner reviews them:

- [`docs/DOCUMENTATION_INDEX.md`](docs/DOCUMENTATION_INDEX.md) — navigation and per-folder status.
- [`docs/DOCUMENTATION_GOVERNANCE.md`](docs/DOCUMENTATION_GOVERNANCE.md) — approval and status rules.
- [`docs/DOCUMENTATION_STATUS_SNAPSHOT.md`](docs/DOCUMENTATION_STATUS_SNAPSHOT.md) — current status and readiness.
- [`docs/10-delivery/implementation-readiness-assessment.md`](docs/10-delivery/implementation-readiness-assessment.md) — readiness rating and entry criteria.
- [`docs/10-delivery/operations-runbook.md`](docs/10-delivery/operations-runbook.md) — local startup, backup, restore, and troubleshooting.
- [`docs/10-delivery/production-readiness-assessment.md`](docs/10-delivery/production-readiness-assessment.md) — Phase 8.14 operational assessment.
- [`docs/05-implementation/phase-8.17-application-api.md`](docs/05-implementation/phase-8.17-application-api.md) — Phase 8.17 local Application API record.
- [`docs/05-implementation/phase-8.18-web-ui.md`](docs/05-implementation/phase-8.18-web-ui.md) — Phase 8.18 local Web UI record.
- [`docs/05-implementation/phase-8.18-closure-2027-01-01.md`](docs/05-implementation/phase-8.18-closure-2027-01-01.md) — Phase 8.18 closure record.
- [`docs/05-implementation/phase-8.19-closure-2027-01-01.md`](docs/05-implementation/phase-8.19-closure-2027-01-01.md) — Phase 8.19 application completion closure record.
- [`docs/05-implementation/phase-8.20-closure-2027-01-01.md`](docs/05-implementation/phase-8.20-closure-2027-01-01.md) — Phase 8.20 operational reliability closure record.
- [`docs/demo/README.md`](docs/demo/README.md) — reproducible synthetic Northstar demonstration.
- [`docs/demo/video-production.md`](docs/demo/video-production.md) — product-film reproduction and delivery notes.
