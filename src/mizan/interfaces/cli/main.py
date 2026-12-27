"""Typer command-line interface for local MIZAN workflows."""

from __future__ import annotations

import uuid
from collections.abc import Callable
from pathlib import Path
from typing import Annotated

import typer
from sqlalchemy.orm import Session, sessionmaker

from mizan.application.use_cases import (
    IngestDirectoryRequest,
    IngestDirectoryUseCase,
    IngestionExecutionError,
    IngestionExecutionResult,
)
from mizan.infrastructure.database.engine import get_session_factory

SessionFactoryProvider = Callable[[], sessionmaker[Session]]


def _print_result(result: IngestionExecutionResult) -> None:
    typer.echo("Ingestion run finalized" if result.finalized else "Ingestion run not finalized")
    typer.echo(f"  Source directory: {result.source_directory}")
    typer.echo(f"  Snapshot ID: {result.snapshot_id}")
    typer.echo(f"  Snapshot created: {'yes' if result.snapshot_created else 'no'}")
    typer.echo(f"  Run ID: {result.run_id}")
    typer.echo(f"  Rule version ID: {result.rule_version_id}")
    typer.echo(f"  Finalization status: {result.run_status}")
    typer.echo(
        f"  Files: {result.files_discovered} discovered "
        f"(passed: {result.files_passed}, failed: {result.files_failed}, "
        f"recognized: {result.recognized_files}, unsupported: {result.unsupported_files})"
    )
    typer.echo(
        f"  Records: {result.raw_records_preserved} preserved "
        f"(valid: {result.valid_records}, invalid: {result.invalid_records}, "
        f"rejected: {result.rejected_records})"
    )
    typer.echo(f"  Technical issues: {result.technical_issue_count}")
    typer.echo(f"  Observations: {result.observation_count}")
    if result.has_invalid_records:
        typer.echo(
            "Validation outcome: run finalized with invalid/rejected records; "
            "technical findings were preserved."
        )
    else:
        typer.echo(
            "Validation outcome: all files passed and all preserved records were valid."
        )


def build_app(*, session_factory_provider: SessionFactoryProvider | None = None) -> typer.Typer:
    """Build the CLI app, optionally injecting a session factory provider for tests."""
    app = typer.Typer(
        name="mizan",
        no_args_is_help=True,
        help="MIZAN local technical workflows.",
    )

    @app.callback()
    def _root() -> None:
        """MIZAN local technical workflows."""

    @app.command("ingest")
    def ingest(
        source_directory: Annotated[
            Path,
            typer.Argument(
                metavar="DIRECTORY",
                exists=True,
                file_okay=False,
                dir_okay=True,
                readable=True,
                help="Directory containing the supplied source CSV files.",
            ),
        ],
        snapshot_reference: Annotated[
            str | None,
            typer.Option(
                "--snapshot-reference",
                help="Explicit supplied snapshot reference for a new snapshot.",
            ),
        ] = None,
        period: Annotated[
            str | None,
            typer.Option(
                "--period",
                help="Supplied declared period context for a new snapshot.",
            ),
        ] = None,
        snapshot_id: Annotated[
            uuid.UUID | None,
            typer.Option(
                "--snapshot-id",
                help="Existing snapshot to reprocess as an intentional new run.",
            ),
        ] = None,
        rule_version_id: Annotated[
            uuid.UUID | None,
            typer.Option(
                "--rule-version-id",
                help="Existing immutable configuration version to select.",
            ),
        ] = None,
    ) -> None:
        """Ingest, validate, and persist one supplied source directory."""
        try:
            factory = (
                session_factory_provider()
                if session_factory_provider is not None
                else get_session_factory()
            )
            use_case = IngestDirectoryUseCase(session_factory=factory)
            request = IngestDirectoryRequest(
                source_directory=source_directory,
                snapshot_reference=snapshot_reference,
                period_context={"declared_period": period} if period is not None else None,
                snapshot_id=snapshot_id,
                rule_version_id=rule_version_id,
            )
            result = use_case.execute(request)
        except IngestionExecutionError as exc:
            typer.echo(f"Ingestion failed [{exc.stage}]: {exc}", err=True)
            raise typer.Exit(code=2 if exc.stage == "input_validation" else 1) from exc
        except Exception as exc:
            typer.echo(f"Ingestion failed: {exc}", err=True)
            raise typer.Exit(code=1) from exc
        _print_result(result)

    return app


app = build_app()


def main() -> None:
    """Console script entry point."""
    app()


if __name__ == "__main__":
    main()
