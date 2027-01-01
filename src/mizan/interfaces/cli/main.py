"""Typer command-line interface for local MIZAN workflows."""

from __future__ import annotations

import uuid
from collections.abc import Callable
from pathlib import Path
from typing import Annotated

import typer
from sqlalchemy.orm import Session, sessionmaker

from mizan.application.use_cases import (
    CanonicalizationExecutionError,
    CanonicalizationExecutionResult,
    CanonicalizeIngestionRunRequest,
    CanonicalizeIngestionRunUseCase,
    IngestDirectoryRequest,
    IngestDirectoryUseCase,
    IngestionExecutionError,
    IngestionExecutionResult,
)
from mizan.infrastructure.database.backup import (
    DatabaseBackupError,
    backup_database,
    restore_database,
)
from mizan.infrastructure.database.engine import dispose_engine, get_session_factory
from mizan.infrastructure.database.health import check_database_health
from mizan.infrastructure.database.repositories.canonicalization import (
    CanonicalizationRunCreationError,
)
from mizan.infrastructure.database.settings import DatabaseConfigurationError, DatabaseSettings
from mizan.infrastructure.logging import configure_logging
from mizan.infrastructure.processing.mapping_configuration import (
    MappingConfigurationNotFoundError,
)
from mizan.interfaces.cli.demo import register_demo_commands
from mizan.interfaces.cli.operator import register_operator_commands
from mizan.shared.utilities.redaction import redact_text

SessionFactoryProvider = Callable[[], sessionmaker[Session]]

_CANONICALIZATION_SUCCESS_STATUSES = frozenset({"COMPLETED", "PARTIALLY_COMPLETED"})
_CANONICALIZATION_INPUT_ERROR_CAUSES = (
    CanonicalizationRunCreationError,
    MappingConfigurationNotFoundError,
)


def _operator_text(value: object) -> str:
    """Return operator-facing text with configured secrets removed."""
    extra_secrets: list[str] = []
    try:
        settings = DatabaseSettings.from_env()
    except DatabaseConfigurationError:
        settings = None
    if settings is not None:
        extra_secrets.extend((settings.password, settings.sqlalchemy_url()))
    return redact_text(str(value), extra_secrets=extra_secrets)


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
        typer.echo("Validation outcome: all files passed and all preserved records were valid.")


def _print_canonicalization_result(result: CanonicalizationExecutionResult) -> None:
    if result.finalized:
        typer.echo("Canonicalization run finalized")
    else:
        typer.echo("Canonicalization run not finalized")
    typer.echo(f"  Canonicalization run ID: {result.canonicalization_run_id}")
    typer.echo(f"  Ingestion run ID: {result.ingestion_run_id}")
    typer.echo(f"  Mapping version ID: {result.mapping_version_id}")
    typer.echo(f"  Final status: {result.run_status}")
    typer.echo(f"  Eligible records: {result.eligible_records}")
    typer.echo(f"  Successfully canonicalized: {result.successful_records}")
    typer.echo(f"  Transformation failures: {result.failed_records}")
    typer.echo(f"  Canonical records persisted: {result.canonical_records}")
    if result.finalized:
        typer.echo("  Execution state: finalized")
    else:
        typer.echo(
            "  Execution state: unfinalized; committed outcomes were preserved and no "
            "additional outcomes were invented."
        )


def _print_canonicalization_error(error: CanonicalizationExecutionError) -> None:
    typer.echo(f"Canonicalization failed [{error.stage}]: {_operator_text(error)}", err=True)
    if error.canonicalization_run_id is not None:
        typer.echo(
            f"  Canonicalization run ID: {error.canonicalization_run_id}",
            err=True,
        )
        typer.echo("  Execution state: RUNNING (not finalized)", err=True)
    else:
        typer.echo("  Canonicalization run ID: not created", err=True)
        typer.echo("  Execution state: not started", err=True)
    if error.ingestion_run_id is not None:
        typer.echo(f"  Ingestion run ID: {error.ingestion_run_id}", err=True)
    if error.mapping_version_id is not None:
        typer.echo(f"  Mapping version ID: {error.mapping_version_id}", err=True)


def _canonicalization_error_exit_code(error: CanonicalizationExecutionError) -> int:
    if isinstance(error.__cause__, _CANONICALIZATION_INPUT_ERROR_CAUSES):
        return 2
    return 1


def _canonicalization_result_exit_code(result: CanonicalizationExecutionResult) -> int:
    if result.finalized and result.run_status in _CANONICALIZATION_SUCCESS_STATUSES:
        return 0
    return 1


def build_app(*, session_factory_provider: SessionFactoryProvider | None = None) -> typer.Typer:
    """Build the CLI app, optionally injecting a session factory provider for tests."""
    app = typer.Typer(
        name="mizan",
        no_args_is_help=True,
        help="MIZAN local technical and operator workflows.",
    )

    @app.callback()
    def _root() -> None:
        """MIZAN local technical workflows."""
        configure_logging()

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
            typer.echo(f"Ingestion failed [{exc.stage}]: {_operator_text(exc)}", err=True)
            raise typer.Exit(code=2 if exc.stage == "input_validation" else 1) from exc
        except Exception as exc:
            typer.echo(f"Ingestion failed: {_operator_text(exc)}", err=True)
            raise typer.Exit(code=1) from exc
        finally:
            if session_factory_provider is None:
                dispose_engine()
        _print_result(result)

    @app.command("canonicalize")
    def canonicalize(
        ingestion_run_id: Annotated[
            uuid.UUID,
            typer.Option(
                "--ingestion-run-id",
                help="UUID of an existing finalized ingestion run.",
            ),
        ],
        mapping_version_id: Annotated[
            uuid.UUID | None,
            typer.Option(
                "--mapping-version-id",
                help="Exact immutable mapping configuration version UUID.",
            ),
        ] = None,
    ) -> None:
        """Canonicalize one finalized ingestion run into approved canonical records."""
        try:
            factory = (
                session_factory_provider()
                if session_factory_provider is not None
                else get_session_factory()
            )
            use_case = CanonicalizeIngestionRunUseCase(session_factory=factory)
            request = CanonicalizeIngestionRunRequest(
                ingestion_run_id=ingestion_run_id,
                mapping_version_id=mapping_version_id,
            )
            result = use_case.execute(request)
        except CanonicalizationExecutionError as exc:
            _print_canonicalization_error(exc)
            raise typer.Exit(code=_canonicalization_error_exit_code(exc)) from exc
        except Exception as exc:
            typer.echo(f"Canonicalization failed: {_operator_text(exc)}", err=True)
            raise typer.Exit(code=1) from exc
        finally:
            if session_factory_provider is None:
                dispose_engine()
        _print_canonicalization_result(result)
        exit_code = _canonicalization_result_exit_code(result)
        if exit_code != 0:
            raise typer.Exit(code=exit_code)

    @app.command("db-health")
    def db_health() -> None:
        """Check that the configured PostgreSQL database is reachable."""
        result = check_database_health()
        typer.echo(_operator_text(result.detail))
        if not result.healthy:
            raise typer.Exit(code=1)

    @app.command("db-backup")
    def db_backup(
        output: Annotated[
            Path,
            typer.Option(
                "--output",
                help="Destination path for a custom-format PostgreSQL dump.",
            ),
        ],
    ) -> None:
        """Write a logical dump of the configured database."""
        try:
            settings = DatabaseSettings.from_env()
            written = backup_database(settings, output)
        except (DatabaseConfigurationError, DatabaseBackupError) as exc:
            typer.echo(f"Database backup failed: {_operator_text(exc)}", err=True)
            raise typer.Exit(code=1) from exc
        except Exception as exc:
            typer.echo(f"Database backup failed: {_operator_text(exc)}", err=True)
            raise typer.Exit(code=1) from exc
        typer.echo(f"Database backup written: {written}")
        typer.echo(f"  Source: {settings.safe_target}")

    @app.command("db-restore")
    def db_restore(
        dump: Annotated[
            Path,
            typer.Option(
                "--dump",
                exists=True,
                dir_okay=False,
                readable=True,
                help="Custom-format dump created by db-backup.",
            ),
        ],
        target_database: Annotated[
            str,
            typer.Option(
                "--target-database",
                help="Empty database that will receive the restore.",
            ),
        ],
        allow_configured_database: Annotated[
            bool,
            typer.Option(
                "--allow-configured-database",
                help="Authorize restore into the configured development database.",
            ),
        ] = False,
    ) -> None:
        """Restore a dump into an empty isolated database."""
        try:
            settings = DatabaseSettings.from_env()
            restored = restore_database(
                settings,
                dump,
                target_database=target_database,
                configured_database=settings.database,
                allow_configured_database=allow_configured_database,
            )
        except (DatabaseConfigurationError, DatabaseBackupError) as exc:
            typer.echo(f"Database restore failed: {_operator_text(exc)}", err=True)
            raise typer.Exit(code=1) from exc
        except Exception as exc:
            typer.echo(f"Database restore failed: {_operator_text(exc)}", err=True)
            raise typer.Exit(code=1) from exc
        typer.echo(f"Database restore completed: {settings.host}:{settings.port}/{restored}")

    register_operator_commands(app, session_factory_provider=session_factory_provider)
    register_demo_commands(app)
    return app


app = build_app()


def main() -> None:
    """Console script entry point."""
    app()


if __name__ == "__main__":
    main()
