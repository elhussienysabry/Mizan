"""Application use case for registering one immutable matching rule version.

The use case coordinates existing components only. It accepts explicitly
declared scope identities and source-file bindings, builds the approved matching
rule payload through the existing builder, validates that payload through the
existing matching rule validator, and registers one immutable rule
configuration version. Repeated registration of the same label with the same
definition reuses the stored version; a conflicting definition is rejected.
No matching rule, tolerance, ranking, or boundary policy is invented here.
"""

from __future__ import annotations

import uuid
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime

from sqlalchemy.orm import Session, sessionmaker

from mizan.domain.matching.rules import MatchingRuleValidationError
from mizan.infrastructure.database.engine import get_session_factory
from mizan.infrastructure.database.models.ingestion import utc_now
from mizan.infrastructure.database.repositories.ingestion import (
    IngestionRepository,
    RuleConfigurationVersionRecord,
)
from mizan.infrastructure.processing.matching_rules import (
    SUPPORTED_RULE_CONTRACT_VERSION,
    build_matching_rule_payload,
    validate_matching_rule_payload,
)

DEFAULT_MATCHING_RULE_PROVISIONAL_LABEL = f"matching-rules-{SUPPORTED_RULE_CONTRACT_VERSION}"


class MatchingRuleVersionRegistrationError(RuntimeError):
    """Raised when a matching rule version cannot be validated or registered."""

    def __init__(self, message: str, *, stage: str) -> None:
        super().__init__(message)
        self.stage = stage


@dataclass(frozen=True)
class MatchingRuleScopeSourceFile:
    """One source-file binding declared for one matching scope."""

    supplied_file_name: str
    source_category: str


@dataclass(frozen=True)
class MatchingRuleScope:
    """One declared matching scope with its gateway, account, and source files."""

    scope_id: str
    gateway_id: str
    bank_account_reference: str
    source_files: tuple[MatchingRuleScopeSourceFile, ...]


@dataclass(frozen=True)
class RegisterMatchingRuleVersionRequest:
    """Explicit declaration of one immutable matching rule version."""

    version_label: str
    scopes: tuple[MatchingRuleScope, ...]
    provisional_label: str | None = None


@dataclass(frozen=True)
class MatchingRuleVersionRegistrationResult:
    """Identity and immutable definition of the registered rule version."""

    rule_version_id: uuid.UUID
    version_label: str
    configuration_format_version: str
    provisional_label: str | None
    definition_payload: dict[str, object]
    declared_at: datetime
    reused_existing: bool


def _error(message: str, *, stage: str) -> MatchingRuleVersionRegistrationError:
    return MatchingRuleVersionRegistrationError(message, stage=stage)


def _validate_request(request: object) -> RegisterMatchingRuleVersionRequest:
    if not isinstance(request, RegisterMatchingRuleVersionRequest):
        raise _error(
            "request must be a RegisterMatchingRuleVersionRequest",
            stage="request_validation",
        )
    if not isinstance(request.version_label, str) or not request.version_label.strip():
        raise _error("version_label must be non-empty text", stage="request_validation")
    if request.provisional_label is not None and (
        not isinstance(request.provisional_label, str) or not request.provisional_label.strip()
    ):
        raise _error(
            "provisional_label must be non-empty text or None",
            stage="request_validation",
        )
    if not isinstance(request.scopes, tuple) or not request.scopes:
        raise _error("scopes must be a non-empty tuple", stage="request_validation")
    for index, scope in enumerate(request.scopes):
        if not isinstance(scope, MatchingRuleScope):
            raise _error(
                f"scope {index}: expected MatchingRuleScope",
                stage="request_validation",
            )
        if not isinstance(scope.source_files, tuple) or not scope.source_files:
            raise _error(
                f"scope {index}: source_files must be a non-empty tuple",
                stage="request_validation",
            )
        for file_index, source_file in enumerate(scope.source_files):
            if not isinstance(source_file, MatchingRuleScopeSourceFile):
                raise _error(
                    f"scope {index} file {file_index}: expected MatchingRuleScopeSourceFile",
                    stage="request_validation",
                )
    return request


def _scope_payload(scope: MatchingRuleScope) -> dict[str, object]:
    return {
        "scope_id": scope.scope_id,
        "gateway_id": scope.gateway_id,
        "bank_account_reference": scope.bank_account_reference,
        "source_files": [
            {
                "supplied_file_name": entry.supplied_file_name,
                "source_category": entry.source_category,
            }
            for entry in scope.source_files
        ],
    }


def _build_payload(request: RegisterMatchingRuleVersionRequest) -> dict[str, object]:
    try:
        payload = build_matching_rule_payload(
            scopes=[_scope_payload(scope) for scope in request.scopes]
        )
        validate_matching_rule_payload(
            payload,
            configuration_format_version=SUPPORTED_RULE_CONTRACT_VERSION,
        )
    except MatchingRuleValidationError as exc:
        raise _error(
            f"matching rule definition is invalid: {exc}",
            stage="rule_validation",
        ) from exc
    return payload


def _matches(
    record: RuleConfigurationVersionRecord,
    *,
    payload: dict[str, object],
    provisional_label: str | None,
) -> bool:
    return (
        record.configuration_format_version == SUPPORTED_RULE_CONTRACT_VERSION
        and record.definition_payload == payload
        and record.provisional_label == provisional_label
    )


def _result_from_record(
    record: RuleConfigurationVersionRecord,
    *,
    reused_existing: bool,
) -> MatchingRuleVersionRegistrationResult:
    return MatchingRuleVersionRegistrationResult(
        rule_version_id=record.rule_version_id,
        version_label=record.version_label,
        configuration_format_version=record.configuration_format_version,
        provisional_label=record.provisional_label,
        definition_payload=record.definition_payload,
        declared_at=record.declared_at,
        reused_existing=reused_existing,
    )


class RegisterMatchingRuleVersionUseCase:
    """Validate and register one immutable matching rule version."""

    def __init__(
        self,
        *,
        session_factory: sessionmaker[Session] | None = None,
        clock: Callable[[], datetime] = utc_now,
    ) -> None:
        self._session_factory = session_factory
        self._clock = clock

    def execute(
        self, request: RegisterMatchingRuleVersionRequest
    ) -> MatchingRuleVersionRegistrationResult:
        validated = _validate_request(request)
        provisional_label = (
            validated.provisional_label
            if validated.provisional_label is not None
            else DEFAULT_MATCHING_RULE_PROVISIONAL_LABEL
        )
        payload = _build_payload(validated)

        try:
            session_factory = (
                self._session_factory
                if self._session_factory is not None
                else get_session_factory()
            )
        except Exception as exc:
            raise _error(
                f"could not initialize database access: {exc}",
                stage="database_initialization",
            ) from exc

        repository = IngestionRepository(session_factory)
        try:
            existing = repository.get_rule_configuration_version_by_label(validated.version_label)
        except Exception as exc:
            raise _error(
                f"could not read existing matching rule version: {exc}",
                stage="configuration",
            ) from exc

        if existing is not None:
            if not _matches(existing, payload=payload, provisional_label=provisional_label):
                raise _error(
                    "matching rule version label "
                    f"{validated.version_label!r} already exists with a different definition",
                    stage="configuration",
                )
            return _result_from_record(existing, reused_existing=True)

        try:
            declared_at = self._clock()
        except Exception as exc:
            raise _error(
                f"could not read declaration time: {exc}",
                stage="request_validation",
            ) from exc
        if not isinstance(declared_at, datetime) or declared_at.tzinfo is None:
            raise _error(
                "clock must return a timezone-aware datetime",
                stage="request_validation",
            )

        try:
            rule_version_id = repository.insert_rule_configuration_version(
                version_label=validated.version_label,
                configuration_format_version=SUPPORTED_RULE_CONTRACT_VERSION,
                definition_payload=payload,
                provisional_label=provisional_label,
                declared_at=declared_at,
            )
        except Exception as exc:
            # A concurrent caller may have inserted the same immutable label.
            try:
                existing = repository.get_rule_configuration_version_by_label(
                    validated.version_label
                )
            except Exception:
                existing = None
            if existing is not None and _matches(
                existing, payload=payload, provisional_label=provisional_label
            ):
                return _result_from_record(existing, reused_existing=True)
            raise _error(
                f"could not register matching rule version: {exc}",
                stage="persistence",
            ) from exc

        try:
            stored = repository.get_rule_configuration_version(rule_version_id)
        except Exception as exc:
            raise _error(
                f"could not verify registered matching rule version: {exc}",
                stage="persistence",
            ) from exc
        if stored is None:
            raise _error(
                f"matching rule version not found after registration: {rule_version_id}",
                stage="persistence",
            )
        return _result_from_record(stored, reused_existing=False)


def register_matching_rule_version(
    request: RegisterMatchingRuleVersionRequest,
    *,
    session_factory: sessionmaker[Session] | None = None,
    clock: Callable[[], datetime] = utc_now,
) -> MatchingRuleVersionRegistrationResult:
    """Register one matching rule version with default application wiring."""
    return RegisterMatchingRuleVersionUseCase(
        session_factory=session_factory,
        clock=clock,
    ).execute(request)


__all__ = [
    "DEFAULT_MATCHING_RULE_PROVISIONAL_LABEL",
    "MatchingRuleScope",
    "MatchingRuleScopeSourceFile",
    "MatchingRuleVersionRegistrationError",
    "MatchingRuleVersionRegistrationResult",
    "RegisterMatchingRuleVersionRequest",
    "RegisterMatchingRuleVersionUseCase",
    "register_matching_rule_version",
]
