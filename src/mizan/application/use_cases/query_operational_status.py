"""Read-only operational status over stored processing runs.

The query counts non-terminal runs. It does not decide that an open run was
interrupted, and it does not retry or resume processing.
"""

from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy.orm import Session, sessionmaker

from mizan.application.lifecycle import OPEN_RUN_NOTICE
from mizan.application.use_cases.query_operator_catalogues import (
    ListCanonicalizationRunsRequest,
    ListCanonicalizationRunsUseCase,
    ListIngestionRunsRequest,
    ListIngestionRunsUseCase,
    ListMatchingRunsRequest,
    ListMatchingRunsUseCase,
)
from mizan.infrastructure.database.engine import get_session_factory
from mizan.infrastructure.database.health import check_database_health


class OperationalStatusQueryError(RuntimeError):
    """Raised when operational status cannot be read safely."""

    def __init__(self, message: str, *, stage: str) -> None:
        super().__init__(message)
        self.stage = stage


@dataclass(frozen=True)
class OperationalStatusResult:
    """Safe operational counts and explicit non-automatic recovery policy."""

    database_healthy: bool
    open_ingestion_run_count: int
    open_canonicalization_run_count: int
    open_matching_run_count: int
    automatic_retry: bool
    automatic_resume: bool
    interrupted_run_detection: str
    open_run_notice: str


class GetOperationalStatusUseCase:
    """Count stored open runs and report database reachability."""

    def __init__(self, *, session_factory: sessionmaker[Session] | None = None) -> None:
        self._session_factory = session_factory

    def execute(self) -> OperationalStatusResult:
        try:
            session_factory = (
                self._session_factory
                if self._session_factory is not None
                else get_session_factory()
            )
        except Exception as exc:
            raise OperationalStatusQueryError(
                f"could not initialize database access: {exc}",
                stage="database_initialization",
            ) from exc

        health = check_database_health(engine=session_factory.kw["bind"])
        if not health.healthy:
            raise OperationalStatusQueryError(
                "database is unavailable",
                stage="database_initialization",
            )

        try:
            open_matching = ListMatchingRunsUseCase(session_factory=session_factory).execute(
                ListMatchingRunsRequest(run_status="RUNNING")
            )
            open_ingestion = ListIngestionRunsUseCase(session_factory=session_factory).execute(
                ListIngestionRunsRequest(run_status="open")
            )
            open_canonicalization = ListCanonicalizationRunsUseCase(
                session_factory=session_factory
            ).execute(ListCanonicalizationRunsRequest(run_status="RUNNING"))
        except OperationalStatusQueryError:
            raise
        except Exception as exc:
            raise OperationalStatusQueryError(
                f"could not read operational status: {exc}",
                stage="query",
            ) from exc

        return OperationalStatusResult(
            database_healthy=True,
            open_ingestion_run_count=len(open_ingestion),
            open_canonicalization_run_count=len(open_canonicalization),
            open_matching_run_count=len(open_matching),
            automatic_retry=False,
            automatic_resume=False,
            interrupted_run_detection="operator_inspection",
            open_run_notice=OPEN_RUN_NOTICE,
        )


def get_operational_status(
    *,
    session_factory: sessionmaker[Session] | None = None,
) -> OperationalStatusResult:
    """Read operational status with default application wiring."""
    return GetOperationalStatusUseCase(session_factory=session_factory).execute()


__all__ = [
    "GetOperationalStatusUseCase",
    "OperationalStatusQueryError",
    "OperationalStatusResult",
    "get_operational_status",
]
