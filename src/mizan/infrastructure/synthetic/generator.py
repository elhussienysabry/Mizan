"""Deterministic generation of linked synthetic financial records.

Every scenario builds one designed financial story across Orders, Payment
Transactions, Gateway Settlements, and Bank Transactions. The generator is
independent of PostgreSQL, SQLAlchemy, ingestion, validation pipelines, and
matching logic.

Record identifiers and references are derived from the order index, so they are
stable. Amounts and dates come from one seeded random generator, so the same
declared inputs give identical output and a different seed gives a different
dataset.
"""

from __future__ import annotations

import random
from dataclasses import dataclass
from datetime import UTC, date, datetime, time, timedelta
from decimal import Decimal

from mizan.infrastructure.synthetic import schemas
from mizan.infrastructure.synthetic.config import (
    GENERATOR_VERSION,
    ConfigurationError,
    GenerationConfig,
)
from mizan.infrastructure.synthetic.models import (
    CURRENCY,
    UNAVAILABLE,
    BankTransactionRecord,
    Dataset,
    ExpectedOutcomes,
    ExpectedUnitOutcome,
    InvalidRow,
    LinkageEntry,
    OrderRecord,
    PaymentRecord,
    SettlementBatchRecord,
    SettlementLineRecord,
    quantize_amount,
)
from mizan.infrastructure.synthetic.scenarios import (
    SCENARIO_AMBIGUOUS_CANDIDATES,
    SCENARIO_DELAYED_SETTLEMENT,
    SCENARIO_DUPLICATES,
    SCENARIO_INVALID_INPUT,
    SCENARIO_MANY_TO_ONE,
    SCENARIO_MISSING_COUNTERPARTS,
    SCENARIO_NORMAL,
    SCENARIO_ONE_TO_MANY,
    SCENARIO_PARTIAL_CAPTURES,
    SCENARIO_SETTLEMENT_FEES,
    ScenarioDefinition,
    get_scenario,
)

#: Declared placeholder gateway and account. Gateway and account scope is open
#: (`OQ-011`), so a single value is used and named here, not assumed as truth.
GATEWAY_ID = "NS-GW-01"
ACCOUNT_REFERENCE = "ACC-NS-EGP-01"

#: Declared placeholder fee share. No gateway fee rate is approved (`OQ-014`),
#: so no fee rate is presented as real.
SYNTHETIC_FEE_SHARE = Decimal("0.015")

_AMOUNT_STEPS = 100


@dataclass(frozen=True)
class _Chain:
    """One generated order-to-bank chain."""

    order: OrderRecord
    capture: PaymentRecord
    batch: SettlementBatchRecord
    bank: BankTransactionRecord | None
    capture_date: date
    settlement_date: date


class _Draft:
    """Mutable builder for one scenario."""

    def __init__(self, config: GenerationConfig, rng: random.Random) -> None:
        self.config = config
        self.rng = rng
        self.orders: list[OrderRecord] = []
        self.payments: list[PaymentRecord] = []
        self.batches: list[SettlementBatchRecord] = []
        self.lines: list[SettlementLineRecord] = []
        self.bank: list[BankTransactionRecord] = []
        self.linkages: list[LinkageEntry] = []
        self.units: list[ExpectedUnitOutcome] = []
        self.invalid_rows: list[InvalidRow] = []
        self.duplicates: list[str] = []
        self.notes: list[str] = []
        self._lines_by_batch: dict[str, list[SettlementLineRecord]] = {}

    # -- value helpers -------------------------------------------------
    def amount(self, low: int, high: int) -> Decimal:
        """Return a random amount in whole EGP between ``low`` and ``high``."""
        cents = self.rng.randint(low * _AMOUNT_STEPS, high * _AMOUNT_STEPS)
        return quantize_amount(Decimal(cents) / Decimal(_AMOUNT_STEPS))

    def day(self, offset_days: int) -> date:
        return self.config.start_date + timedelta(days=offset_days)

    def moment(self, day: date) -> datetime:
        return datetime.combine(
            day,
            time(hour=self.rng.randint(8, 21), minute=self.rng.randint(0, 59)),
            tzinfo=UTC,
        )

    # -- record helpers -------------------------------------------------
    def order(
        self,
        index: int,
        *,
        amount: Decimal,
        created_day: date,
        status: str = "confirmed",
        suffix: str = "",
    ) -> OrderRecord:
        order = OrderRecord(
            order_id=f"ORD-{index:05d}{suffix}",
            order_reference=f"NS-REF-{10000 + index}",
            order_created_at=self.moment(created_day),
            order_status=status,
            order_amount=amount,
        )
        self.orders.append(order)
        return order

    def payment(
        self,
        index: int,
        *,
        event_type: str,
        event_status: str,
        amount: Decimal,
        gateway_reference: str,
        timestamp: datetime,
        merchant_order_reference: str,
        suffix: str = "",
    ) -> PaymentRecord:
        payment = PaymentRecord(
            payment_id=f"PAY-{index:05d}{suffix}",
            event_type=event_type,
            event_status=event_status,
            event_amount=amount,
            currency=CURRENCY,
            gateway_reference=gateway_reference,
            event_timestamp=timestamp,
            merchant_order_reference=merchant_order_reference,
        )
        self.payments.append(payment)
        return payment

    def batch(
        self,
        index: int,
        *,
        settlement_date: date,
        captures: list[tuple[str, Decimal]],
        fee: Decimal | None = None,
        adjustment: Decimal = Decimal("0.00"),
        residual: Decimal = Decimal("0.00"),
        refunds: list[tuple[str, Decimal]] | None = None,
        line_detail: bool = True,
    ) -> SettlementBatchRecord:
        """Add one settlement batch and, when supplied, its line detail.

        ``net_payout = gross - refunds - documented fee - documented adjustment
        - unexplained residual``. Missing line detail is declared as unavailable
        context; it is never fabricated.
        """
        line_detail = line_detail and self.config.include_settlement_lines
        refund_lines = list(refunds or [])
        gross = quantize_amount(sum((amount for _, amount in captures), Decimal("0.00")))
        refund_total = quantize_amount(sum((amount for _, amount in refund_lines), Decimal("0.00")))
        documented_fee = self.synthetic_fee(gross) if fee is None else quantize_amount(fee)
        net = quantize_amount(gross - refund_total - documented_fee - adjustment - residual)
        batch_id = f"SET-BATCH-{index:04d}"
        batch = SettlementBatchRecord(
            settlement_batch_id=batch_id,
            settlement_date=settlement_date,
            gross_amount=gross,
            documented_fee_amount=documented_fee,
            documented_adjustment_amount=quantize_amount(adjustment),
            unexplained_residual_amount=quantize_amount(residual),
            net_payout=net,
            currency=CURRENCY,
            line_detail_available="true" if line_detail else "false",
        )
        self.batches.append(batch)
        created: list[SettlementLineRecord] = []
        if line_detail:
            entries = [(reference, amount, "capture") for reference, amount in captures]
            entries += [(reference, amount, "refund") for reference, amount in refund_lines]
            for line_index, (reference, amount, line_type) in enumerate(entries, start=1):
                line = SettlementLineRecord(
                    settlement_line_id=f"{batch_id}-L{line_index:03d}",
                    settlement_batch_id=batch_id,
                    gateway_reference=reference,
                    line_type=line_type,
                    line_amount=quantize_amount(amount),
                    currency=CURRENCY,
                )
                self.lines.append(line)
                created.append(line)
        self._lines_by_batch[batch_id] = created
        return batch

    @staticmethod
    def synthetic_fee(gross: Decimal) -> Decimal:
        """Return the declared placeholder fee for a gross amount."""
        return quantize_amount(gross * SYNTHETIC_FEE_SHARE)

    def bank_credit(
        self,
        index: int,
        *,
        amount: Decimal,
        posting_date: date,
        batch_id: str,
        narrative_style: str = "reference",
        suffix: str = "",
    ) -> BankTransactionRecord:
        if narrative_style == "reference":
            narrative = f"SETTLEMENT {batch_id}"
            reference = f"BNK-{batch_id}"
        elif narrative_style == "generic":
            narrative = "INWARD TRANSFER"
            reference = UNAVAILABLE
        elif narrative_style == "missing":
            narrative = UNAVAILABLE
            reference = UNAVAILABLE
        else:  # pragma: no cover - guarded by callers
            raise ConfigurationError(f"unknown narrative style {narrative_style!r}")
        record = BankTransactionRecord(
            bank_transaction_id=f"BNK-{index:05d}{suffix}",
            account_reference=ACCOUNT_REFERENCE,
            posted_amount=amount,
            currency=CURRENCY,
            direction="credit",
            posting_date=posting_date,
            value_date=posting_date.isoformat() if narrative_style != "missing" else UNAVAILABLE,
            bank_reference=reference,
            narrative=narrative,
        )
        self.bank.append(record)
        return record

    # -- expectation helpers ---------------------------------------------
    def expect(
        self,
        unit_ref: str,
        boundary: str,
        structural_expectation: str,
        *,
        disposition: str | None = None,
        provisional: bool = True,
        open_questions: tuple[str, ...] = (),
        note: str = "",
    ) -> None:
        self.units.append(
            ExpectedUnitOutcome(
                unit_ref=unit_ref,
                boundary=boundary,
                structural_expectation=structural_expectation,
                declared_disposition=disposition,
                provisional=provisional,
                open_questions=open_questions,
                note=note,
            )
        )


def _chain(
    draft: _Draft,
    index: int,
    *,
    amount: Decimal | None = None,
    created_day: date | None = None,
    settlement_offset: int = 1,
    posting_offset: int = 1,
    with_bank: bool = True,
    narrative_style: str = "reference",
    suffix: str = "",
) -> _Chain:
    """Build one coherent order, capture, settlement, and bank credit chain."""
    value = amount if amount is not None else draft.amount(150, 6000)
    order_day = created_day if created_day is not None else draft.day(draft.rng.randint(0, 5))
    capture_day = order_day + timedelta(days=draft.rng.choice([0, 0, 1]))
    order = draft.order(index, amount=value, created_day=order_day, suffix=suffix)
    capture = draft.payment(
        index,
        event_type="capture",
        event_status="captured",
        amount=value,
        gateway_reference=f"GW-TXN-{index:05d}{suffix}",
        timestamp=draft.moment(capture_day),
        merchant_order_reference=order.order_reference,
        suffix=suffix,
    )
    settlement_day = capture_day + timedelta(days=settlement_offset)
    batch = draft.batch(
        index,
        settlement_date=settlement_day,
        captures=[(capture.gateway_reference, capture.event_amount)],
    )
    bank = None
    if with_bank:
        bank = draft.bank_credit(
            index,
            amount=batch.net_payout,
            posting_date=settlement_day + timedelta(days=posting_offset),
            batch_id=batch.settlement_batch_id,
            narrative_style=narrative_style,
            suffix=suffix,
        )
    draft.linkages.append(
        LinkageEntry(
            relationship="order_to_capture",
            source_ids=(order.order_id,),
            target_ids=(capture.payment_id,),
        )
    )
    draft.linkages.append(
        LinkageEntry(
            relationship="capture_to_settlement",
            source_ids=(capture.payment_id,),
            target_ids=(batch.settlement_batch_id,),
        )
    )
    if bank is not None:
        draft.linkages.append(
            LinkageEntry(
                relationship="settlement_to_bank",
                source_ids=(batch.settlement_batch_id,),
                target_ids=(bank.bank_transaction_id,),
            )
        )
    return _Chain(
        order=order,
        capture=capture,
        batch=batch,
        bank=bank,
        capture_date=capture_day,
        settlement_date=settlement_day,
    )


def _expect_chain(
    draft: _Draft,
    chain: _Chain,
    *,
    orders_payments: str = "One captured payment matches the order amount and reference.",
    settlement_check: str = "One settlement batch contains the capture.",
    bank_check: str = "One bank credit equals the settlement net payout.",
    open_questions: tuple[str, ...] = ("OQ-004",),
) -> None:
    """Declare the three boundary units of one coherent chain."""
    order_id = chain.order.order_id
    draft.expect(
        f"{order_id}-orders-payments",
        schemas.BOUNDARY_ORDERS_PAYMENTS,
        orders_payments,
        disposition=schemas.DISPOSITION_CONFIRMED,
        open_questions=open_questions,
    )
    draft.expect(
        f"{chain.capture.payment_id}-payments-settlements",
        schemas.BOUNDARY_PAYMENTS_SETTLEMENTS,
        settlement_check,
        disposition=schemas.DISPOSITION_CONFIRMED,
        open_questions=open_questions,
    )
    if chain.bank is not None:
        draft.expect(
            f"{chain.batch.settlement_batch_id}-settlements-bank",
            schemas.BOUNDARY_SETTLEMENTS_BANK,
            bank_check,
            disposition=schemas.DISPOSITION_CONFIRMED,
            open_questions=open_questions,
        )


# ---------------------------------------------------------------------------
# Scenarios
# ---------------------------------------------------------------------------


def _normal(config: GenerationConfig, definition: ScenarioDefinition, draft: _Draft) -> None:
    for index in range(1, config.order_count + 1):
        chain = _chain(draft, index)
        _expect_chain(draft, chain)


def _one_to_many(config: GenerationConfig, definition: ScenarioDefinition, draft: _Draft) -> None:
    for index in range(1, config.order_count + 1):
        if index == 1:
            chain = _chain(draft, index, with_bank=False)
            cents = int(chain.batch.net_payout * 100)
            part = cents // 3
            parts = (part, part, cents - part - part)
            credits = []
            for number, split in enumerate(parts, start=1):
                credits.append(
                    draft.bank_credit(
                        index,
                        amount=quantize_amount(Decimal(split) / Decimal(100)),
                        posting_date=chain.settlement_date,
                        batch_id=chain.batch.settlement_batch_id,
                        suffix=f"-S{number}",
                    )
                )
            draft.linkages.append(
                LinkageEntry(
                    relationship="settlement_to_bank_split",
                    source_ids=(chain.batch.settlement_batch_id,),
                    target_ids=tuple(credit.bank_transaction_id for credit in credits),
                    note="One net payout credited by three bank transactions.",
                )
            )
            _expect_chain(draft, chain)
            draft.expect(
                f"{chain.batch.settlement_batch_id}-settlements-bank",
                schemas.BOUNDARY_SETTLEMENTS_BANK,
                "The declared net payout is credited by three bank transactions that "
                "sum to the net payout.",
                disposition=schemas.DISPOSITION_CONFIRMED,
                open_questions=("OQ-004",),
                note="1:N composition; exact comparison-unit rules remain open.",
            )
        else:
            _expect_chain(draft, _chain(draft, index))
    draft.notes.append("Bank composition is 1:N for the first settlement batch.")


def _many_to_one(config: GenerationConfig, definition: ScenarioDefinition, draft: _Draft) -> None:
    pending: list[tuple[OrderRecord, PaymentRecord, date]] = []
    group_size = 3
    batch_number = 0
    for index in range(1, config.order_count + 1):
        amount = draft.amount(150, 6000)
        order_day = draft.day(draft.rng.randint(0, 5))
        capture_day = order_day + timedelta(days=draft.rng.choice([0, 0, 1]))
        order = draft.order(index, amount=amount, created_day=order_day)
        capture = draft.payment(
            index,
            event_type="capture",
            event_status="captured",
            amount=amount,
            gateway_reference=f"GW-TXN-{index:05d}",
            timestamp=draft.moment(capture_day),
            merchant_order_reference=order.order_reference,
        )
        pending.append((order, capture, capture_day))
        if len(pending) == group_size or index == config.order_count:
            batch_number += 1
            settlement_day = max(day for _, _, day in pending) + timedelta(days=1)
            batch = draft.batch(
                batch_number,
                settlement_date=settlement_day,
                captures=[
                    (capture.gateway_reference, capture.event_amount) for _, capture, _ in pending
                ],
            )
            bank = draft.bank_credit(
                batch_number,
                amount=batch.net_payout,
                posting_date=settlement_day + timedelta(days=1),
                batch_id=batch.settlement_batch_id,
            )
            draft.linkages.append(
                LinkageEntry(
                    relationship="captures_to_settlement",
                    source_ids=tuple(capture.payment_id for _, capture, _ in pending),
                    target_ids=(batch.settlement_batch_id,),
                    note="Several captures aggregated into one settlement batch.",
                )
            )
            draft.linkages.append(
                LinkageEntry(
                    relationship="settlement_to_bank",
                    source_ids=(batch.settlement_batch_id,),
                    target_ids=(bank.bank_transaction_id,),
                )
            )
            for order, capture, _ in pending:
                draft.expect(
                    f"{order.order_id}-orders-payments",
                    schemas.BOUNDARY_ORDERS_PAYMENTS,
                    "One captured payment matches the order amount and reference.",
                    disposition=schemas.DISPOSITION_CONFIRMED,
                    open_questions=("OQ-004",),
                )
                draft.expect(
                    f"{capture.payment_id}-payments-settlements",
                    schemas.BOUNDARY_PAYMENTS_SETTLEMENTS,
                    "The capture is one member of a batch that aggregates several captures.",
                    disposition=schemas.DISPOSITION_CONFIRMED,
                    open_questions=("OQ-004",),
                    note="N:1 composition; Match Group preservation is under test.",
                )
            draft.expect(
                f"{batch.settlement_batch_id}-settlements-bank",
                schemas.BOUNDARY_SETTLEMENTS_BANK,
                "One bank credit equals the aggregated batch net payout.",
                disposition=schemas.DISPOSITION_CONFIRMED,
                open_questions=("OQ-004",),
            )
            pending = []
    draft.notes.append("Settlement composition is N:1 with up to three captures per batch.")


def _missing_counterparts(
    config: GenerationConfig, definition: ScenarioDefinition, draft: _Draft
) -> None:
    for index in range(1, config.order_count + 1):
        if index == 1:
            amount = draft.amount(150, 6000)
            order_day = draft.day(draft.rng.randint(0, 5))
            order = draft.order(index, amount=amount, created_day=order_day)
            authorization = draft.payment(
                index,
                event_type="authorization",
                event_status="approved",
                amount=amount,
                gateway_reference=f"GW-TXN-{index:05d}",
                timestamp=draft.moment(order_day),
                merchant_order_reference=order.order_reference,
            )
            draft.linkages.append(
                LinkageEntry(
                    relationship="order_to_authorization_only",
                    source_ids=(order.order_id,),
                    target_ids=(authorization.payment_id,),
                    note="Authorization exists; no capture exists.",
                )
            )
            draft.expect(
                f"{order.order_id}-orders-payments",
                schemas.BOUNDARY_ORDERS_PAYMENTS,
                "The order has an authorization and no capture.",
                open_questions=("OQ-004", "OQ-010"),
                note="No capture evidence exists; authorization is not captured money.",
            )
        elif index == 2:
            amount = draft.amount(150, 6000)
            order_day = draft.day(draft.rng.randint(0, 5))
            order = draft.order(index, amount=amount, created_day=order_day)
            capture = draft.payment(
                index,
                event_type="capture",
                event_status="captured",
                amount=amount,
                gateway_reference=f"GW-TXN-{index:05d}",
                timestamp=draft.moment(order_day),
                merchant_order_reference=order.order_reference,
            )
            draft.linkages.append(
                LinkageEntry(
                    relationship="order_to_capture",
                    source_ids=(order.order_id,),
                    target_ids=(capture.payment_id,),
                )
            )
            draft.expect(
                f"{order.order_id}-orders-payments",
                schemas.BOUNDARY_ORDERS_PAYMENTS,
                "One captured payment matches the order amount and reference.",
                disposition=schemas.DISPOSITION_CONFIRMED,
                open_questions=("OQ-004",),
            )
            draft.expect(
                f"{capture.payment_id}-payments-settlements",
                schemas.BOUNDARY_PAYMENTS_SETTLEMENTS,
                "The capture has no settlement line and no settlement batch.",
                open_questions=("OQ-004",),
                note="Capture does not prove settlement.",
            )
        elif index == 3:
            chain = _chain(draft, index, with_bank=False)
            _expect_chain(draft, chain)
            draft.expect(
                f"{chain.batch.settlement_batch_id}-settlements-bank",
                schemas.BOUNDARY_SETTLEMENTS_BANK,
                "The settlement net payout has no bank credit.",
                open_questions=("OQ-004", "OQ-023"),
                note="Settlement does not prove bank receipt.",
            )
        else:
            _expect_chain(draft, _chain(draft, index))
    draft.notes.append(
        "Missing counterparts are declared as missing evidence only; no loss is declared."
    )


def _duplicates(config: GenerationConfig, definition: ScenarioDefinition, draft: _Draft) -> None:
    chains = []
    for index in range(1, config.order_count + 1):
        chain = _chain(draft, index)
        chains.append(chain)
        _expect_chain(draft, chain)
    first = chains[0]
    draft.duplicates.append(first.capture.payment_id)
    if first.bank is not None:
        draft.duplicates.append(first.bank.bank_transaction_id)
    draft.expect(
        f"{first.capture.payment_id}-payments-settlements-repeat",
        schemas.BOUNDARY_PAYMENTS_SETTLEMENTS,
        "The same capture row appears twice in the payment export.",
        open_questions=("OQ-004",),
        note="A repeated export row is a technical duplication observation, not a "
        "financial duplicate-event conclusion.",
    )
    draft.notes.append("Repeated rows are preserved as distinct raw rows.")


def _ambiguous_candidates(
    config: GenerationConfig, definition: ScenarioDefinition, draft: _Draft
) -> None:
    shared_amount = draft.amount(500, 3000)
    shared_day = draft.day(0)
    candidates: list[PaymentRecord] = []
    for index in (1, 2):
        order = draft.order(index, amount=shared_amount, created_day=shared_day)
        capture = draft.payment(
            index,
            event_type="capture",
            event_status="captured",
            amount=shared_amount,
            gateway_reference=f"GW-TXN-{index:05d}",
            timestamp=datetime.combine(shared_day, time(12, 0), tzinfo=UTC),
            merchant_order_reference=UNAVAILABLE,
        )
        candidates.append(capture)
        batch = draft.batch(
            index,
            settlement_date=shared_day + timedelta(days=1),
            captures=[(capture.gateway_reference, capture.event_amount)],
        )
        bank = draft.bank_credit(
            index,
            amount=batch.net_payout,
            posting_date=shared_day + timedelta(days=2),
            batch_id=batch.settlement_batch_id,
        )
        draft.linkages.append(
            LinkageEntry(
                relationship="settlement_to_bank",
                source_ids=(batch.settlement_batch_id,),
                target_ids=(bank.bank_transaction_id,),
            )
        )
        draft.expect(
            f"{order.order_id}-orders-payments",
            schemas.BOUNDARY_ORDERS_PAYMENTS,
            "Two captures share the amount and date, and neither carries a usable order reference.",
            disposition=schemas.DISPOSITION_AMBIGUOUS,
            open_questions=("OQ-004",),
            note="Candidate Set has two members and no candidate is selected.",
        )
        draft.expect(
            f"{capture.payment_id}-payments-settlements",
            schemas.BOUNDARY_PAYMENTS_SETTLEMENTS,
            "One settlement batch contains the capture.",
            disposition=schemas.DISPOSITION_CONFIRMED,
            open_questions=("OQ-004",),
        )
    draft.linkages.append(
        LinkageEntry(
            relationship="ambiguous_candidate_set",
            source_ids=tuple(capture.payment_id for capture in candidates),
            target_ids=(),
            note="Two plausible counterparts; no member is selected.",
        )
    )
    for index in range(3, config.order_count + 1):
        _expect_chain(draft, _chain(draft, index))


def _partial_captures(
    config: GenerationConfig, definition: ScenarioDefinition, draft: _Draft
) -> None:
    # Order 1: one order captured in two parts.
    amount = draft.amount(1000, 6000)
    order_day = draft.day(0)
    order = draft.order(1, amount=amount, created_day=order_day)
    first_part = quantize_amount(amount * Decimal("0.6"))
    second_part = quantize_amount(amount - first_part)
    splits = []
    for number, part in enumerate((first_part, second_part), start=1):
        capture = draft.payment(
            1,
            event_type="capture",
            event_status="captured",
            amount=part,
            gateway_reference=f"GW-TXN-00001-C{number}",
            timestamp=draft.moment(order_day + timedelta(days=number - 1)),
            merchant_order_reference=order.order_reference,
            suffix=f"-C{number}",
        )
        splits.append(capture)
    batch = draft.batch(
        1,
        settlement_date=order_day + timedelta(days=3),
        captures=[(capture.gateway_reference, capture.event_amount) for capture in splits],
    )
    bank = draft.bank_credit(
        1,
        amount=batch.net_payout,
        posting_date=order_day + timedelta(days=4),
        batch_id=batch.settlement_batch_id,
    )
    draft.linkages.append(
        LinkageEntry(
            relationship="captures_to_settlement",
            source_ids=tuple(capture.payment_id for capture in splits),
            target_ids=(batch.settlement_batch_id,),
        )
    )
    draft.linkages.append(
        LinkageEntry(
            relationship="settlement_to_bank",
            source_ids=(batch.settlement_batch_id,),
            target_ids=(bank.bank_transaction_id,),
        )
    )
    draft.expect(
        f"{order.order_id}-orders-payments",
        schemas.BOUNDARY_ORDERS_PAYMENTS,
        "Two partial captures together equal the order amount.",
        disposition=schemas.DISPOSITION_CONFIRMED,
        open_questions=("OQ-012", "OQ-004"),
        note="Partial-capture support remains provisional under OQ-012.",
    )
    draft.expect(
        f"{batch.settlement_batch_id}-payments-settlements",
        schemas.BOUNDARY_PAYMENTS_SETTLEMENTS,
        "Both partial captures appear in one settlement batch.",
        open_questions=("OQ-012", "OQ-004"),
    )

    # Order 2: single capture below the order amount.
    short_amount = draft.amount(800, 4000)
    short_day = draft.day(1)
    short_order = draft.order(2, amount=short_amount, created_day=short_day)
    short_capture = draft.payment(
        2,
        event_type="capture",
        event_status="captured",
        amount=quantize_amount(short_amount * Decimal("0.6")),
        gateway_reference="GW-TXN-00002",
        timestamp=draft.moment(short_day),
        merchant_order_reference=short_order.order_reference,
    )
    short_batch = draft.batch(
        2,
        settlement_date=short_day + timedelta(days=2),
        captures=[(short_capture.gateway_reference, short_capture.event_amount)],
    )
    short_bank = draft.bank_credit(
        2,
        amount=short_batch.net_payout,
        posting_date=short_day + timedelta(days=3),
        batch_id=short_batch.settlement_batch_id,
    )
    draft.linkages.append(
        LinkageEntry(
            relationship="capture_to_settlement",
            source_ids=(short_capture.payment_id,),
            target_ids=(short_batch.settlement_batch_id,),
        )
    )
    draft.linkages.append(
        LinkageEntry(
            relationship="settlement_to_bank",
            source_ids=(short_batch.settlement_batch_id,),
            target_ids=(short_bank.bank_transaction_id,),
        )
    )
    draft.expect(
        f"{short_order.order_id}-orders-payments",
        schemas.BOUNDARY_ORDERS_PAYMENTS,
        "The only capture for the order is less than the order amount.",
        open_questions=("OQ-012", "OQ-004"),
        note="Whether a partial capture is acceptable remains open; no loss is declared.",
    )

    # Order 3: full capture followed by a partial refund.
    refund_amount = draft.amount(1000, 5000)
    refund_day = draft.day(2)
    refund_order = draft.order(3, amount=refund_amount, created_day=refund_day)
    refund_capture = draft.payment(
        3,
        event_type="capture",
        event_status="captured",
        amount=refund_amount,
        gateway_reference="GW-TXN-00003",
        timestamp=draft.moment(refund_day),
        merchant_order_reference=refund_order.order_reference,
    )
    refunded = quantize_amount(refund_amount * Decimal("0.3"))
    refund = draft.payment(
        3,
        event_type="refund",
        event_status="refunded",
        amount=refunded,
        gateway_reference="GW-TXN-00003-R1",
        timestamp=draft.moment(refund_day + timedelta(days=1)),
        merchant_order_reference=refund_order.order_reference,
        suffix="-R1",
    )
    refund_batch = draft.batch(
        3,
        settlement_date=refund_day + timedelta(days=3),
        captures=[(refund_capture.gateway_reference, refund_capture.event_amount)],
        refunds=[(refund.gateway_reference, refund.event_amount)],
    )
    refund_bank = draft.bank_credit(
        3,
        amount=refund_batch.net_payout,
        posting_date=refund_day + timedelta(days=4),
        batch_id=refund_batch.settlement_batch_id,
    )
    draft.linkages.append(
        LinkageEntry(
            relationship="capture_to_settlement",
            source_ids=(refund_capture.payment_id, refund.payment_id),
            target_ids=(refund_batch.settlement_batch_id,),
        )
    )
    draft.linkages.append(
        LinkageEntry(
            relationship="settlement_to_bank",
            source_ids=(refund_batch.settlement_batch_id,),
            target_ids=(refund_bank.bank_transaction_id,),
        )
    )
    draft.expect(
        f"{refund_order.order_id}-orders-payments",
        schemas.BOUNDARY_ORDERS_PAYMENTS,
        "One capture equals the order amount and one refund follows it.",
        open_questions=("OQ-012", "OQ-004"),
        note="Refund scope remains open; the refund is not presented as a discrepancy.",
    )
    draft.expect(
        f"{refund_batch.settlement_batch_id}-payments-settlements",
        schemas.BOUNDARY_PAYMENTS_SETTLEMENTS,
        "The batch contains one capture line and one refund line.",
        open_questions=("OQ-012", "OQ-004"),
    )

    for index in range(4, config.order_count + 1):
        _expect_chain(draft, _chain(draft, index))
    draft.notes.append("Partial captures and refunds are provisional under OQ-012.")


def _settlement_fees(
    config: GenerationConfig, definition: ScenarioDefinition, draft: _Draft
) -> None:
    roles = ("documented_only", "documented_and_residual", "undocumented")
    for index in range(1, config.order_count + 1):
        role = roles[index - 1] if index <= len(roles) else None
        amount = draft.amount(500, 6000)
        order_day = draft.day(draft.rng.randint(0, 5))
        order = draft.order(index, amount=amount, created_day=order_day)
        capture = draft.payment(
            index,
            event_type="capture",
            event_status="captured",
            amount=amount,
            gateway_reference=f"GW-TXN-{index:05d}",
            timestamp=draft.moment(order_day),
            merchant_order_reference=order.order_reference,
        )
        settlement_day = order_day + timedelta(days=2)
        residual = Decimal("0.00")
        fee = None
        structural = "The batch net payout equals gross minus documented components."
        if role == "documented_and_residual":
            residual = draft.amount(5, 80)
            structural = (
                "The batch net payout equals gross minus a documented fee minus an "
                "unexplained residual."
            )
        elif role == "undocumented":
            fee = Decimal("0.00")
            residual = draft.amount(5, 80)
            structural = (
                "The batch net payout is less than gross and no documented component "
                "explains the difference."
            )
        batch = draft.batch(
            index,
            settlement_date=settlement_day,
            captures=[(capture.gateway_reference, capture.event_amount)],
            fee=fee,
            residual=residual,
        )
        bank = draft.bank_credit(
            index,
            amount=batch.net_payout,
            posting_date=settlement_day + timedelta(days=1),
            batch_id=batch.settlement_batch_id,
        )
        draft.linkages.append(
            LinkageEntry(
                relationship="settlement_to_bank",
                source_ids=(batch.settlement_batch_id,),
                target_ids=(bank.bank_transaction_id,),
            )
        )
        draft.expect(
            f"{order.order_id}-orders-payments",
            schemas.BOUNDARY_ORDERS_PAYMENTS,
            "One captured payment matches the order amount and reference.",
            disposition=schemas.DISPOSITION_CONFIRMED,
            open_questions=("OQ-004",),
        )
        draft.expect(
            f"{batch.settlement_batch_id}-payments-settlements",
            schemas.BOUNDARY_PAYMENTS_SETTLEMENTS,
            structural,
            open_questions=("OQ-012", "OQ-014"),
            note="Documented components and residuals are never presented as causes.",
        )
        draft.expect(
            f"{batch.settlement_batch_id}-settlements-bank",
            schemas.BOUNDARY_SETTLEMENTS_BANK,
            "One bank credit equals the batch net payout.",
            disposition=schemas.DISPOSITION_CONFIRMED,
            open_questions=("OQ-004",),
        )
    draft.notes.append("Fee amounts are declared placeholders; no fee rate is approved.")
    draft.notes.append("Fee and VAT scope remains open under OQ-012 and OQ-014.")


def _delayed_settlement(
    config: GenerationConfig, definition: ScenarioDefinition, draft: _Draft
) -> None:
    late_settlement = int(definition.parameters["late_settlement_days"])  # type: ignore[arg-type]
    late_posting = int(definition.parameters["late_posting_days"])  # type: ignore[arg-type]
    for index in range(1, config.order_count + 1):
        if index == 1:
            chain = _chain(draft, index, settlement_offset=late_settlement)
            draft.expect(
                f"{chain.batch.settlement_batch_id}-payments-settlements",
                schemas.BOUNDARY_PAYMENTS_SETTLEMENTS,
                f"The settlement date is {late_settlement} days after the capture date.",
                open_questions=("OQ-022", "OQ-023"),
                note="A timing observation only; no delay breach is classified.",
            )
            draft.expect(
                f"{chain.order.order_id}-orders-payments",
                schemas.BOUNDARY_ORDERS_PAYMENTS,
                "One captured payment matches the order amount and reference.",
                disposition=schemas.DISPOSITION_CONFIRMED,
                open_questions=("OQ-004",),
            )
            draft.expect(
                f"{chain.batch.settlement_batch_id}-settlements-bank",
                schemas.BOUNDARY_SETTLEMENTS_BANK,
                "One bank credit equals the settlement net payout.",
                disposition=schemas.DISPOSITION_CONFIRMED,
                open_questions=("OQ-004",),
            )
        elif index == 2:
            chain = _chain(draft, index, posting_offset=late_posting)
            draft.expect(
                f"{chain.batch.settlement_batch_id}-settlements-bank",
                schemas.BOUNDARY_SETTLEMENTS_BANK,
                f"The bank posting date is {late_posting} days after the settlement date.",
                open_questions=("OQ-022", "OQ-023"),
                note="A timing observation only; no delay breach is classified.",
            )
            draft.expect(
                f"{chain.order.order_id}-orders-payments",
                schemas.BOUNDARY_ORDERS_PAYMENTS,
                "One captured payment matches the order amount and reference.",
                disposition=schemas.DISPOSITION_CONFIRMED,
                open_questions=("OQ-004",),
            )
            draft.expect(
                f"{chain.capture.payment_id}-payments-settlements",
                schemas.BOUNDARY_PAYMENTS_SETTLEMENTS,
                "One settlement batch contains the capture.",
                disposition=schemas.DISPOSITION_CONFIRMED,
                open_questions=("OQ-004",),
            )
        else:
            _expect_chain(draft, _chain(draft, index))
    draft.notes.append("Timing observations are recorded; no cutoff or breach rule is applied.")


def _invalid_input(config: GenerationConfig, definition: ScenarioDefinition, draft: _Draft) -> None:
    for index in range(1, config.order_count + 1):
        _expect_chain(draft, _chain(draft, index))

    first_batch = draft.batches[0].settlement_batch_id
    draft.invalid_rows.extend(
        (
            InvalidRow(
                file_name=schemas.ORDERS_FILE,
                record_id="ORD-90001",
                values={
                    "order_id": "ORD-90001",
                    "order_reference": "NS-REF-90001",
                    "order_created_at": "2026-01-06T10:00:00Z",
                    "order_status": "confirmed",
                    "order_amount": "12O.50",
                    "currency": "EGP",
                },
                defect_kind="invalid_amount",
                description="The amount contains a letter instead of a digit.",
            ),
            InvalidRow(
                file_name=schemas.PAYMENTS_FILE,
                record_id="PAY-90001",
                values={
                    "payment_id": "PAY-90001",
                    "event_type": "capture",
                    "event_status": "captured",
                    "event_amount": "250.00",
                    "currency": "EGP",
                    "gateway_reference": "GW-TXN-90001",
                    "event_timestamp": "2026-13-45T99:00:00Z",
                    "merchant_order_reference": UNAVAILABLE,
                },
                defect_kind="invalid_timestamp",
                description="The timestamp is not a valid date.",
            ),
            InvalidRow(
                file_name=schemas.SETTLEMENTS_FILE,
                record_id="SET-BATCH-9001",
                values={
                    "settlement_batch_id": "SET-BATCH-9001",
                    "settlement_date": "2026-01-08",
                    "gross_amount": "400.00",
                    "documented_fee_amount": "6.00",
                    "documented_adjustment_amount": "0.00",
                    "unexplained_residual_amount": "0.00",
                    "net_payout": "394.00",
                    "currency": "USD",
                    "line_detail_available": "false",
                },
                defect_kind="invalid_currency",
                description="The currency is outside the EGP-only scope.",
            ),
            InvalidRow(
                file_name=schemas.SETTLEMENT_LINES_FILE,
                record_id="SET-BATCH-0001-L900",
                values={
                    "settlement_line_id": "SET-BATCH-0001-L900",
                    "settlement_batch_id": first_batch,
                    "gateway_reference": "",
                    "line_type": "capture",
                    "line_amount": "300.00",
                    "currency": "EGP",
                },
                defect_kind="missing_required_field",
                description="The gateway reference is absent.",
            ),
            InvalidRow(
                file_name=schemas.BANK_FILE,
                record_id="BNK-90001",
                values={
                    "bank_transaction_id": "BNK-90001",
                    "account_reference": ACCOUNT_REFERENCE,
                    "posted_amount": "394.00",
                    "currency": "EGP",
                    "direction": "credit",
                    "posting_date": "2026-02-30",
                    "value_date": "2026-02-30",
                    "bank_reference": UNAVAILABLE,
                    "narrative": "INWARD TRANSFER",
                },
                defect_kind="invalid_date",
                description="The posting date does not exist in the calendar.",
            ),
        )
    )
    draft.notes.append(
        "Invalid rows are preserved as supplied. No financial conclusion follows from them."
    )


_BUILDERS = {
    SCENARIO_NORMAL: _normal,
    SCENARIO_ONE_TO_MANY: _one_to_many,
    SCENARIO_MANY_TO_ONE: _many_to_one,
    SCENARIO_MISSING_COUNTERPARTS: _missing_counterparts,
    SCENARIO_DUPLICATES: _duplicates,
    SCENARIO_AMBIGUOUS_CANDIDATES: _ambiguous_candidates,
    SCENARIO_PARTIAL_CAPTURES: _partial_captures,
    SCENARIO_SETTLEMENT_FEES: _settlement_fees,
    SCENARIO_DELAYED_SETTLEMENT: _delayed_settlement,
    SCENARIO_INVALID_INPUT: _invalid_input,
}


def build_dataset(config: GenerationConfig) -> Dataset:
    """Build one dataset from the declared inputs.

    The same config returns the same records. A different seed returns different
    amounts and dates.
    """
    name = config.scenario.strip().lower()
    try:
        definition = get_scenario(name)
    except KeyError as exc:
        raise ConfigurationError(str(exc)) from exc
    if config.order_count < definition.min_orders:
        raise ConfigurationError(f"scenario {name!r} needs at least {definition.min_orders} orders")
    rng = random.Random(config.seed)
    draft = _Draft(config, rng)
    _BUILDERS[name](config, definition, draft)
    expected = ExpectedOutcomes(
        scenario=definition.name,
        scenario_version=definition.version,
        generator_version=GENERATOR_VERSION,
        seed=config.seed,
        units=tuple(draft.units),
        limitations=_limitations(definition),
        open_questions=definition.open_questions,
    )
    return Dataset(
        config=config,
        scenario=definition,
        orders=tuple(draft.orders),
        payments=tuple(draft.payments),
        settlement_batches=tuple(draft.batches),
        settlement_lines=tuple(draft.lines),
        bank_transactions=tuple(draft.bank),
        linkages=tuple(draft.linkages),
        invalid_rows=tuple(draft.invalid_rows),
        duplicates=tuple(draft.duplicates),
        expected=expected,
        notes=tuple(draft.notes) + _base_notes(),
    )


def _limitations(definition: ScenarioDefinition) -> tuple[str, ...]:
    return (
        "All data is synthetic case-study material for the fictional Northstar Commerce.",
        "Source file layouts are provisional; final structures await OQ-003 and OQ-005.",
        "Expected dispositions are provisional where matching rules remain open (OQ-004).",
        "No threshold, fee rate, timing tolerance, or financial conclusion is asserted.",
        f"Scenario maturity: {definition.maturity}.",
    )


def _base_notes() -> tuple[str, ...]:
    return (
        "Generator-side linkage and expected outcomes stay outside the source CSV files.",
        f"Declared placeholder gateway {GATEWAY_ID} and account {ACCOUNT_REFERENCE} are "
        "single values; gateway and account scope remains open (OQ-011).",
    )
