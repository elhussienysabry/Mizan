"""Atomic persistence for exceptions raised from eligible financial conditions.

The repository reads persisted discrepancy conditions, matching runs, boundary
outcomes, comparison units, and evidence packets without modifying them. It
creates one exception per originating condition under a condition-row lock,
returns the existing exception on repeated requests, and records the factual
creation event in append-only history. PostgreSQL constraints and triggers back
up every origin, uniqueness, immutability, history, and consistency rule.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from mizan.domain.discrepancy.contracts import (
    UNRESOLVED_AMBIGUOUS_RELATIONSHIP,
    UNRESOLVED_MISSING_COUNTERPART,
    FinancialConditionCategory,
)
from mizan.domain.exception_management.contracts import (
    ExceptionHistoryEvent,
    ExceptionHistoryEventKind,
    ExceptionRecord,
)
from mizan.infrastructure.database.engine import session_scope
from mizan.infrastructure.database.models.discrepancy import (
    FinancialDiscrepancyCondition as FinancialDiscrepancyConditionModel,
)
from mizan.infrastructure.database.models.exception_management import (
    FinancialException as FinancialExceptionModel,
)
from mizan.infrastructure.database.models.exception_management import (
    FinancialExceptionHistoryEvent as FinancialExceptionHistoryEventModel,
)
from mizan.infrastructure.database.models.matching import (
    BoundaryOutcome,
    EvidencePacket,
    MatchingRun,
)
from mizan.infrastructure.database.models.matching import ComparisonUnit as ComparisonUnitModel


class FinancialExceptionPersistenceError(RuntimeError):
    """Base error for exception management persistence and reads."""


class FinancialExceptionIntegrityError(FinancialExceptionPersistenceError):
    """Raised when an exception origin or record violates a supported invariant."""


class FinancialExceptionStateError(FinancialExceptionPersistenceError):
    """Raised when a condition, run, or exception is missing or not usable."""


@dataclass(frozen=True)
class CreatedFinancialException:
    """Result of one idempotent exception creation request."""

    exception: ExceptionRecord
    creation_event: ExceptionHistoryEvent
    reused_existing: bool


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise FinancialExceptionIntegrityError(message)


def _require_uuid(value: uuid.UUID, field_name: str) -> None:
    _require(isinstance(value, uuid.UUID), f"{field_name} must be a UUID")


def _require_timezone(value: datetime, field_name: str) -> None:
    _require(
        isinstance(value, datetime) and value.tzinfo is not None,
        f"{field_name} must carry a time zone",
    )


def _validate_condition_marker(
    category: FinancialConditionCategory,
    unresolved_marker: str | None,
) -> None:
    if category is FinancialConditionCategory.AMOUNT_DIFFERENCE:
        _require(
            unresolved_marker is None,
            "amount-difference condition must carry no unresolved classification marker",
        )
    elif category is FinancialConditionCategory.MISSING_COUNTERPART:
        _require(
            unresolved_marker == UNRESOLVED_MISSING_COUNTERPART,
            "missing-counterpart condition requires the approved unresolved marker",
        )
    else:
        _require(
            unresolved_marker == UNRESOLVED_AMBIGUOUS_RELATIONSHIP,
            "ambiguous-relationship condition requires the approved unresolved marker",
        )


def _validate_condition_outcome_alignment(
    category: FinancialConditionCategory,
    outcome: BoundaryOutcome,
) -> None:
    if category is FinancialConditionCategory.AMOUNT_DIFFERENCE:
        _require(
            outcome.disposition == "Unmatched / Exception"
            and outcome.reason_code == "amount_outside_tolerance",
            "amount-difference condition requires an approved amount_outside_tolerance "
            "unmatched outcome",
        )
    elif category is FinancialConditionCategory.MISSING_COUNTERPART:
        _require(
            outcome.disposition == "Unmatched / Exception"
            and outcome.reason_code == "no_exact_key_counterpart",
            "missing-counterpart condition requires an approved no_exact_key_counterpart "
            "unmatched outcome",
        )
    else:
        _require(
            outcome.disposition == "Ambiguous Candidate",
            "ambiguous-relationship condition requires an ambiguous-candidate outcome",
        )


def _to_event(row: FinancialExceptionHistoryEventModel) -> ExceptionHistoryEvent:
    return ExceptionHistoryEvent(
        history_event_id=row.history_event_id,
        matching_run_id=row.matching_run_id,
        exception_id=row.exception_id,
        event_kind=ExceptionHistoryEventKind(row.event_kind),
        recorded_at=row.recorded_at,
    )


def _to_record(session: Session, row: FinancialExceptionModel) -> ExceptionRecord:
    condition = session.scalars(
        select(FinancialDiscrepancyConditionModel).where(
            FinancialDiscrepancyConditionModel.matching_run_id == row.matching_run_id,
            FinancialDiscrepancyConditionModel.condition_id == row.condition_id,
        )
    ).one()
    return ExceptionRecord(
        exception_id=row.exception_id,
        matching_run_id=row.matching_run_id,
        condition_id=row.condition_id,
        boundary_outcome_id=row.boundary_outcome_id,
        evidence_packet_id=row.evidence_packet_id,
        condition_category=FinancialConditionCategory(condition.category_code),
        unresolved_marker=condition.unresolved_marker,
        created_at=row.created_at,
    )


def _load_history(
    session: Session,
    *,
    matching_run_id: uuid.UUID,
    exception_id: uuid.UUID,
) -> tuple[ExceptionHistoryEvent, ...]:
    rows = list(
        session.scalars(
            select(FinancialExceptionHistoryEventModel)
            .where(
                FinancialExceptionHistoryEventModel.matching_run_id == matching_run_id,
                FinancialExceptionHistoryEventModel.exception_id == exception_id,
            )
            .order_by(
                FinancialExceptionHistoryEventModel.recorded_at,
                FinancialExceptionHistoryEventModel.history_event_id,
            )
        ).all()
    )
    return tuple(_to_event(row) for row in rows)


class FinancialExceptionRepository:
    """Create and read exceptions under transactional guards."""

    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory

    def create_exception(
        self,
        *,
        condition_id: uuid.UUID,
        exception_id: uuid.UUID,
        created_at: datetime,
        expected_matching_run_id: uuid.UUID | None = None,
    ) -> CreatedFinancialException:
        """Raise one exception from one supported persisted financial condition.

        The originating condition row is locked so repeated or concurrent
        requests for the same condition serialize and return one exception.
        """
        _require_uuid(condition_id, "condition_id")
        _require_uuid(exception_id, "exception_id")
        _require_timezone(created_at, "created_at")
        if expected_matching_run_id is not None:
            _require_uuid(expected_matching_run_id, "expected_matching_run_id")

        with session_scope(self._session_factory) as session:
            condition = session.scalars(
                select(FinancialDiscrepancyConditionModel)
                .where(FinancialDiscrepancyConditionModel.condition_id == condition_id)
                .with_for_update()
            ).one_or_none()
            if condition is None:
                raise FinancialExceptionStateError(
                    f"financial discrepancy condition not found: {condition_id}"
                )
            if (
                expected_matching_run_id is not None
                and condition.matching_run_id != expected_matching_run_id
            ):
                raise FinancialExceptionIntegrityError(
                    "financial discrepancy condition does not belong to the declared "
                    "matching run"
                )

            existing = session.scalars(
                select(FinancialExceptionModel).where(
                    FinancialExceptionModel.condition_id == condition_id
                )
            ).one_or_none()
            if existing is not None:
                history = _load_history(
                    session,
                    matching_run_id=existing.matching_run_id,
                    exception_id=existing.exception_id,
                )
                creation_event = next(
                    event
                    for event in history
                    if event.event_kind is ExceptionHistoryEventKind.CREATED
                )
                return CreatedFinancialException(
                    exception=_to_record(session, existing),
                    creation_event=creation_event,
                    reused_existing=True,
                )

            run = session.get(MatchingRun, condition.matching_run_id)
            if run is None:
                raise FinancialExceptionStateError(
                    f"matching run not found: {condition.matching_run_id}"
                )
            if run.run_status == "RUNNING" or run.finalized_at is None:
                raise FinancialExceptionStateError(
                    "matching run must be finalized before raising an exception"
                )

            category = FinancialConditionCategory(condition.category_code)
            _validate_condition_marker(category, condition.unresolved_marker)

            outcome = session.scalars(
                select(BoundaryOutcome).where(
                    BoundaryOutcome.matching_run_id == run.matching_run_id,
                    BoundaryOutcome.boundary_outcome_id == condition.boundary_outcome_id,
                )
            ).one_or_none()
            _require(
                outcome is not None,
                "condition must reference a boundary outcome in the same matching run",
            )
            assert outcome is not None
            _require(
                outcome.disposition_provenance == "engine_evaluated",
                "exception requires an engine_evaluated boundary outcome",
            )
            _validate_condition_outcome_alignment(category, outcome)

            unit = session.scalars(
                select(ComparisonUnitModel).where(
                    ComparisonUnitModel.matching_run_id == run.matching_run_id,
                    ComparisonUnitModel.comparison_unit_id == outcome.comparison_unit_id,
                )
            ).one_or_none()
            _require(
                unit is not None,
                "condition boundary outcome requires its comparison unit",
            )
            assert unit is not None
            _require(
                unit.boundary == outcome.boundary,
                "boundary outcome boundary must match its comparison unit",
            )
            _require(
                unit.eligibility_state == "Eligible",
                "exception requires an Eligible comparison unit; Ineligible and "
                "Undetermined units are rejected",
            )

            packet = session.scalars(
                select(EvidencePacket).where(
                    EvidencePacket.matching_run_id == run.matching_run_id,
                    EvidencePacket.boundary_outcome_id == outcome.boundary_outcome_id,
                )
            ).one_or_none()
            _require(
                packet is not None,
                "condition boundary outcome requires an evidence packet",
            )
            assert packet is not None

            exception_row = FinancialExceptionModel(
                exception_id=exception_id,
                matching_run_id=run.matching_run_id,
                condition_id=condition.condition_id,
                boundary_outcome_id=outcome.boundary_outcome_id,
                evidence_packet_id=packet.evidence_packet_id,
                created_at=created_at,
            )
            session.add(exception_row)
            session.flush()

            event_row = FinancialExceptionHistoryEventModel(
                history_event_id=uuid.uuid4(),
                matching_run_id=run.matching_run_id,
                exception_id=exception_id,
                event_kind=ExceptionHistoryEventKind.CREATED.value,
                recorded_at=created_at,
            )
            session.add(event_row)
            session.flush()

            return CreatedFinancialException(
                exception=_to_record(session, exception_row),
                creation_event=_to_event(event_row),
                reused_existing=False,
            )

    def get_exception(self, exception_id: uuid.UUID) -> ExceptionRecord | None:
        """Read one exception by ID, or return None when it does not exist."""
        _require_uuid(exception_id, "exception_id")
        with self._session_factory() as session:
            row = session.get(FinancialExceptionModel, exception_id)
            if row is None:
                return None
            return _to_record(session, row)

    def list_exceptions(
        self,
        *,
        matching_run_id: uuid.UUID | None = None,
        condition_id: uuid.UUID | None = None,
        boundary_outcome_id: uuid.UUID | None = None,
    ) -> tuple[ExceptionRecord, ...]:
        """Read exceptions filtered by exact origin fields."""
        if matching_run_id is not None:
            _require_uuid(matching_run_id, "matching_run_id")
        if condition_id is not None:
            _require_uuid(condition_id, "condition_id")
        if boundary_outcome_id is not None:
            _require_uuid(boundary_outcome_id, "boundary_outcome_id")

        with self._session_factory() as session:
            statement = select(FinancialExceptionModel)
            if matching_run_id is not None:
                statement = statement.where(
                    FinancialExceptionModel.matching_run_id == matching_run_id
                )
            if condition_id is not None:
                statement = statement.where(FinancialExceptionModel.condition_id == condition_id)
            if boundary_outcome_id is not None:
                statement = statement.where(
                    FinancialExceptionModel.boundary_outcome_id == boundary_outcome_id
                )
            rows = list(
                session.scalars(
                    statement.order_by(
                        FinancialExceptionModel.matching_run_id,
                        FinancialExceptionModel.created_at,
                        FinancialExceptionModel.exception_id,
                    )
                ).all()
            )
            return tuple(_to_record(session, row) for row in rows)

    def list_history(self, exception_id: uuid.UUID) -> tuple[ExceptionHistoryEvent, ...]:
        """Read the append-only audit history for one exception in order."""
        _require_uuid(exception_id, "exception_id")
        with self._session_factory() as session:
            row = session.get(FinancialExceptionModel, exception_id)
            if row is None:
                return ()
            return _load_history(
                session,
                matching_run_id=row.matching_run_id,
                exception_id=row.exception_id,
            )


__all__ = [
    "CreatedFinancialException",
    "FinancialExceptionIntegrityError",
    "FinancialExceptionPersistenceError",
    "FinancialExceptionRepository",
    "FinancialExceptionStateError",
]
