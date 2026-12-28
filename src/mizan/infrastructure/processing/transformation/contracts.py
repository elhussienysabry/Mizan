"""Pure contracts for canonical transformation inputs, models, and outcomes.

The canonical models in this module are intentionally independent from the
SQLAlchemy persistence models. They contain only business values and immutable
source location context; MIZAN-generated canonical record identifiers,
run identifiers, and validation identifiers remain outside the transformation
engine.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal
from enum import StrEnum
from typing import ClassVar, Protocol

from mizan.infrastructure.ingestion.models import UnavailableValue
from mizan.infrastructure.ingestion.schemas import SourceCategory


class TransformationStage(StrEnum):
    """Ordered per-record pipeline stages that can produce a record failure."""

    PARSING = "parsing"
    TYPE_CONVERSION = "type_conversion"
    FIELD_MAPPING = "field_mapping"
    CANONICAL_MODEL_CONSTRUCTION = "canonical_model_construction"


class TransformationOutcome(StrEnum):
    """Explicit result classification for one eligible source record."""

    CANONICALIZED = "CANONICALIZED"
    TRANSFORMATION_FAILED = "TRANSFORMATION_FAILED"


class ResolvedMapping(Protocol):
    """Structural contract satisfied by an integrity-verified mapping version.

    The database repository record satisfies this protocol without the pure
    transformation package importing any SQLAlchemy or repository module.
    """

    configuration_format_version: str
    definition_payload: dict[str, object]


@dataclass(frozen=True)
class ResolvedMappingDefinition:
    """Pure resolved mapping definition usable by the transformation engine."""

    configuration_format_version: str
    definition_payload: dict[str, object]


@dataclass(frozen=True)
class CanonicalSourceContext:
    """Immutable source location context preserved from the eligible raw record."""

    file_name: str
    source_category: SourceCategory | None
    snapshot_reference: str | None
    row_number: int
    record_number: int


@dataclass(frozen=True)
class CanonicalOrder:
    """Pure canonical representation of one valid orders.csv row."""

    canonical_record_type: ClassVar[str] = "CanonicalOrder"
    source: CanonicalSourceContext
    order_id: str
    order_reference: str
    order_created_at: datetime
    order_status: str
    order_amount: Decimal
    currency: str


@dataclass(frozen=True)
class CanonicalPaymentEvent:
    """Pure canonical representation of one valid payments.csv row."""

    canonical_record_type: ClassVar[str] = "CanonicalPaymentEvent"
    source: CanonicalSourceContext
    payment_id: str
    event_type: str
    event_status: str
    event_amount: Decimal
    currency: str
    gateway_reference: str
    event_timestamp: datetime
    merchant_order_reference: str | UnavailableValue

    @property
    def merchant_order_reference_available(self) -> bool:
        return not isinstance(self.merchant_order_reference, UnavailableValue)


@dataclass(frozen=True)
class CanonicalSettlementBatch:
    """Pure canonical representation of one valid gateway_settlements.csv row."""

    canonical_record_type: ClassVar[str] = "CanonicalSettlementBatch"
    source: CanonicalSourceContext
    settlement_batch_id: str
    settlement_date: date
    gross_amount: Decimal
    documented_fee_amount: Decimal
    documented_adjustment_amount: Decimal
    unexplained_residual_amount: Decimal
    net_payout: Decimal
    currency: str
    line_detail_available: bool


@dataclass(frozen=True)
class CanonicalSettlementLine:
    """Pure canonical representation of one valid settlement line row."""

    canonical_record_type: ClassVar[str] = "CanonicalSettlementLine"
    source: CanonicalSourceContext
    settlement_line_id: str
    settlement_batch_id: str
    gateway_reference: str
    line_type: str
    line_amount: Decimal
    currency: str


@dataclass(frozen=True)
class CanonicalBankTransaction:
    """Pure canonical representation of one valid bank_transactions.csv row."""

    canonical_record_type: ClassVar[str] = "CanonicalBankTransaction"
    source: CanonicalSourceContext
    bank_transaction_id: str
    account_reference: str
    posted_amount: Decimal
    currency: str
    direction: str
    posting_date: date
    value_date: date | UnavailableValue
    bank_reference: str | UnavailableValue
    narrative: str | UnavailableValue

    @property
    def value_date_available(self) -> bool:
        return not isinstance(self.value_date, UnavailableValue)

    @property
    def bank_reference_available(self) -> bool:
        return not isinstance(self.bank_reference, UnavailableValue)

    @property
    def narrative_available(self) -> bool:
        return not isinstance(self.narrative, UnavailableValue)


CanonicalModel = (
    CanonicalOrder
    | CanonicalPaymentEvent
    | CanonicalSettlementBatch
    | CanonicalSettlementLine
    | CanonicalBankTransaction
)

CANONICAL_MODEL_TYPES: tuple[type[CanonicalModel], ...] = (
    CanonicalOrder,
    CanonicalPaymentEvent,
    CanonicalSettlementBatch,
    CanonicalSettlementLine,
    CanonicalBankTransaction,
)

CANONICAL_MODEL_TYPE_BY_NAME: dict[str, type[CanonicalModel]] = {
    model_type.canonical_record_type: model_type for model_type in CANONICAL_MODEL_TYPES
}


@dataclass(frozen=True)
class TransformationFailure:
    """Structured record-level reason why transformation produced no model."""

    stage: TransformationStage
    code: str
    message: str
    source_file: str
    target_model: str | None
    source_field: str | None = None
    target_field: str | None = None
    original_value: str | None = None

    def __post_init__(self) -> None:
        if not self.code:
            raise ValueError("transformation failure code must be non-empty")
        if not self.message:
            raise ValueError("transformation failure message must be non-empty")


@dataclass(frozen=True)
class TransformationResult:
    """One explicit CANONICALIZED or TRANSFORMATION_FAILED record result."""

    outcome: TransformationOutcome
    source: CanonicalSourceContext
    target_model: str | None
    canonical_model: CanonicalModel | None = None
    failure: TransformationFailure | None = None

    def __post_init__(self) -> None:
        if self.outcome is TransformationOutcome.CANONICALIZED:
            if self.failure is not None:
                raise ValueError("a successful transformation must not carry a failure")
            if self.canonical_model is None:
                raise ValueError("a successful transformation requires exactly one canonical model")
            if not isinstance(self.canonical_model, CANONICAL_MODEL_TYPES):
                raise ValueError("successful transformation model has an unsupported type")
            if self.target_model != self.canonical_model.canonical_record_type:
                raise ValueError(
                    "successful transformation target_model does not match the canonical model"
                )
            if self.canonical_model.source != self.source:
                raise ValueError(
                    "successful transformation model source does not match the result source"
                )
            return

        if self.outcome is TransformationOutcome.TRANSFORMATION_FAILED:
            if self.canonical_model is not None:
                raise ValueError("a failed transformation must not carry a canonical model")
            if self.failure is None:
                raise ValueError("a failed transformation requires structured failure details")
            if self.source.file_name != self.failure.source_file:
                raise ValueError("failure source_file does not match the result source context")
            if self.target_model != self.failure.target_model:
                raise ValueError("failure target_model does not match the result target_model")
            return

        raise ValueError(f"unsupported transformation outcome: {self.outcome!r}")

    @classmethod
    def canonicalized(
        cls,
        *,
        source: CanonicalSourceContext,
        canonical_model: CanonicalModel,
    ) -> TransformationResult:
        return cls(
            outcome=TransformationOutcome.CANONICALIZED,
            source=source,
            target_model=canonical_model.canonical_record_type,
            canonical_model=canonical_model,
        )

    @classmethod
    def failed(
        cls,
        *,
        source: CanonicalSourceContext,
        failure: TransformationFailure,
    ) -> TransformationResult:
        return cls(
            outcome=TransformationOutcome.TRANSFORMATION_FAILED,
            source=source,
            target_model=failure.target_model,
            failure=failure,
        )


class TransformationError(RuntimeError):
    """Base error for transformation configuration and input contract failures."""


class TransformationConfigurationError(TransformationError):
    """Run-level mapping/source-schema incompatibility detected before records."""


class IneligibleRecordError(TransformationError):
    """Raised when an invalid or rejected ingestion record is offered for transformation."""


__all__ = [
    "CANONICAL_MODEL_TYPES",
    "CANONICAL_MODEL_TYPE_BY_NAME",
    "CanonicalBankTransaction",
    "CanonicalModel",
    "CanonicalOrder",
    "CanonicalPaymentEvent",
    "CanonicalSettlementBatch",
    "CanonicalSettlementLine",
    "CanonicalSourceContext",
    "IneligibleRecordError",
    "ResolvedMapping",
    "ResolvedMappingDefinition",
    "TransformationConfigurationError",
    "TransformationError",
    "TransformationFailure",
    "TransformationOutcome",
    "TransformationResult",
    "TransformationStage",
]
