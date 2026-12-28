"""Local benchmark harness for the ingestion and canonicalization pipeline.

The harness measures synthetic generation, ingestion, and canonicalization for
declared dataset sizes on one host and one isolated database. A result is
descriptive only. It creates no target, service level, or capacity claim.

It never touches the developer database or the integration-test database. The
benchmark database name must end with ``_benchmark``.

Usage:
    python scripts/development/benchmark_processing.py --sizes 100 1000
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import platform
import tempfile
import time
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any

import psycopg
import sqlalchemy
from alembic import command
from alembic.config import Config
from sqlalchemy import text
from sqlalchemy.engine import Engine, make_url
from sqlalchemy.orm import Session, sessionmaker

from mizan.application.use_cases import (
    CanonicalizeIngestionRunRequest,
    CanonicalizeIngestionRunUseCase,
    IngestDirectoryRequest,
    IngestDirectoryUseCase,
)
from mizan.infrastructure.database.engine import build_session_factory, create_engine_from_settings
from mizan.infrastructure.database.settings import DatabaseSettings
from mizan.infrastructure.synthetic import (
    GENERATOR_VERSION,
    GenerationConfig,
    build_dataset,
    write_dataset,
)

PROJECT_ROOT = Path(__file__).resolve().parents[2]
ALEMBIC_INI = PROJECT_ROOT / "alembic.ini"
BENCHMARK_SUFFIX = "_benchmark"
DEFAULT_SIZES = (100, 1000, 5000)
DEFAULT_SCENARIO = "normal"
DEFAULT_SEED = 42
# The approved generator accepts at most 500 orders per generation run. Larger
# benchmark datasets are composed from independent declared generations, each
# with its own seed. No source row is altered and no expected answer is used.
GENERATOR_MAX_ORDERS = 500

TRUNCATE_TABLES = (
    "canonical_bank_transaction",
    "canonical_settlement_line",
    "canonical_settlement_batch",
    "canonical_payment_event",
    "canonical_order",
    "transformation_outcome",
    "canonical_record",
    "canonicalization_run",
    "mapping_configuration_version",
    "technical_condition",
    "validation_result",
    "raw_source_record",
    "source_file",
    "processing_run",
    "rule_configuration_version",
    "input_snapshot",
)


def _benchmark_settings() -> DatabaseSettings:
    override = os.environ.get("MIZAN_BENCHMARK_DATABASE_URL", "").strip()
    if override:
        url = make_url(override)
        settings = DatabaseSettings(
            host=url.host or "localhost",
            port=url.port or 5432,
            database=url.database or "",
            user=url.username or "",
            password=url.password or "",
            connect_timeout=5,
            drivername="postgresql+psycopg",
        )
    else:
        settings = DatabaseSettings.from_env().with_database(
            f"{DatabaseSettings.from_env().database}{BENCHMARK_SUFFIX}"
        )
    if not settings.database.endswith(BENCHMARK_SUFFIX):
        raise SystemExit(
            "refusing to run: the benchmark database name must end with "
            f"{BENCHMARK_SUFFIX!r}, got {settings.database!r}"
        )
    return settings


def _ensure_database(settings: DatabaseSettings) -> None:
    with psycopg.connect(
        host=settings.host,
        port=settings.port,
        dbname="postgres",
        user=settings.user,
        password=settings.password,
        connect_timeout=settings.connect_timeout,
        autocommit=True,
    ) as connection:
        exists = connection.execute(
            "SELECT 1 FROM pg_database WHERE datname = %s", (settings.database,)
        ).fetchone()
        if not exists:
            connection.execute(f'CREATE DATABASE "{settings.database}"')


def _migrate(settings: DatabaseSettings) -> None:
    config = Config(str(ALEMBIC_INI))
    config.attributes["database_url"] = settings.sqlalchemy_url()
    command.upgrade(config, "head")


def _truncate(engine: Engine) -> None:
    with engine.begin() as connection:
        connection.execute(
            text(f"TRUNCATE TABLE {', '.join(TRUNCATE_TABLES)} RESTART IDENTITY CASCADE")
        )


def _host_context(settings: DatabaseSettings, engine: Engine) -> dict[str, Any]:
    with engine.connect() as connection:
        server_version = connection.execute(text("SHOW server_version")).scalar_one()
        cpu_count = os.cpu_count()
    total_memory = None
    try:
        total_memory = os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES")
    except (AttributeError, ValueError):
        total_memory = None
    return {
        "hostname": platform.node(),
        "platform": platform.platform(),
        "python_version": platform.python_version(),
        "sqlalchemy_version": sqlalchemy.__version__,
        "cpu_count": cpu_count,
        "memory_bytes": total_memory,
        "postgres_server_version": server_version,
        "database": settings.database,
        "database_host": settings.host,
        "database_port": settings.port,
        "cache_state": "Unknown / Uncontrolled",
        "store_history_state": "empty per size (tables truncated before the run)",
        "warm_up": "none",
        "repetitions": 1,
        "concurrent_host_load": "not established; results are single observations",
    }


def _count_rows(engine: Engine) -> dict[str, int]:
    with engine.connect() as connection:
        return {
            "raw_source_records": connection.execute(
                text("SELECT count(*) FROM raw_source_record")
            ).scalar_one(),
            "validation_results": connection.execute(
                text("SELECT count(*) FROM validation_result")
            ).scalar_one(),
            "transformation_outcomes": connection.execute(
                text("SELECT count(*) FROM transformation_outcome")
            ).scalar_one(),
            "canonical_records": connection.execute(
                text("SELECT count(*) FROM canonical_record")
            ).scalar_one(),
        }


def _generate_dataset(
    *,
    order_count: int,
    scenario: str,
    seed: int,
    work_directory: Path,
) -> dict[str, object]:
    """Generate one declared dataset, composing chunks when the size needs it."""
    raw_directory = work_directory / "raw"
    raw_directory.mkdir(parents=True, exist_ok=True)
    remaining = order_count
    chunk_index = 0
    chunk_sizes: list[int] = []
    while remaining > 0:
        chunk_count = min(remaining, GENERATOR_MAX_ORDERS)
        chunk_directory = work_directory / "chunks" / f"chunk-{chunk_index:03d}"
        dataset = build_dataset(
            GenerationConfig(
                scenario=scenario,
                seed=seed + chunk_index,
                order_count=chunk_count,
                start_date=date(2026, 1, 5),
            )
        )
        written = write_dataset(dataset, chunk_directory)
        for raw_file in written.raw_files:
            target_file = raw_directory / raw_file.name
            with raw_file.open("r", encoding="utf-8", newline="") as source:
                rows = list(csv.reader(source))
            mode = "a" if target_file.exists() else "w"
            with target_file.open(mode, encoding="utf-8", newline="") as target:
                writer = csv.writer(target, lineterminator="\n")
                writer.writerows(rows if mode == "w" else rows[1:])
        chunk_sizes.append(chunk_count)
        chunk_index += 1
        remaining -= chunk_count
    return {"generations": chunk_index, "orders_per_generation": chunk_sizes[:3]}


def _run_size(
    engine: Engine,
    session_factory: sessionmaker[Session],
    *,
    order_count: int,
    scenario: str,
    seed: int,
    work_directory: Path,
) -> dict[str, Any]:
    _truncate(engine)
    directory = work_directory / f"orders-{order_count}"

    started = time.perf_counter()
    generation_plan = _generate_dataset(
        order_count=order_count,
        scenario=scenario,
        seed=seed,
        work_directory=directory,
    )
    generation_seconds = time.perf_counter() - started

    started = time.perf_counter()
    ingestion = IngestDirectoryUseCase(
        session_factory=session_factory,
        clock=lambda: datetime.now(UTC),
    ).execute(
        IngestDirectoryRequest(
            source_directory=directory / "raw",
            snapshot_reference=f"benchmark-{order_count}",
        )
    )
    ingestion_seconds = time.perf_counter() - started

    started = time.perf_counter()
    canonicalization = CanonicalizeIngestionRunUseCase(
        session_factory=session_factory,
        clock=lambda: datetime.now(UTC),
    ).execute(
        CanonicalizeIngestionRunRequest(ingestion_run_id=ingestion.run_id),
    )
    canonicalization_seconds = time.perf_counter() - started

    counts = _count_rows(engine)
    processed_seconds = ingestion_seconds + canonicalization_seconds
    return {
        "order_count": order_count,
        "scenario": scenario,
        "seed": seed,
        "generation_plan": generation_plan,
        "synthetic_generation_seconds": round(generation_seconds, 4),
        "ingestion_seconds": round(ingestion_seconds, 4),
        "canonicalization_seconds": round(canonicalization_seconds, 4),
        "ingestion_and_canonicalization_seconds": round(processed_seconds, 4),
        "raw_records_throughput_per_second": round(
            counts["raw_source_records"] / processed_seconds, 2
        ),
        "canonical_records_per_second": round(counts["canonical_records"] / processed_seconds, 2),
        "validation_outcomes": {
            "valid": ingestion.valid_records,
            "invalid": ingestion.invalid_records,
            "rejected": ingestion.rejected_records,
            "released": ingestion.released_records,
        },
        "canonicalization_status": canonicalization.run_status,
        "canonicalization_counts": {
            "eligible": canonicalization.eligible_records,
            "successful": canonicalization.successful_records,
            "failed": canonicalization.failed_records,
            "canonical_records": canonicalization.canonical_records,
        },
        "persisted_row_counts": counts,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sizes", type=int, nargs="+", default=list(DEFAULT_SIZES))
    parser.add_argument("--scenario", default=DEFAULT_SCENARIO)
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    parser.add_argument("--output", type=Path, default=None)
    args = parser.parse_args()

    settings = _benchmark_settings()
    _ensure_database(settings)
    _migrate(settings)
    engine = create_engine_from_settings(settings)
    try:
        session_factory = build_session_factory(engine)
        results = {
            "benchmark": "MIZAN processing baseline",
            "status": "Observed",
            "statement": (
                "Descriptive single observations on one local host. No performance "
                "target, service level, or capacity claim is made."
            ),
            "context": _host_context(settings, engine),
            "dataset": {
                "synthetic": True,
                "scenario": args.scenario,
                "seed": args.seed,
                "generator_version": GENERATOR_VERSION,
                "currency": "EGP",
            },
            "sizes": [],
        }
        with tempfile.TemporaryDirectory(prefix="mizan-benchmark-") as temporary:
            work_directory = Path(temporary)
            for order_count in args.sizes:
                print(f"running size {order_count} ...", flush=True)
                results["sizes"].append(
                    _run_size(
                        engine,
                        session_factory,
                        order_count=order_count,
                        scenario=args.scenario,
                        seed=args.seed,
                        work_directory=work_directory,
                    )
                )
    finally:
        engine.dispose()

    payload = json.dumps(results, indent=2)
    print(payload)
    if args.output is not None:
        args.output.write_text(payload + "\n", encoding="utf-8")
        print(f"written: {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
