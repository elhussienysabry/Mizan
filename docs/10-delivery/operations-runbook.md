# MIZAN — Operations Runbook

## 1. Purpose

This document gives an operator the local procedures needed to start, check, migrate, back up, restore, and diagnose MIZAN. It records only capabilities that the current implementation provides.

## 2. Scope

**In Scope:**

- Local startup and configuration.
- Database health, migrations, backup, and isolated restore.
- CLI diagnostics for ingestion and canonicalization.
- Troubleshooting of configuration, connectivity, and interrupted runs.

**Out of Scope:**

- A production deployment platform, Kubernetes, or cloud topology.
- Availability targets, RTO, RPO, retention, or on-call ownership.
- Authentication, authorization, or a public API.
- Point-in-time recovery, replication, or automated backup scheduling.
- Changing matching, financial, or comparison semantics.

## 3. Status

| Attribute | Value |
| :--- | :--- |
| **Document Title** | MIZAN — Operations Runbook |
| **Document Path** | `docs/10-delivery/operations-runbook.md` |
| **Document Status** | `Draft / Pending Review` |
| **Approval State** | Pending Review |
| **Project Phase** | Implementation and verification |
| **Last Updated** | `2026-12-31` |
| **Authoring Role** | Documentation / Coding Agent (Draft) |
| **Approval Authority** | Project Owner (Pending Review) |

This document is not approved. It does not authorize production operation.

## 4. Context

`[Verified Fact]` MIZAN is a Local Developer Tool (`ADR-002`). It uses PostgreSQL, Alembic, and a Typer CLI. Docker Compose starts a local PostgreSQL 16 instance bound to `127.0.0.1`. No production platform is defined.

`[Verified Fact]` Integration tests use `<POSTGRES_DB>_test` or `MIZAN_TEST_DATABASE_URL`. They must not point at the configured development database.

## 5. Main Content

### 5.1 Configuration and secrets

1. Copy `.env.example` to `.env`.
2. Set local PostgreSQL values. Do not commit `.env`.
3. Supply either the `POSTGRES_*` variables or a complete `DATABASE_URL` that includes a password.
4. Keep `MIZAN_DB_CONNECT_TIMEOUT` as a positive integer. The default is 5 seconds.
5. Missing host, port, database, user, or password fails closed. The process does not invent a default password.

The password is excluded from `DatabaseSettings` `repr` and from the health-check result. CLI errors and logs redact secrets from process environment variables and from the local `.env` file, including URL passwords.

`.env.example` contains local placeholder credentials only. Those values are not production secrets.

### 5.2 Startup

```bash
cp .env.example .env
make install
make up
make migrate
make health
```

`make health` runs `mizan db-health`. The command executes `SELECT 1` and prints a credential-free target such as `localhost:5433/mizan`. A non-zero exit means the database is not reachable or configuration is invalid.

Apply migrations with `python -m alembic upgrade head` before ingestion. Alembic reads the URL from centralized settings and uses the configured connect timeout.

### 5.3 Local workflows

The CLI currently exposes:

| Command | Purpose |
| :--- | :--- |
| `mizan ingest DIRECTORY` | Read-only ingestion, validation, and persistence of one source directory. |
| `mizan canonicalize --ingestion-run-id UUID` | Canonicalize one finalized ingestion run. Partial success is preserved. |
| `mizan db-health` | Check database reachability. |
| `mizan db-backup --output PATH` | Write a custom-format logical dump. |
| `mizan db-restore --dump PATH --target-database NAME` | Restore into an empty database. |

Matching, discrepancy, exception, comparison, and technical-processing workflows are implemented as application use cases and verified by tests. They are not currently CLI commands.

Ingestion reports file and record counts, technical issues, and whether the run finalized. Canonicalization reports successful records, transformation failures, and whether the run finalized. A finalized run with invalid records is a completed technical outcome, not a silent success.

There is no automatic retry. Re-running a command is an operator action and creates a new run identity where the approved design requires one.

### 5.4 Database operations

- Connection pooling uses SQLAlchemy defaults with `pool_pre_ping=True`.
- Each repository write uses `session_scope`: commit on success, rollback on error, always close.
- The process-wide engine is disposed when a default CLI workflow finishes.
- Existing migrations are append-only history. Do not rewrite them.
- Runtime database grants described in the physical design are not implemented. The local role is the Compose user.

Do not run destructive experiments against the configured development database.

### 5.5 Backup

Prerequisites: `pg_dump`, `pg_restore`, and `psql` on `PATH`, and a reachable configured database.

```bash
mizan db-backup --output backups/mizan.dump
```

The command writes a custom-format dump with `--no-owner --no-acl`, then verifies that `pg_restore --list` can read it. Dump files are gitignored. Store dumps outside the repository if they must be retained.

This is a logical dump of the current database. It is not continuous archiving and not point-in-time recovery.

### 5.6 Restore

Restore into a new empty database. Do not restore into the configured development database unless the Project Owner has explicitly authorized that action.

```bash
mizan db-restore --dump backups/mizan.dump --target-database mizan_restore
```

The restore command:

1. Refuses the configured application database resolved from settings unless `--allow-configured-database` is passed. Settings prefer `DATABASE_URL` when it is complete, otherwise `POSTGRES_DB`.
2. Refuses reserved database names `postgres`, `template0`, and `template1`.
3. Creates the target database when it is missing.
4. Refuses a target that already contains user tables.
5. Restores with `--exit-on-error`, and skips `SET transaction_timeout` so a newer client can restore into PostgreSQL 16.

If a restore fails after it has started, drop the isolated target database before retrying. Do not retry into a partially restored target.

After restore, point a verification process at the isolated database and confirm `alembic_version` and expected tables. Do not switch the development `.env` to the restored database as part of the verification.

`--allow-configured-database` is an explicit operator authorization. It still refuses a non-empty target.

### 5.7 Troubleshooting

| Symptom | Check | What it means |
| :--- | :--- | :--- |
| `Missing database configuration` | `.env` and required variables | Startup failed closed. Set the missing value. |
| `DATABASE_URL must include a database password` | URL contents | Empty-password URLs are rejected. |
| `db-health` exits 1 | PostgreSQL process, host, port, credentials | Database is unreachable. The message does not include the password. |
| Alembic cannot connect | Same settings as the application | Migrations use the same configuration source. |
| Ingestion exits 2 | Source directory and input validation | The run did not start. |
| Ingestion or canonicalization exits 1 | Stage name in the error line | Processing stopped at that stage. Successful earlier records remain persisted according to the stage design. |
| Canonicalization reports `PARTIALLY_COMPLETED` | Successful and failed record counts | Partial success is the approved outcome. Do not discard successful records. |
| Restore refused | Target name and emptiness | The command protects the configured development database and non-empty targets. |
| `pg_dump`, `pg_restore`, or `psql` missing | Client tools on `PATH` | Backup and restore cannot run. |

Use run identifiers printed by the CLI to locate persisted technical conditions and stage outcomes. Do not copy source financial rows into logs.

A matching or canonicalization run that stops before finalization remains non-terminal. Inspect `GET /matching-runs/{id}` or `GET /system/operational-status`. MIZAN does not automatically retry or resume that run. Interrupted-run recovery semantics remain an owner decision. The isolated demonstration database is documented in [docs/demo/README.md](../demo/README.md).

### 5.8 Release checklist

1. Working tree contains only intended changes.
2. `ruff check src tests` and `ruff format --check src tests` pass.
3. Alembic upgrade reaches the current head on an isolated database.
4. Full pytest suite passes against the isolated test database.
5. `mizan db-health` succeeds against the intended database.
6. A dump of an isolated database can be listed by `pg_restore --list`.
7. Restore verification uses a separate empty database.
8. No secret, dump, or `.env` file is committed.
9. Documentation describes implemented behavior only.

### 5.9 Shutdown

Stop local PostgreSQL with `make down`. This does not delete the named volume `mizan_pgdata`. Removing that volume is destructive and is not part of normal shutdown.

The CLI is a short-lived process. It disposes the process-wide engine after default ingest and canonicalize commands.

## 6. Assumptions and Open Questions

| Item | Status |
| :--- | :--- |
| Production deployment platform | Unresolved. This runbook covers local operation only. |
| Backup retention and schedule | Unresolved. No retention period is defined. |
| RTO / RPO | Unresolved. No recovery target is defined. |
| Runtime database roles and grants | Documented as policy; not implemented. |
| CLI coverage of matching and later stages | Not implemented. Use cases and tests exist. |
| Secret rotation and an OS credential store | Open in the security design. |

## 7. References

- [production-readiness-assessment.md](./production-readiness-assessment.md)
- [reliability-and-recovery-design.md](../07-reliability-security/reliability-and-recovery-design.md)
- [security-design.md](../07-reliability-security/security-design.md)
- [physical-database-design.md](../06-technical-design/physical-database-design.md)
- [error-handling-and-idempotency-design.md](../06-technical-design/error-handling-and-idempotency-design.md)

## 8. Change History

| Date | Status | Author | Summary |
| :--- | :--- | :--- | :--- |
| `2026-12-31` | `Draft / Pending Review` | Documentation / Coding Agent | Initial operations runbook for local startup, health, backup, isolated restore, and troubleshooting. No production platform, retention policy, or recovery target is defined. |
| `2026-12-31` | `Draft / Pending Review` | Documentation / Coding Agent | Review corrections: redact `.env` secrets, refuse reserved restore targets, and record cleanup after a failed isolated restore. |
| `2026-12-31` | `Draft / Pending Review` | Documentation / Coding Agent | Restore now skips `SET transaction_timeout` so dumps from a newer client can be restored into PostgreSQL 16. |
| `2027-01-01` | `Draft / Pending Review` | Documentation / Coding Agent | Added open-run inspection guidance and a pointer to the isolated demonstration database. No retry, resume, retention, RTO, or RPO policy was added. |
