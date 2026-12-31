"""Read-only operator catalogues for selecting stored records without manual IDs.

These queries reuse existing repositories. They do not create runs, invent
display sequences, or expose database tables.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass

from sqlalchemy.orm import Session, sessionmaker

from mizan.application.use_cases.catalogue_search import (
    matches_catalogue_search,
    normalize_catalogue_search,
)
from mizan.application.use_cases.query_ingestion_run import IngestionQueryError
from mizan.application.use_cases.query_matching_run_result import MatchingRunResultQueryError
from mizan.infrastructure.database.engine import get_session_factory
from mizan.infrastructure.database.repositories.canonicalization import (
    CanonicalizationPersistenceError,
    CanonicalizationRepository,
    CanonicalizationRunRecord,
)
from mizan.infrastructure.database.repositories.ingestion import (
    IngestionPersistenceError,
    IngestionRepository,
    IngestionRunListRecord,
    RuleConfigurationVersionRecord,
)
from mizan.infrastructure.database.repositories.matching import (
    MatchingPersistenceError,
    MatchingRepository,
    MatchingRunListRecord,
)
from mizan.infrastructure.processing.matching_rules import SUPPORTED_RULE_CONTRACT_VERSION

MATCHING_RUN_STATUSES = frozenset({"RUNNING", "COMPLETED", "PARTIALLY_COMPLETED", "FAILED"})
INGESTION_RUN_STATUSES = frozenset({"open", "finalized"})
CANONICALIZATION_RUN_STATUSES = MATCHING_RUN_STATUSES


def _resolve_factory(
    session_factory: sessionmaker[Session] | None,
    error_cls: type[RuntimeError],
) -> sessionmaker[Session]:
    try:
        return session_factory if session_factory is not None else get_session_factory()
    except Exception as exc:
        raise error_cls(
            f"could not initialize database access: {exc}",
            stage="database_initialization",
        ) from exc


def _search_or_error(q: str | None, error_cls: type[RuntimeError]) -> str | None:
    try:
        return normalize_catalogue_search(q)
    except ValueError as exc:
        raise error_cls(str(exc), stage="request_validation") from exc


@dataclass(frozen=True)
class ListMatchingRunsRequest:
    q: str | None = None
    run_status: str | None = None


@dataclass(frozen=True)
class ListMatchingRuleVersionsRequest:
    q: str | None = None


@dataclass(frozen=True)
class GetMatchingRuleVersionRequest:
    rule_version_id: uuid.UUID


@dataclass(frozen=True)
class MatchingRuleScopeView:
    scope_id: str
    gateway_id: str
    bank_account_reference: str
    source_files: tuple[dict[str, str], ...]


@dataclass(frozen=True)
class MatchingRuleVersionView:
    rule_version_id: uuid.UUID
    version_label: str
    configuration_format_version: str
    provisional_label: str | None
    declared_at: object
    scopes: tuple[MatchingRuleScopeView, ...]
    definition_payload: dict[str, object]


@dataclass(frozen=True)
class ListIngestionRunsRequest:
    q: str | None = None
    run_status: str | None = None


@dataclass(frozen=True)
class ListCanonicalizationRunsRequest:
    q: str | None = None
    run_status: str | None = None
    ingestion_run_id: uuid.UUID | None = None


def _is_matching_rule(record: RuleConfigurationVersionRecord) -> bool:
    payload = record.definition_payload
    return (
        record.configuration_format_version == SUPPORTED_RULE_CONTRACT_VERSION
        and isinstance(payload, dict)
        and payload.get("scope") == "matching"
    )


def _scopes_from_payload(payload: dict[str, object]) -> tuple[MatchingRuleScopeView, ...]:
    raw_scopes = payload.get("scopes")
    if not isinstance(raw_scopes, list):
        return ()
    scopes: list[MatchingRuleScopeView] = []
    for item in raw_scopes:
        if not isinstance(item, dict):
            continue
        raw_files = item.get("source_files")
        files: list[dict[str, str]] = []
        if isinstance(raw_files, list):
            for source in raw_files:
                if not isinstance(source, dict):
                    continue
                files.append(
                    {
                        "supplied_file_name": str(source.get("supplied_file_name", "")),
                        "source_category": str(source.get("source_category", "")),
                    }
                )
        scopes.append(
            MatchingRuleScopeView(
                scope_id=str(item.get("scope_id", "")),
                gateway_id=str(item.get("gateway_id", "")),
                bank_account_reference=str(item.get("bank_account_reference", "")),
                source_files=tuple(files),
            )
        )
    return tuple(scopes)


def _rule_view(record: RuleConfigurationVersionRecord) -> MatchingRuleVersionView:
    payload = dict(record.definition_payload)
    return MatchingRuleVersionView(
        rule_version_id=record.rule_version_id,
        version_label=record.version_label,
        configuration_format_version=record.configuration_format_version,
        provisional_label=record.provisional_label,
        declared_at=record.declared_at,
        scopes=_scopes_from_payload(payload),
        definition_payload=payload,
    )


class ListMatchingRunsUseCase:
    """List stored matching runs with optional search and status filters."""

    def __init__(self, *, session_factory: sessionmaker[Session] | None = None) -> None:
        self._session_factory = session_factory

    def execute(self, request: ListMatchingRunsRequest) -> tuple[MatchingRunListRecord, ...]:
        if not isinstance(request, ListMatchingRunsRequest):
            raise MatchingRunResultQueryError(
                "request must be a ListMatchingRunsRequest",
                stage="request_validation",
            )
        query = _search_or_error(request.q, MatchingRunResultQueryError)
        if request.run_status is not None and request.run_status not in MATCHING_RUN_STATUSES:
            raise MatchingRunResultQueryError(
                "run_status is not a supported matching status",
                stage="request_validation",
            )
        session_factory = _resolve_factory(self._session_factory, MatchingRunResultQueryError)
        try:
            records = MatchingRepository(session_factory).list_runs()
        except MatchingPersistenceError as exc:
            raise MatchingRunResultQueryError(
                f"could not list matching runs: {exc}",
                stage="query",
            ) from exc
        except MatchingRunResultQueryError:
            raise
        except Exception as exc:
            raise MatchingRunResultQueryError(
                f"could not list matching runs: {exc}",
                stage="query",
            ) from exc
        filtered: list[MatchingRunListRecord] = []
        for record in records:
            if request.run_status is not None and record.run_status != request.run_status:
                continue
            if not matches_catalogue_search(
                query,
                record.matching_run_id,
                record.rule_version_label,
                record.rule_version_provisional_label,
                record.snapshot_reference,
                record.run_status,
                record.started_at,
                *record.declared_boundaries,
            ):
                continue
            filtered.append(record)
        return tuple(filtered)


class ListMatchingRuleVersionsUseCase:
    """List stored matching rule versions with optional search."""

    def __init__(self, *, session_factory: sessionmaker[Session] | None = None) -> None:
        self._session_factory = session_factory

    def execute(
        self, request: ListMatchingRuleVersionsRequest
    ) -> tuple[MatchingRuleVersionView, ...]:
        if not isinstance(request, ListMatchingRuleVersionsRequest):
            raise MatchingRunResultQueryError(
                "request must be a ListMatchingRuleVersionsRequest",
                stage="request_validation",
            )
        query = _search_or_error(request.q, MatchingRunResultQueryError)
        session_factory = _resolve_factory(self._session_factory, MatchingRunResultQueryError)
        try:
            records = IngestionRepository(session_factory).list_rule_configuration_versions()
        except IngestionPersistenceError as exc:
            raise MatchingRunResultQueryError(
                f"could not list matching rule versions: {exc}",
                stage="query",
            ) from exc
        except Exception as exc:
            raise MatchingRunResultQueryError(
                f"could not list matching rule versions: {exc}",
                stage="query",
            ) from exc
        views: list[MatchingRuleVersionView] = []
        for record in records:
            if not _is_matching_rule(record):
                continue
            view = _rule_view(record)
            scope_text = " ".join(
                f"{scope.scope_id} {scope.gateway_id} {scope.bank_account_reference}"
                for scope in view.scopes
            )
            if not matches_catalogue_search(
                query,
                view.rule_version_id,
                view.version_label,
                view.provisional_label,
                view.declared_at,
                scope_text,
            ):
                continue
            views.append(view)
        return tuple(views)


class GetMatchingRuleVersionUseCase:
    """Read one stored matching rule version and its declared scopes."""

    def __init__(self, *, session_factory: sessionmaker[Session] | None = None) -> None:
        self._session_factory = session_factory

    def execute(self, request: GetMatchingRuleVersionRequest) -> MatchingRuleVersionView:
        if not isinstance(request, GetMatchingRuleVersionRequest):
            raise MatchingRunResultQueryError(
                "request must be a GetMatchingRuleVersionRequest",
                stage="request_validation",
            )
        if not isinstance(request.rule_version_id, uuid.UUID):
            raise MatchingRunResultQueryError(
                "rule_version_id must be a UUID",
                stage="request_validation",
            )
        session_factory = _resolve_factory(self._session_factory, MatchingRunResultQueryError)
        try:
            record = IngestionRepository(session_factory).get_rule_configuration_version(
                request.rule_version_id
            )
        except IngestionPersistenceError as exc:
            raise MatchingRunResultQueryError(
                f"could not read matching rule version: {exc}",
                stage="query",
            ) from exc
        except Exception as exc:
            raise MatchingRunResultQueryError(
                f"could not read matching rule version: {exc}",
                stage="query",
            ) from exc
        if record is None or not _is_matching_rule(record):
            raise MatchingRunResultQueryError(
                f"matching rule version not found: {request.rule_version_id}",
                stage="not_found",
            )
        return _rule_view(record)


class ListIngestionRunsUseCase:
    """List stored ingestion runs with optional search and status filters."""

    def __init__(self, *, session_factory: sessionmaker[Session] | None = None) -> None:
        self._session_factory = session_factory

    def execute(self, request: ListIngestionRunsRequest) -> tuple[IngestionRunListRecord, ...]:
        if not isinstance(request, ListIngestionRunsRequest):
            raise IngestionQueryError(
                "request must be a ListIngestionRunsRequest",
                stage="request_validation",
            )
        query = _search_or_error(request.q, IngestionQueryError)
        if request.run_status is not None and request.run_status not in INGESTION_RUN_STATUSES:
            raise IngestionQueryError(
                "run_status is not a supported ingestion status",
                stage="request_validation",
            )
        session_factory = _resolve_factory(self._session_factory, IngestionQueryError)
        try:
            records = IngestionRepository(session_factory).list_runs()
        except IngestionPersistenceError as exc:
            raise IngestionQueryError(
                f"could not list ingestion runs: {exc}",
                stage="query",
            ) from exc
        except Exception as exc:
            raise IngestionQueryError(
                f"could not list ingestion runs: {exc}",
                stage="query",
            ) from exc
        filtered: list[IngestionRunListRecord] = []
        for record in records:
            if request.run_status is not None and record.run_status != request.run_status:
                continue
            if not matches_catalogue_search(
                query,
                record.run_id,
                record.snapshot_id,
                record.snapshot_reference,
                record.rule_version_label,
                record.run_status,
                record.started_at,
            ):
                continue
            filtered.append(record)
        return tuple(filtered)


class ListCanonicalizationRunsUseCase:
    """List stored canonicalization runs with optional search and filters."""

    def __init__(self, *, session_factory: sessionmaker[Session] | None = None) -> None:
        self._session_factory = session_factory

    def execute(
        self, request: ListCanonicalizationRunsRequest
    ) -> tuple[CanonicalizationRunRecord, ...]:
        if not isinstance(request, ListCanonicalizationRunsRequest):
            raise IngestionQueryError(
                "request must be a ListCanonicalizationRunsRequest",
                stage="request_validation",
            )
        query = _search_or_error(request.q, IngestionQueryError)
        if (
            request.run_status is not None
            and request.run_status not in CANONICALIZATION_RUN_STATUSES
        ):
            raise IngestionQueryError(
                "run_status is not a supported canonicalization status",
                stage="request_validation",
            )
        if request.ingestion_run_id is not None and not isinstance(
            request.ingestion_run_id, uuid.UUID
        ):
            raise IngestionQueryError(
                "ingestion_run_id must be a UUID",
                stage="request_validation",
            )
        session_factory = _resolve_factory(self._session_factory, IngestionQueryError)
        repository = CanonicalizationRepository(session_factory)
        try:
            if request.ingestion_run_id is None:
                records = repository.list_runs()
            else:
                records = tuple(
                    reversed(repository.list_runs_for_ingestion_run(request.ingestion_run_id))
                )
        except CanonicalizationPersistenceError as exc:
            raise IngestionQueryError(
                f"could not list canonicalization runs: {exc}",
                stage="query",
            ) from exc
        except Exception as exc:
            raise IngestionQueryError(
                f"could not list canonicalization runs: {exc}",
                stage="query",
            ) from exc
        filtered: list[CanonicalizationRunRecord] = []
        for record in records:
            if request.run_status is not None and record.run_status != request.run_status:
                continue
            if not matches_catalogue_search(
                query,
                record.canonicalization_run_id,
                record.ingestion_run_id,
                record.mapping_version_id,
                record.run_status,
                record.started_at,
            ):
                continue
            filtered.append(record)
        return tuple(filtered)
