"""CLI entry points for the isolated Northstar demonstration."""

from __future__ import annotations

import os
import sys
from pathlib import Path

import typer

from mizan.application.use_cases.analyze_financial_discrepancies import (
    AnalyzeFinancialDiscrepanciesRequest,
    AnalyzeFinancialDiscrepanciesUseCase,
)
from mizan.application.use_cases.canonicalize_ingestion_run import (
    CanonicalizeIngestionRunRequest,
    CanonicalizeIngestionRunUseCase,
)
from mizan.application.use_cases.create_financial_exception import (
    CreateFinancialExceptionRequest,
    CreateFinancialExceptionUseCase,
)
from mizan.application.use_cases.execute_matching_run import (
    ExecuteMatchingRunRequest,
    ExecuteMatchingRunUseCase,
)
from mizan.application.use_cases.finalize_matching_run import (
    FinalizeMatchingRunRequest,
    FinalizeMatchingRunUseCase,
)
from mizan.application.use_cases.ingest_directory import (
    IngestDirectoryRequest,
    IngestDirectoryUseCase,
)
from mizan.application.use_cases.query_evidence_packets import (
    ListEvidencePacketsRequest,
    ListEvidencePacketsUseCase,
)
from mizan.application.use_cases.query_matching_run_result import (
    GetMatchingRunResultRequest,
    GetMatchingRunResultUseCase,
)
from mizan.application.use_cases.query_operational_status import GetOperationalStatusUseCase
from mizan.application.use_cases.record_comparison_context import (
    RecordComparisonContextRequest,
    RecordComparisonContextUseCase,
)
from mizan.application.use_cases.register_matching_rule_version import (
    MatchingRuleScope,
    MatchingRuleScopeSourceFile,
    RegisterMatchingRuleVersionRequest,
    RegisterMatchingRuleVersionUseCase,
)
from mizan.application.use_cases.request_run_comparison import (
    RequestRunComparisonRequest,
    RequestRunComparisonUseCase,
)
from mizan.application.use_cases.start_matching_run import (
    StartMatchingRunRequest,
    StartMatchingRunUseCase,
)
from mizan.domain.comparison.contracts import (
    AnchorReferenceCategory,
    BoundaryEvaluationStatus,
    BoundaryIdentityDeclaration,
    IdentityDefinition,
)
from mizan.domain.matching.contracts import MemberSide, ReconciliationBoundary
from mizan.infrastructure.database.engine import dispose_engine, get_session_factory
from mizan.interfaces.cli.presentation import heading, hint, kv_table, success
from mizan.interfaces.cli.runtime import fail

PROJECT_ROOT = Path(__file__).resolve().parents[4]
DEMO_SOURCE = PROJECT_ROOT / "data" / "demo" / "input" / "northstar-week"
BOUNDARIES = (
    ReconciliationBoundary.ORDERS_TO_PAYMENTS,
    ReconciliationBoundary.PAYMENTS_TO_GATEWAY_SETTLEMENTS,
)


def _ensure_scripts_path() -> None:
    root = str(PROJECT_ROOT)
    if root not in sys.path:
        sys.path.insert(0, root)


def _use_demo_database() -> None:
    """Point this process at the isolated demonstration database."""
    _ensure_scripts_path()
    from scripts.demo.common import demo_settings

    settings = demo_settings()
    os.environ["DATABASE_URL"] = settings.sqlalchemy_url()
    os.environ["POSTGRES_DB"] = settings.database
    dispose_engine()


def _identity() -> IdentityDefinition:
    return IdentityDefinition(
        identity_definition_ref="northstar-demo-identity-v1",
        boundaries=(
            BoundaryIdentityDeclaration(
                boundary=ReconciliationBoundary.ORDERS_TO_PAYMENTS,
                anchor_side=MemberSide.FIRST_STAGE,
                anchor_member_role="CanonicalOrder",
                anchor_reference_category=AnchorReferenceCategory.SUPPLIED_REFERENCE,
                anchor_reference_field="order_reference",
            ),
            BoundaryIdentityDeclaration(
                boundary=ReconciliationBoundary.PAYMENTS_TO_GATEWAY_SETTLEMENTS,
                anchor_side=MemberSide.FIRST_STAGE,
                anchor_member_role="CanonicalPaymentEvent",
                anchor_reference_category=AnchorReferenceCategory.SUPPLIED_REFERENCE,
                anchor_reference_field="gateway_reference",
            ),
        ),
    )


def _record_context(factory, matching_run_id) -> None:
    RecordComparisonContextUseCase(session_factory=factory).execute(
        RecordComparisonContextRequest(
            matching_run_id=matching_run_id,
            identity_definition=_identity(),
            boundary_evaluations=(
                BoundaryEvaluationStatus(
                    boundary=ReconciliationBoundary.ORDERS_TO_PAYMENTS,
                    complete=True,
                ),
                BoundaryEvaluationStatus(
                    boundary=ReconciliationBoundary.PAYMENTS_TO_GATEWAY_SETTLEMENTS,
                    complete=True,
                ),
            ),
        )
    )


def register_demo_commands(app: typer.Typer) -> None:
    """Attach demonstration commands."""

    demo_app = typer.Typer(help="Prepare and run the isolated synthetic demonstration.")
    app.add_typer(demo_app, name="demo")

    @demo_app.command("setup")
    def demo_setup() -> None:
        """Create and migrate the isolated demonstration database."""
        _ensure_scripts_path()
        from scripts.demo.setup import main as setup_main

        try:
            code = setup_main()
        except Exception as exc:
            fail(f"Demo setup failed: {exc}")
        if code != 0:
            raise typer.Exit(code=code)
        hint("Run: mizan demo run")

    @demo_app.command("reset")
    def demo_reset() -> None:
        """Drop only the isolated demonstration database."""
        _ensure_scripts_path()
        from scripts.demo.reset import main as reset_main

        try:
            code = reset_main()
        except Exception as exc:
            fail(f"Demo reset failed: {exc}")
        if code != 0:
            raise typer.Exit(code=code)

    @demo_app.command("run")
    def demo_run() -> None:
        """Execute the Northstar demonstration through application use cases."""
        if not DEMO_SOURCE.is_dir():
            fail(f"Demo source directory is missing: {DEMO_SOURCE}", code=2)
        try:
            _use_demo_database()
            factory = get_session_factory()
            heading("MIZAN / DEMO", "Synthetic Northstar Commerce workflow")
            typer.echo("Ingesting northstar-week...")
            ingestion = IngestDirectoryUseCase(session_factory=factory).execute(
                IngestDirectoryRequest(
                    source_directory=DEMO_SOURCE,
                    snapshot_reference="northstar-demo-week",
                )
            )
            kv_table(
                [
                    ("Ingestion run", ingestion.run_id),
                    ("Valid records", ingestion.valid_records),
                    ("Invalid records", ingestion.invalid_records),
                    ("Technical issues", ingestion.technical_issue_count),
                ]
            )
            typer.echo("Canonicalizing eligible records...")
            canonical = CanonicalizeIngestionRunUseCase(session_factory=factory).execute(
                CanonicalizeIngestionRunRequest(ingestion_run_id=ingestion.run_id)
            )
            kv_table(
                [
                    ("Canonicalization run", canonical.canonicalization_run_id),
                    ("Status", canonical.run_status),
                    ("Canonical records", canonical.canonical_records),
                ]
            )
            typer.echo("Registering matching rule and starting the first run...")
            rule = RegisterMatchingRuleVersionUseCase(session_factory=factory).execute(
                RegisterMatchingRuleVersionRequest(
                    version_label="northstar-demo-v1",
                    scopes=(
                        MatchingRuleScope(
                            scope_id="northstar-online-card",
                            gateway_id="northstar-gateway",
                            bank_account_reference="NS-ACC-OPERATING",
                            source_files=(
                                MatchingRuleScopeSourceFile("orders.csv", "Orders"),
                                MatchingRuleScopeSourceFile("payments.csv", "Payment Transactions"),
                                MatchingRuleScopeSourceFile(
                                    "gateway_settlements.csv", "Gateway Settlements"
                                ),
                                MatchingRuleScopeSourceFile(
                                    "gateway_settlement_lines.csv", "Gateway Settlements"
                                ),
                            ),
                        ),
                    ),
                )
            )
            first = StartMatchingRunUseCase(session_factory=factory).execute(
                StartMatchingRunRequest(
                    snapshot_id=ingestion.snapshot_id,
                    ingestion_run_id=ingestion.run_id,
                    canonicalization_run_id=canonical.canonicalization_run_id,
                    rule_version_id=rule.rule_version_id,
                    boundaries=BOUNDARIES,
                )
            )
            executed = ExecuteMatchingRunUseCase(session_factory=factory).execute(
                ExecuteMatchingRunRequest(matching_run_id=first.matching_run_id, finalize=False)
            )
            kv_table(
                [
                    ("First matching run", first.matching_run_id),
                    ("Status after execute", executed.run_status),
                ]
            )
            typer.echo("Finalizing the first run and analyzing financial conditions...")
            finalized = FinalizeMatchingRunUseCase(session_factory=factory).execute(
                FinalizeMatchingRunRequest(matching_run_id=first.matching_run_id)
            )
            analysis = AnalyzeFinancialDiscrepanciesUseCase(session_factory=factory).execute(
                AnalyzeFinancialDiscrepanciesRequest(matching_run_id=first.matching_run_id)
            )
            exception = None
            selected = next(
                (
                    item
                    for item in analysis.conditions
                    if item.category.value == "amount_difference_observed"
                ),
                analysis.conditions[0] if analysis.conditions else None,
            )
            if selected is not None:
                exception = CreateFinancialExceptionUseCase(session_factory=factory).execute(
                    CreateFinancialExceptionRequest(
                        matching_run_id=first.matching_run_id,
                        condition_id=selected.condition_id,
                    )
                )
            _record_context(factory, first.matching_run_id)
            typer.echo("Executing the second matching run and requesting comparison...")
            second = StartMatchingRunUseCase(session_factory=factory).execute(
                StartMatchingRunRequest(
                    snapshot_id=ingestion.snapshot_id,
                    ingestion_run_id=ingestion.run_id,
                    canonicalization_run_id=canonical.canonicalization_run_id,
                    rule_version_id=rule.rule_version_id,
                    boundaries=BOUNDARIES,
                )
            )
            ExecuteMatchingRunUseCase(session_factory=factory).execute(
                ExecuteMatchingRunRequest(matching_run_id=second.matching_run_id, finalize=True)
            )
            AnalyzeFinancialDiscrepanciesUseCase(session_factory=factory).execute(
                AnalyzeFinancialDiscrepanciesRequest(matching_run_id=second.matching_run_id)
            )
            _record_context(factory, second.matching_run_id)
            comparison = RequestRunComparisonUseCase(session_factory=factory).execute(
                RequestRunComparisonRequest(
                    baseline_run_id=first.matching_run_id,
                    target_run_id=second.matching_run_id,
                    requested_boundaries=BOUNDARIES,
                )
            )
            summary = GetMatchingRunResultUseCase(session_factory=factory).execute(
                GetMatchingRunResultRequest(matching_run_id=first.matching_run_id)
            )
            packets = ListEvidencePacketsUseCase(session_factory=factory).execute(
                ListEvidencePacketsRequest(matching_run_id=first.matching_run_id)
            )
            operational = GetOperationalStatusUseCase(session_factory=factory).execute()
            heading("MIZAN / DEMO RESULTS")
            kv_table(
                [
                    ("First matching run", first.matching_run_id),
                    ("Final status", finalized.run_status),
                    ("Confirmed matches", summary.confirmed_match_count),
                    ("Engine-evaluated outcomes", summary.engine_evaluated_outcome_count),
                    ("Evidence packets", len(packets)),
                    ("Financial conditions", len(analysis.conditions)),
                    (
                        "Exception",
                        None if exception is None else exception.exception.exception_id,
                    ),
                    ("Second matching run", second.matching_run_id),
                    ("Comparison", comparison.comparison.comparison_id),
                    ("Comparison completion", comparison.comparison.completion_state.value),
                    ("Open matching runs", operational.open_matching_run_count),
                ]
            )
            success("Demonstration workflow completed from real application use cases.")
            hint("Open the Web UI against the same mizan_demo database.")
        except typer.Exit:
            raise
        except Exception as exc:
            fail(f"Demo run failed: {exc}")
        finally:
            dispose_engine()
