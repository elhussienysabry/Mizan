"""Drive the Northstar demonstration through the real Application API."""

from __future__ import annotations

import json
import os
import sys
import urllib.error
import urllib.request
from typing import Any

API_BASE = os.environ.get("MIZAN_DEMO_API", "http://127.0.0.1:8000").rstrip("/")
BOUNDARIES = ["orders_to_payments", "payments_to_gateway_settlements"]
CONTEXT = {
    "identity_definition": {
        "identity_definition_ref": "northstar-demo-identity-v1",
        "boundaries": [
            {
                "boundary": "orders_to_payments",
                "anchor_side": "first_stage",
                "anchor_member_role": "CanonicalOrder",
                "anchor_reference_category": "supplied_reference",
                "anchor_reference_field": "order_reference",
            },
            {
                "boundary": "payments_to_gateway_settlements",
                "anchor_side": "first_stage",
                "anchor_member_role": "CanonicalPaymentEvent",
                "anchor_reference_category": "supplied_reference",
                "anchor_reference_field": "gateway_reference",
            },
        ],
    },
    "boundary_evaluations": [
        {"boundary": "orders_to_payments", "complete": True},
        {"boundary": "payments_to_gateway_settlements", "complete": True},
    ],
}


def _request(method: str, path: str, payload: dict[str, Any] | None = None) -> Any:
    data = None if payload is None else json.dumps(payload).encode("utf-8")
    request = urllib.request.Request(
        f"{API_BASE}{path}",
        data=data,
        method=method,
        headers={"Content-Type": "application/json", "Accept": "application/json"},
    )
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            body = response.read().decode("utf-8")
            return json.loads(body) if body else {}
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8")
        raise RuntimeError(f"{method} {path} failed: {exc.code} {detail}") from exc


def _start_run(rule_version_id: str, ingestion: dict[str, Any], canonical_id: str) -> str:
    started = _request(
        "POST",
        "/matching-runs",
        {
            "snapshot_id": ingestion["snapshot_id"],
            "ingestion_run_id": ingestion["run_id"],
            "canonicalization_run_id": canonical_id,
            "rule_version_id": rule_version_id,
            "boundaries": BOUNDARIES,
        },
    )
    return str(started["matching_run_id"])


def main() -> int:
    ready = _request("GET", "/health/ready")
    if ready.get("status") != "ready":
        raise RuntimeError("API is not ready")

    ingestion = _request(
        "POST",
        "/ingestion/runs",
        {
            "source_directory": "northstar-week",
            "snapshot_reference": "northstar-demo-week",
        },
    )
    canonical = _request(
        "POST",
        "/canonicalization/runs",
        {"ingestion_run_id": ingestion["run_id"]},
    )
    rule = _request(
        "POST",
        "/matching-rule-versions",
        {
            "version_label": "northstar-demo-v1",
            "scopes": [
                {
                    "scope_id": "northstar-online-card",
                    "gateway_id": "northstar-gateway",
                    "bank_account_reference": "NS-ACC-OPERATING",
                    "source_files": [
                        {"supplied_file_name": "orders.csv", "source_category": "Orders"},
                        {
                            "supplied_file_name": "payments.csv",
                            "source_category": "Payment Transactions",
                        },
                        {
                            "supplied_file_name": "gateway_settlements.csv",
                            "source_category": "Gateway Settlements",
                        },
                        {
                            "supplied_file_name": "gateway_settlement_lines.csv",
                            "source_category": "Gateway Settlements",
                        },
                    ],
                }
            ],
        },
    )

    first_run = _start_run(rule["rule_version_id"], ingestion, canonical["canonicalization_run_id"])
    executed = _request("POST", f"/matching-runs/{first_run}/execute", {"finalize": False})
    packets = _request("GET", f"/matching-runs/{first_run}/evidence-packets?limit=50&offset=0")
    finalized = _request("POST", f"/matching-runs/{first_run}/finalize", {})
    analysis = _request("POST", f"/matching-runs/{first_run}/financial-analysis", {})
    conditions = analysis.get("conditions") or []
    exception = None
    if conditions:
        exception = _request(
            "POST",
            "/exceptions",
            {
                "matching_run_id": first_run,
                "condition_id": conditions[0]["condition_id"],
            },
        )

    _request("POST", f"/matching-runs/{first_run}/comparison-context", CONTEXT)
    second_run = _start_run(
        rule["rule_version_id"], ingestion, canonical["canonicalization_run_id"]
    )
    _request("POST", f"/matching-runs/{second_run}/execute", {"finalize": True})
    _request("POST", f"/matching-runs/{second_run}/financial-analysis", {})
    _request("POST", f"/matching-runs/{second_run}/comparison-context", CONTEXT)
    comparison = _request(
        "POST",
        "/comparisons",
        {
            "baseline_run_id": first_run,
            "target_run_id": second_run,
            "requested_boundaries": BOUNDARIES,
        },
    )
    operational = _request("GET", "/system/operational-status")
    summary = _request("GET", f"/matching-runs/{first_run}")
    report = {
        "ingestion_run_id": ingestion["run_id"],
        "canonicalization_run_id": canonical["canonicalization_run_id"],
        "canonicalization_status": canonical.get("run_status"),
        "first_matching_run_id": first_run,
        "execute_status": executed.get("run_status"),
        "final_status": finalized.get("run_status"),
        "confirmed_match_count": summary.get("confirmed_match_count"),
        "engine_evaluated_outcome_count": summary.get("engine_evaluated_outcome_count"),
        "evidence_packet_count": packets.get("pagination", {}).get("total"),
        "financial_condition_count": len(conditions),
        "exception_id": None if exception is None else exception["exception"]["exception_id"],
        "second_matching_run_id": second_run,
        "comparison_id": comparison.get("comparison_id"),
        "comparison_completion_state": comparison.get("completion_state")
        or comparison.get("comparability_state"),
        "open_matching_run_count": operational.get("open_matching_run_count"),
        "valid_records": ingestion.get("valid_records"),
        "invalid_records": ingestion.get("invalid_records"),
    }
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(str(exc), file=sys.stderr)
        raise SystemExit(1) from exc
