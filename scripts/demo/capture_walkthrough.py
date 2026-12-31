"""Capture a real CLI walkthrough against the isolated demonstration database."""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
CAPTURE_ROOT = PROJECT_ROOT / "demo" / "capture"
CLI = [sys.executable, "-m", "mizan.interfaces.cli.main"]
UUID_RE = re.compile(
    r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}",
    re.IGNORECASE,
)


def _env() -> dict[str, str]:
    env = os.environ.copy()
    env["PYTHONPATH"] = str(PROJECT_ROOT / "src")
    env["COLUMNS"] = "132"
    env["MIZAN_CLI_WIDTH"] = "132"
    env["DATABASE_URL"] = env.get(
        "MIZAN_DEMO_DATABASE_URL",
        "postgresql://mizan:mizanpass@localhost:5433/mizan_demo",
    )
    env["POSTGRES_DB"] = "mizan_demo"
    return env


def run_cli(args: list[str], name: str) -> str:
    completed = subprocess.run(
        [*CLI, *args],
        cwd=str(PROJECT_ROOT),
        env=_env(),
        check=False,
        capture_output=True,
        text=True,
    )
    output = (completed.stdout or "") + (completed.stderr or "")
    target = CAPTURE_ROOT / "cli" / f"{name}.txt"
    target.write_text(f"$ mizan {' '.join(args)}\n\n{output}", encoding="utf-8")
    if completed.returncode != 0:
        raise RuntimeError(f"{name} failed ({completed.returncode}): {output}")
    return output


def first_uuid(text: str) -> str:
    match = UUID_RE.search(text)
    if match is None:
        raise RuntimeError(f"no UUID found in:\n{text}")
    return match.group(0)


def stored_packet_id(matching_run_id: str) -> str:
    sys.path.insert(0, str(PROJECT_ROOT / "src"))
    from mizan.application.use_cases.query_evidence_packets import (
        ListEvidencePacketsRequest,
        ListEvidencePacketsUseCase,
    )
    from mizan.infrastructure.database.engine import dispose_engine, get_session_factory

    os.environ.update(
        {
            "DATABASE_URL": _env()["DATABASE_URL"],
            "POSTGRES_DB": "mizan_demo",
        }
    )
    dispose_engine()
    packets = ListEvidencePacketsUseCase(session_factory=get_session_factory()).execute(
        ListEvidencePacketsRequest(matching_run_id=__import__("uuid").UUID(matching_run_id))
    )
    dispose_engine()
    if not packets:
        raise RuntimeError("no evidence packets stored")
    return str(packets[0].evidence_packet_id)


def stored_amount_difference_condition_id(matching_run_id: str) -> str:
    sys.path.insert(0, str(PROJECT_ROOT / "src"))
    from mizan.application.use_cases.analyze_financial_discrepancies import (
        AnalyzeFinancialDiscrepanciesRequest,
        AnalyzeFinancialDiscrepanciesUseCase,
    )
    from mizan.infrastructure.database.engine import dispose_engine, get_session_factory

    os.environ.update(
        {
            "DATABASE_URL": _env()["DATABASE_URL"],
            "POSTGRES_DB": "mizan_demo",
        }
    )
    dispose_engine()
    analysis = AnalyzeFinancialDiscrepanciesUseCase(session_factory=get_session_factory()).execute(
        AnalyzeFinancialDiscrepanciesRequest(
            matching_run_id=__import__("uuid").UUID(matching_run_id)
        )
    )
    dispose_engine()
    for condition in analysis.conditions:
        if condition.category.value == "amount_difference_observed":
            return str(condition.condition_id)
    if not analysis.conditions:
        raise RuntimeError("no financial conditions stored")
    return str(analysis.conditions[0].condition_id)


def labeled_uuid(text: str, label: str) -> str:
    for line in text.splitlines():
        if label.lower() in line.lower():
            match = UUID_RE.search(line)
            if match:
                return match.group(0)
    return first_uuid(text)


def main() -> int:
    CAPTURE_ROOT.mkdir(parents=True, exist_ok=True)
    (CAPTURE_ROOT / "cli").mkdir(parents=True, exist_ok=True)
    source = PROJECT_ROOT / "data" / "demo" / "input" / "northstar-week"

    health = run_cli(["health"], "01-health")
    ingest = run_cli(
        ["ingest", str(source), "--snapshot-reference", "northstar-demo-week"],
        "02-ingest",
    )
    ingestion_run_id = labeled_uuid(ingest, "Run ID")
    snapshot_id = labeled_uuid(ingest, "Snapshot ID")
    run_cli(["ingestion", "show", ingestion_run_id], "03-ingestion-show")
    canonical = run_cli(
        ["canonicalize", "--ingestion-run-id", ingestion_run_id],
        "04-canonicalize",
    )
    canonicalization_run_id = labeled_uuid(canonical, "Canonicalization run ID")
    run_cli(["canonicalization", "show", canonicalization_run_id], "05-canonicalization-show")
    rule = run_cli(
        ["matching", "register-rule", "--version-label", "northstar-demo-v1"],
        "06-register-rule",
    )
    rule_version_id = labeled_uuid(rule, "Rule version")
    started = run_cli(
        [
            "matching",
            "start",
            "--snapshot-id",
            snapshot_id,
            "--ingestion-run-id",
            ingestion_run_id,
            "--canonicalization-run-id",
            canonicalization_run_id,
            "--rule-version-id",
            rule_version_id,
        ],
        "07-matching-start",
    )
    matching_run_id = labeled_uuid(started, "Run")
    run_cli(["matching", "execute", matching_run_id, "--no-finalize"], "08-matching-execute")
    run_cli(["matching", "show", matching_run_id], "09-matching-show-open")
    run_cli(["matching", "finalize", matching_run_id], "10-matching-finalize")
    matching_show = run_cli(["matching", "show", matching_run_id], "11-matching-show")
    run_cli(["evidence", "list", matching_run_id], "12-evidence-list")
    packet_id = stored_packet_id(matching_run_id)
    run_cli(
        [
            "evidence",
            "show",
            "--matching-run-id",
            matching_run_id,
            "--packet-id",
            packet_id,
        ],
        "13-evidence-show",
    )
    run_cli(["analyze", matching_run_id], "14-analyze")
    condition_id = stored_amount_difference_condition_id(matching_run_id)
    exception = run_cli(
        [
            "exceptions",
            "create",
            "--matching-run-id",
            matching_run_id,
            "--condition-id",
            condition_id,
        ],
        "15-exception-create",
    )
    exception_id = labeled_uuid(exception, "Exception")
    run_cli(["exceptions", "show", exception_id], "16-exception-show")
    run_cli(["compare", "record-context", matching_run_id], "17-compare-context")
    second = run_cli(
        [
            "matching",
            "start",
            "--snapshot-id",
            snapshot_id,
            "--ingestion-run-id",
            ingestion_run_id,
            "--canonicalization-run-id",
            canonicalization_run_id,
            "--rule-version-id",
            rule_version_id,
        ],
        "18-matching-start-second",
    )
    second_run_id = labeled_uuid(second, "Run")
    run_cli(["matching", "execute", second_run_id, "--finalize"], "19-matching-execute-second")
    run_cli(["analyze", second_run_id], "20-analyze-second")
    run_cli(["compare", "record-context", second_run_id], "21-compare-context-second")
    comparison = run_cli(
        [
            "compare",
            "request",
            "--baseline-run-id",
            matching_run_id,
            "--target-run-id",
            second_run_id,
        ],
        "22-compare-request",
    )
    comparison_id = labeled_uuid(comparison, "Comparison")
    run_cli(["compare", "show", comparison_id], "23-compare-show")
    run_cli(["health"], "24-health-after")

    metadata = {
        "ingestion_run_id": ingestion_run_id,
        "snapshot_id": snapshot_id,
        "canonicalization_run_id": canonicalization_run_id,
        "rule_version_id": rule_version_id,
        "matching_run_id": matching_run_id,
        "packet_id": packet_id,
        "condition_id": condition_id,
        "exception_id": exception_id,
        "second_run_id": second_run_id,
        "comparison_id": comparison_id,
        "health": health.splitlines()[:8],
        "matching_show_excerpt": matching_show.splitlines()[:24],
    }
    (CAPTURE_ROOT / "results.json").write_text(
        json.dumps(metadata, indent=2) + "\n",
        encoding="utf-8",
    )
    print(json.dumps(metadata, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
