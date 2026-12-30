"""Validation and source-file resolution for Phase 8.8 matching rules."""

from __future__ import annotations

import uuid
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation

from mizan.domain.matching.contracts import ReconciliationBoundary
from mizan.domain.matching.rules import (
    ExactKeyPair,
    MatchingRuleSet,
    MatchingRuleValidationError,
    MatchingScope,
    OrdersToPaymentsRule,
    PaymentsToSettlementsRule,
    ScopeSourceFile,
)

SUPPORTED_RULE_CONTRACT_VERSION = "1"
APPROVED_CURRENCY = "EGP"
APPROVED_TOLERANCE = Decimal("0.00")
APPROVED_DATE_WINDOW_DAYS = 0
SUPPORTED_SOURCE_CATEGORIES = (
    "Orders",
    "Payment Transactions",
    "Gateway Settlements",
)
REQUIRED_CATEGORIES_BY_BOUNDARY: dict[ReconciliationBoundary, tuple[str, ...]] = {
    ReconciliationBoundary.ORDERS_TO_PAYMENTS: (
        "Orders",
        "Payment Transactions",
    ),
    ReconciliationBoundary.PAYMENTS_TO_GATEWAY_SETTLEMENTS: (
        "Payment Transactions",
        "Gateway Settlements",
    ),
}


@dataclass(frozen=True)
class ResolvedMatchingScopes:
    """Validated scope identities and the exact source-file association."""

    scopes_by_id: dict[str, MatchingScope]
    scope_by_file_id: dict[uuid.UUID, str]


def build_matching_rule_payload(
    *,
    scopes: Sequence[Mapping[str, object]],
) -> dict[str, object]:
    """Build the strict approved Phase 8.8 matching rule payload."""
    payload_scopes: list[dict[str, object]] = []
    for scope in scopes:
        files = scope.get("source_files")
        if not isinstance(files, Sequence) or isinstance(files, str | bytes):
            raise MatchingRuleValidationError("scope source_files must be a sequence")
        file_payloads: list[dict[str, str]] = []
        for entry in files:
            if not isinstance(entry, Mapping):
                raise MatchingRuleValidationError("scope source file entries must be objects")
            file_payloads.append(
                {
                    "supplied_file_name": str(entry.get("supplied_file_name", "")),
                    "source_category": str(entry.get("source_category", "")),
                }
            )
        payload_scopes.append(
            {
                "scope_id": str(scope.get("scope_id", "")),
                "gateway_id": str(scope.get("gateway_id", "")),
                "bank_account_reference": str(scope.get("bank_account_reference", "")),
                "source_files": file_payloads,
            }
        )
    return {
        "scope": "matching",
        "contract_version": SUPPORTED_RULE_CONTRACT_VERSION,
        "currency": APPROVED_CURRENCY,
        "monetary_tolerance": str(APPROVED_TOLERANCE),
        "date_window_days": APPROVED_DATE_WINDOW_DAYS,
        "scopes": payload_scopes,
        "boundaries": {
            "orders_to_payments": {
                "key_pairs": [
                    {
                        "left_field": "order_reference",
                        "right_field": "merchant_order_reference",
                    }
                ],
                "order_eligible_statuses": ["confirmed", "fulfilled"],
                "order_ineligible_statuses": ["cancelled"],
                "payment_event_type": "capture",
                "payment_event_status": "captured",
            },
            "payments_to_gateway_settlements": {
                "key_pairs": [
                    {
                        "left_field": "gateway_reference",
                        "right_field": "gateway_reference",
                    }
                ],
                "payment_event_type": "capture",
                "payment_event_status": "captured",
                "line_type": "capture",
                "require_line_detail": True,
                "excluded_batch_components": [
                    "documented_adjustment_amount",
                    "unexplained_residual_amount",
                ],
            },
        },
    }


def _require_exact_keys(
    payload: Mapping[str, object],
    expected: set[str],
    label: str,
) -> None:
    keys = set(payload)
    if keys != expected:
        missing = sorted(expected - keys)
        extra = sorted(keys - expected)
        raise MatchingRuleValidationError(
            f"{label} must declare exactly {sorted(expected)}; "
            f"missing={missing}; unexpected={extra}"
        )


def _require_non_empty_text(value: object, label: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise MatchingRuleValidationError(f"{label} must be a non-empty string")
    return value.strip()


def _parse_key_pair(value: object, *, left: str, right: str, boundary: str) -> ExactKeyPair:
    if not isinstance(value, Sequence) or isinstance(value, str | bytes) or len(value) != 1:
        raise MatchingRuleValidationError(f"{boundary} must declare exactly one key pair")
    entry = value[0]
    if not isinstance(entry, Mapping):
        raise MatchingRuleValidationError(f"{boundary} key pair must be an object")
    _require_exact_keys(entry, {"left_field", "right_field"}, f"{boundary} key pair")
    if entry["left_field"] != left or entry["right_field"] != right:
        raise MatchingRuleValidationError(
            f"{boundary} must use the approved exact key {left} == {right}"
        )
    return ExactKeyPair(left_field=left, right_field=right)


def validate_matching_rule_payload(
    payload: Mapping[str, object],
    *,
    configuration_format_version: str,
) -> MatchingRuleSet:
    """Parse one immutable rule version; reject generic or relaxed payloads."""
    if not isinstance(payload, Mapping):
        raise MatchingRuleValidationError("matching rule definition_payload must be an object")
    if configuration_format_version != SUPPORTED_RULE_CONTRACT_VERSION:
        raise MatchingRuleValidationError(
            "matching rule configuration_format_version must be "
            f"{SUPPORTED_RULE_CONTRACT_VERSION!r}"
        )
    if payload.get("scope") != "matching":
        raise MatchingRuleValidationError(
            "rule version is not a matching rule configuration; scope must be 'matching'"
        )
    _require_exact_keys(
        payload,
        {
            "scope",
            "contract_version",
            "currency",
            "monetary_tolerance",
            "date_window_days",
            "scopes",
            "boundaries",
        },
        "matching rule payload",
    )
    if payload["contract_version"] != SUPPORTED_RULE_CONTRACT_VERSION:
        raise MatchingRuleValidationError("unsupported matching contract_version")
    if payload["currency"] != APPROVED_CURRENCY:
        raise MatchingRuleValidationError("matching rules must use approved currency EGP")
    tolerance_raw = payload["monetary_tolerance"]
    if not isinstance(tolerance_raw, str):
        raise MatchingRuleValidationError("monetary_tolerance must be a decimal string")
    try:
        tolerance = Decimal(tolerance_raw)
    except InvalidOperation as exc:
        raise MatchingRuleValidationError("monetary_tolerance is not a decimal") from exc
    if tolerance != APPROVED_TOLERANCE:
        raise MatchingRuleValidationError("monetary_tolerance must be the approved 0.00 EGP")
    if payload["date_window_days"] != APPROVED_DATE_WINDOW_DAYS:
        raise MatchingRuleValidationError("date_window_days must be the approved zero-day window")

    raw_scopes = payload["scopes"]
    if (
        not isinstance(raw_scopes, Sequence)
        or isinstance(raw_scopes, str | bytes)
        or not raw_scopes
    ):
        raise MatchingRuleValidationError("matching rules require at least one scope")

    scopes: list[MatchingScope] = []
    seen_scope_ids: set[str] = set()
    seen_scope_identities: set[tuple[str, str]] = set()
    seen_file_bindings: set[tuple[str, str]] = set()
    for index, raw_scope in enumerate(raw_scopes):
        if not isinstance(raw_scope, Mapping):
            raise MatchingRuleValidationError(f"scope[{index}] must be an object")
        _require_exact_keys(
            raw_scope,
            {"scope_id", "gateway_id", "bank_account_reference", "source_files"},
            f"scope[{index}]",
        )
        scope_id = _require_non_empty_text(raw_scope["scope_id"], f"scope[{index}].scope_id")
        gateway_id = _require_non_empty_text(raw_scope["gateway_id"], f"scope[{index}].gateway_id")
        account = _require_non_empty_text(
            raw_scope["bank_account_reference"],
            f"scope[{index}].bank_account_reference",
        )
        if scope_id in seen_scope_ids:
            raise MatchingRuleValidationError(f"duplicate scope_id: {scope_id}")
        seen_scope_ids.add(scope_id)
        identity = (gateway_id, account)
        if identity in seen_scope_identities:
            raise MatchingRuleValidationError(
                "each matching scope must identify one distinct gateway and bank account"
            )
        seen_scope_identities.add(identity)

        raw_files = raw_scope["source_files"]
        if (
            not isinstance(raw_files, Sequence)
            or isinstance(raw_files, str | bytes)
            or not raw_files
        ):
            raise MatchingRuleValidationError(f"scope {scope_id} requires source_files")
        files: list[ScopeSourceFile] = []
        for file_index, raw_file in enumerate(raw_files):
            if not isinstance(raw_file, Mapping):
                raise MatchingRuleValidationError(
                    f"scope {scope_id} source_files[{file_index}] must be an object"
                )
            _require_exact_keys(
                raw_file,
                {"supplied_file_name", "source_category"},
                f"scope {scope_id} source_files[{file_index}]",
            )
            file_name = _require_non_empty_text(
                raw_file["supplied_file_name"],
                f"scope {scope_id} source file name",
            )
            category = _require_non_empty_text(
                raw_file["source_category"],
                f"scope {scope_id} source category",
            )
            if category not in SUPPORTED_SOURCE_CATEGORIES:
                raise MatchingRuleValidationError(
                    f"scope {scope_id} binds unsupported source category {category!r}"
                )
            binding = (file_name, category)
            if binding in seen_file_bindings:
                raise MatchingRuleValidationError(
                    f"source file binding is repeated or cross-scope: {file_name} ({category})"
                )
            seen_file_bindings.add(binding)
            files.append(ScopeSourceFile(supplied_file_name=file_name, source_category=category))
        scopes.append(
            MatchingScope(
                scope_id=scope_id,
                gateway_id=gateway_id,
                bank_account_reference=account,
                source_files=tuple(files),
            )
        )

    raw_boundaries = payload["boundaries"]
    if not isinstance(raw_boundaries, Mapping):
        raise MatchingRuleValidationError("boundaries must be an object")
    _require_exact_keys(
        raw_boundaries,
        {"orders_to_payments", "payments_to_gateway_settlements"},
        "boundaries",
    )

    op = raw_boundaries["orders_to_payments"]
    if not isinstance(op, Mapping):
        raise MatchingRuleValidationError("orders_to_payments must be an object")
    _require_exact_keys(
        op,
        {
            "key_pairs",
            "order_eligible_statuses",
            "order_ineligible_statuses",
            "payment_event_type",
            "payment_event_status",
        },
        "orders_to_payments",
    )
    op_key = _parse_key_pair(
        op["key_pairs"],
        left="order_reference",
        right="merchant_order_reference",
        boundary="orders_to_payments",
    )
    if op["order_eligible_statuses"] != ["confirmed", "fulfilled"]:
        raise MatchingRuleValidationError(
            "orders_to_payments must use approved eligible statuses confirmed and fulfilled"
        )
    if op["order_ineligible_statuses"] != ["cancelled"]:
        raise MatchingRuleValidationError(
            "orders_to_payments must use approved ineligible status cancelled"
        )
    if op["payment_event_type"] != "capture" or op["payment_event_status"] != "captured":
        raise MatchingRuleValidationError(
            "orders_to_payments must use approved capture/captured payments only"
        )
    op_rule = OrdersToPaymentsRule(
        key_pair=op_key,
        order_eligible_statuses=("confirmed", "fulfilled"),
        order_ineligible_statuses=("cancelled",),
        payment_event_type="capture",
        payment_event_status="captured",
    )

    ps = raw_boundaries["payments_to_gateway_settlements"]
    if not isinstance(ps, Mapping):
        raise MatchingRuleValidationError("payments_to_gateway_settlements must be an object")
    _require_exact_keys(
        ps,
        {
            "key_pairs",
            "payment_event_type",
            "payment_event_status",
            "line_type",
            "require_line_detail",
            "excluded_batch_components",
        },
        "payments_to_gateway_settlements",
    )
    ps_key = _parse_key_pair(
        ps["key_pairs"],
        left="gateway_reference",
        right="gateway_reference",
        boundary="payments_to_gateway_settlements",
    )
    if ps["payment_event_type"] != "capture" or ps["payment_event_status"] != "captured":
        raise MatchingRuleValidationError(
            "payments_to_gateway_settlements must use approved capture/captured payments only"
        )
    if ps["line_type"] != "capture":
        raise MatchingRuleValidationError(
            "payments_to_gateway_settlements must use approved capture settlement lines only"
        )
    if ps["require_line_detail"] is not True:
        raise MatchingRuleValidationError(
            "payments_to_gateway_settlements requires settlement line detail"
        )
    if ps["excluded_batch_components"] != [
        "documented_adjustment_amount",
        "unexplained_residual_amount",
    ]:
        raise MatchingRuleValidationError(
            "payments_to_gateway_settlements must exclude approved batch adjustments "
            "and residuals"
        )
    ps_rule = PaymentsToSettlementsRule(
        key_pair=ps_key,
        payment_event_type="capture",
        payment_event_status="captured",
        line_type="capture",
        require_line_detail=True,
        excluded_batch_components=(
            "documented_adjustment_amount",
            "unexplained_residual_amount",
        ),
    )

    return MatchingRuleSet(
        contract_version=SUPPORTED_RULE_CONTRACT_VERSION,
        currency=APPROVED_CURRENCY,
        monetary_tolerance=APPROVED_TOLERANCE,
        date_window_days=APPROVED_DATE_WINDOW_DAYS,
        scopes=tuple(scopes),
        orders_to_payments=op_rule,
        payments_to_gateway_settlements=ps_rule,
    )


def resolve_matching_scopes(
    *,
    rule_set: MatchingRuleSet,
    snapshot_files: Sequence[object],
    declared_boundaries: Sequence[ReconciliationBoundary],
) -> ResolvedMatchingScopes:
    """Validate source-to-scope associations against the actual snapshot files."""
    required_categories: set[str] = set()
    for boundary in declared_boundaries:
        if boundary is ReconciliationBoundary.GATEWAY_SETTLEMENTS_TO_BANK_TRANSACTIONS:
            raise MatchingRuleValidationError(
                "Gateway Settlements ↔ Bank Transactions is deferred and cannot be evaluated"
            )
        categories = REQUIRED_CATEGORIES_BY_BOUNDARY.get(boundary)
        if categories is None:
            raise MatchingRuleValidationError(f"unsupported boundary: {boundary.value}")
        required_categories.update(categories)

    file_rows: list[tuple[uuid.UUID, str, str | None]] = []
    for file in snapshot_files:
        file_id = getattr(file, "file_id", None)
        name = getattr(file, "supplied_file_name", None)
        category = getattr(file, "source_category", None)
        if not isinstance(file_id, uuid.UUID) or not isinstance(name, str):
            raise MatchingRuleValidationError("snapshot file rows are invalid")
        file_rows.append((file_id, name, category))

    by_binding: dict[tuple[str, str], list[uuid.UUID]] = {}
    for file_id, name, category in file_rows:
        if category is None:
            continue
        by_binding.setdefault((name, category), []).append(file_id)

    for scope in rule_set.scopes:
        scope_categories = {entry.source_category for entry in scope.source_files}
        missing_categories = required_categories - scope_categories
        if missing_categories:
            raise MatchingRuleValidationError(
                f"scope {scope.scope_id} is missing source files for required categories "
                f"{sorted(missing_categories)}"
            )
        for entry in scope.source_files:
            matches = by_binding.get((entry.supplied_file_name, entry.source_category), [])
            if entry.source_category in required_categories:
                if len(matches) != 1:
                    raise MatchingRuleValidationError(
                        f"scope {scope.scope_id} must bind exactly one snapshot file named "
                        f"{entry.supplied_file_name!r} in category "
                        f"{entry.source_category!r}; found {len(matches)}"
                    )
            elif len(matches) > 1:
                raise MatchingRuleValidationError(
                    f"scope {scope.scope_id} binding for {entry.supplied_file_name!r} "
                    f"({entry.source_category}) matches more than one snapshot file"
                )

    bound_file_ids: dict[uuid.UUID, str] = {}
    for scope in rule_set.scopes:
        for entry in scope.source_files:
            matches = by_binding.get((entry.supplied_file_name, entry.source_category), [])
            # Required categories must exist. Bindings for a boundary not
            # declared by this run are mapped only when the file is present, so
            # they are not misreported later as unbound out-of-scope files.
            if not matches:
                continue
            file_id = matches[0]
            if file_id in bound_file_ids:
                raise MatchingRuleValidationError(
                    f"snapshot file {entry.supplied_file_name!r} is bound to more than one scope"
                )
            bound_file_ids[file_id] = scope.scope_id

    for file_id, name, category in file_rows:
        if category not in required_categories:
            continue
        if file_id not in bound_file_ids:
            raise MatchingRuleValidationError(
                f"snapshot file {name!r} ({category}) has no trusted scope binding in the "
                "matching rule version"
            )

    return ResolvedMatchingScopes(
        scopes_by_id=rule_set.scopes_by_id,
        scope_by_file_id=bound_file_ids,
    )


__all__ = [
    "ResolvedMatchingScopes",
    "SUPPORTED_RULE_CONTRACT_VERSION",
    "build_matching_rule_payload",
    "resolve_matching_scopes",
    "validate_matching_rule_payload",
]
