"""Read-only canonical record queries for matching evaluation.

This module adds a read/query path over existing canonical records and their
lineage. It never changes canonicalization behavior, never modifies records, and
never deduplicates repeated business references.
"""

from __future__ import annotations

import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from mizan.domain.matching.engine import (
    CanonicalRecordFacts,
    OrderFact,
    PaymentFact,
    SettlementBatchFact,
    SettlementLineFact,
)
from mizan.infrastructure.database.models.canonical import (
    CanonicalOrder,
    CanonicalPaymentEvent,
    CanonicalRecord,
    CanonicalSettlementBatch,
    CanonicalSettlementLine,
)
from mizan.infrastructure.database.models.ingestion import (
    RawSourceRecord,
    SourceFile,
    ValidationResult,
)


class CanonicalReadError(RuntimeError):
    """Raised when canonical records cannot be read with complete lineage."""


class CanonicalRecordReadRepository:
    """Read run-scoped canonical facts with file, raw-record, and validation lineage."""

    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory

    def list_facts_for_canonicalization_run(
        self, canonicalization_run_id: uuid.UUID
    ) -> CanonicalRecordFacts:
        with self._session_factory() as session:
            roots = session.scalars(
                select(CanonicalRecord)
                .where(CanonicalRecord.canonicalization_run_id == canonicalization_run_id)
                .order_by(
                    CanonicalRecord.canonical_record_type,
                    CanonicalRecord.canonical_record_id,
                )
            ).all()
            root_by_id = {root.canonical_record_id: root for root in roots}
            if not roots:
                return CanonicalRecordFacts((), (), (), ())

            raw_ids = {root.source_record_id for root in roots}
            raw_by_id = {
                row.record_id: row
                for row in session.scalars(
                    select(RawSourceRecord).where(RawSourceRecord.record_id.in_(tuple(raw_ids)))
                ).all()
            }
            validation_ids = {root.ingestion_validation_result_id for root in roots}
            validation_by_id = {
                row.result_id: row
                for row in session.scalars(
                    select(ValidationResult).where(
                        ValidationResult.result_id.in_(tuple(validation_ids))
                    )
                ).all()
            }
            file_ids = {raw.file_id for raw in raw_by_id.values()}
            file_by_id = {
                row.file_id: row
                for row in session.scalars(
                    select(SourceFile).where(SourceFile.file_id.in_(tuple(file_ids)))
                ).all()
            }

            record_ids_by_type: dict[str, list[uuid.UUID]] = {}
            for root in roots:
                record_ids_by_type.setdefault(root.canonical_record_type, []).append(
                    root.canonical_record_id
                )

            details_by_type: dict[str, dict[uuid.UUID, object]] = {}
            detail_models = {
                "CanonicalOrder": CanonicalOrder,
                "CanonicalPaymentEvent": CanonicalPaymentEvent,
                "CanonicalSettlementBatch": CanonicalSettlementBatch,
                "CanonicalSettlementLine": CanonicalSettlementLine,
            }
            for type_name, model in detail_models.items():
                ids = record_ids_by_type.get(type_name)
                if not ids:
                    continue
                details_by_type[type_name] = {
                    row.canonical_record_id: row
                    for row in session.scalars(
                        select(model).where(model.canonical_record_id.in_(tuple(ids)))
                    ).all()
                }

            def base(root: CanonicalRecord) -> tuple[object, ...]:
                raw = raw_by_id.get(root.source_record_id)
                validation = validation_by_id.get(root.ingestion_validation_result_id)
                if raw is None:
                    raise CanonicalReadError(
                        f"raw source record missing for canonical record {root.canonical_record_id}"
                    )
                if validation is None:
                    raise CanonicalReadError(
                        "validation result missing for canonical record "
                        f"{root.canonical_record_id}"
                    )
                source_file = file_by_id.get(raw.file_id)
                if source_file is None:
                    raise CanonicalReadError(
                        f"source file missing for canonical record {root.canonical_record_id}"
                    )
                return (
                    root.canonical_record_id,
                    root.canonicalization_run_id,
                    raw.record_id,
                    validation.result_id,
                    source_file.file_id,
                    source_file.supplied_file_name,
                    source_file.source_category,
                    raw.source_row_number,
                )

            orders: list[OrderFact] = []
            for record_id in sorted(record_ids_by_type.get("CanonicalOrder", [])):
                root = root_by_id[record_id]
                detail = details_by_type.get("CanonicalOrder", {}).get(record_id)
                if not isinstance(detail, CanonicalOrder):
                    raise CanonicalReadError(f"canonical order detail missing for {record_id}")
                orders.append(
                    OrderFact(
                        *base(root),  # type: ignore[arg-type]
                        order_id=detail.order_id,
                        order_reference=detail.order_reference,
                        order_status=detail.order_status,
                        order_amount=detail.order_amount,
                        currency=detail.currency,
                        order_created_at=detail.order_created_at,
                    )
                )

            payments: list[PaymentFact] = []
            for record_id in sorted(record_ids_by_type.get("CanonicalPaymentEvent", [])):
                root = root_by_id[record_id]
                detail = details_by_type.get("CanonicalPaymentEvent", {}).get(record_id)
                if not isinstance(detail, CanonicalPaymentEvent):
                    raise CanonicalReadError(f"canonical payment detail missing for {record_id}")
                payments.append(
                    PaymentFact(
                        *base(root),  # type: ignore[arg-type]
                        payment_id=detail.payment_id,
                        event_type=detail.event_type,
                        event_status=detail.event_status,
                        event_amount=detail.event_amount,
                        currency=detail.currency,
                        gateway_reference=detail.gateway_reference,
                        event_timestamp=detail.event_timestamp,
                        merchant_order_reference=detail.merchant_order_reference,
                        merchant_order_reference_available=(
                            detail.merchant_order_reference_available
                        ),
                    )
                )

            batches: list[SettlementBatchFact] = []
            for record_id in sorted(record_ids_by_type.get("CanonicalSettlementBatch", [])):
                root = root_by_id[record_id]
                detail = details_by_type.get("CanonicalSettlementBatch", {}).get(record_id)
                if not isinstance(detail, CanonicalSettlementBatch):
                    raise CanonicalReadError(
                        f"canonical settlement batch detail missing for {record_id}"
                    )
                batches.append(
                    SettlementBatchFact(
                        *base(root),  # type: ignore[arg-type]
                        settlement_batch_id=detail.settlement_batch_id,
                        settlement_date=detail.settlement_date,
                        gross_amount=detail.gross_amount,
                        documented_fee_amount=detail.documented_fee_amount,
                        documented_adjustment_amount=detail.documented_adjustment_amount,
                        unexplained_residual_amount=detail.unexplained_residual_amount,
                        net_payout=detail.net_payout,
                        currency=detail.currency,
                        line_detail_available=detail.line_detail_available,
                    )
                )

            lines: list[SettlementLineFact] = []
            for record_id in sorted(record_ids_by_type.get("CanonicalSettlementLine", [])):
                root = root_by_id[record_id]
                detail = details_by_type.get("CanonicalSettlementLine", {}).get(record_id)
                if not isinstance(detail, CanonicalSettlementLine):
                    raise CanonicalReadError(
                        f"canonical settlement line detail missing for {record_id}"
                    )
                lines.append(
                    SettlementLineFact(
                        *base(root),  # type: ignore[arg-type]
                        settlement_line_id=detail.settlement_line_id,
                        settlement_batch_id=detail.settlement_batch_id,
                        gateway_reference=detail.gateway_reference,
                        line_type=detail.line_type,
                        line_amount=detail.line_amount,
                        currency=detail.currency,
                    )
                )

            return CanonicalRecordFacts(
                orders=tuple(orders),
                payments=tuple(payments),
                settlement_batches=tuple(batches),
                settlement_lines=tuple(lines),
            )


__all__ = ["CanonicalReadError", "CanonicalRecordReadRepository"]
