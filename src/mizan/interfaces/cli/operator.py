"""Operator CLI commands over existing application use cases."""

from __future__ import annotations

from typing import Annotated

import typer

from mizan.application.lifecycle import matching_run_is_terminal, open_run_notice
from mizan.application.use_cases.analyze_financial_discrepancies import (
    AnalyzeFinancialDiscrepanciesRequest,
    AnalyzeFinancialDiscrepanciesUseCase,
    DiscrepancyAnalysisError,
)
from mizan.application.use_cases.create_financial_exception import (
    CreateFinancialExceptionError,
    CreateFinancialExceptionRequest,
    CreateFinancialExceptionUseCase,
)
from mizan.application.use_cases.execute_matching_run import (
    ExecuteMatchingRunRequest,
    ExecuteMatchingRunUseCase,
    MatchingRunExecutionError,
)
from mizan.application.use_cases.finalize_matching_run import (
    FinalizeMatchingRunRequest,
    FinalizeMatchingRunUseCase,
    MatchingRunFinalizationError,
)
from mizan.application.use_cases.get_run_comparison import (
    GetRunComparisonRequest,
    GetRunComparisonUseCase,
    RunComparisonQueryError,
)
from mizan.application.use_cases.query_evidence_packets import (
    EvidencePacketQueryError,
    GetEvidencePacketRequest,
    GetEvidencePacketUseCase,
    ListEvidencePacketsRequest,
    ListEvidencePacketsUseCase,
)
from mizan.application.use_cases.query_financial_exceptions import (
    FinancialExceptionQueryError,
    GetFinancialExceptionRequest,
    GetFinancialExceptionUseCase,
    ListFinancialExceptionsRequest,
    ListFinancialExceptionsUseCase,
)
from mizan.application.use_cases.query_ingestion_run import (
    GetCanonicalizationRunRequest,
    GetCanonicalizationRunUseCase,
    GetIngestionRunRequest,
    GetIngestionRunUseCase,
    IngestionQueryError,
)
from mizan.application.use_cases.query_matching_run_result import (
    GetMatchingRunResultRequest,
    GetMatchingRunResultUseCase,
    MatchingRunResultQueryError,
)
from mizan.application.use_cases.query_operational_status import (
    GetOperationalStatusUseCase,
    OperationalStatusQueryError,
)
from mizan.application.use_cases.query_operator_catalogues import (
    ListMatchingRunsRequest,
    ListMatchingRunsUseCase,
)
from mizan.application.use_cases.record_comparison_context import (
    RecordComparisonContextError,
    RecordComparisonContextRequest,
    RecordComparisonContextUseCase,
)
from mizan.application.use_cases.register_matching_rule_version import (
    MatchingRuleScope,
    MatchingRuleScopeSourceFile,
    MatchingRuleVersionRegistrationError,
    RegisterMatchingRuleVersionRequest,
    RegisterMatchingRuleVersionUseCase,
)
from mizan.application.use_cases.request_run_comparison import (
    RequestRunComparisonRequest,
    RequestRunComparisonUseCase,
    RunComparisonError,
)
from mizan.application.use_cases.start_matching_run import (
    MatchingRunStartError,
    StartMatchingRunRequest,
    StartMatchingRunUseCase,
)
from mizan.domain.comparison.contracts import (
    AnchorReferenceCategory,
    BoundaryEvaluationStatus,
    BoundaryIdentityDeclaration,
    IdentityDefinition,
)
from mizan.domain.matching.contracts import (
    BoundaryDisposition,
    MemberSide,
    ProvenanceSource,
    ReconciliationBoundary,
)
from mizan.infrastructure.database.health import check_database_health
from mizan.interfaces.cli.presentation import (
    data_table,
    enum_text,
    format_decimal,
    heading,
    hint,
    kv_table,
    status_label,
    success,
)
from mizan.interfaces.cli.runtime import (
    SessionFactoryProvider,
    fail,
    finish_runtime,
    parse_uuid,
    resolve_factory,
)

SUPPORTED_BOUNDARIES = (
    ReconciliationBoundary.ORDERS_TO_PAYMENTS,
    ReconciliationBoundary.PAYMENTS_TO_GATEWAY_SETTLEMENTS,
)


def _parse_boundaries(values: list[str]) -> tuple[ReconciliationBoundary, ...]:
    if not values:
        fail("At least one --boundary is required.", code=2)
    parsed: list[ReconciliationBoundary] = []
    for value in values:
        try:
            boundary = ReconciliationBoundary(value)
        except ValueError:
            fail(f"Unsupported boundary: {value}", code=2)
        if boundary is ReconciliationBoundary.GATEWAY_SETTLEMENTS_TO_BANK_TRANSACTIONS:
            fail(
                "Gateway Settlements to Bank Transactions matching remains deferred.",
                code=2,
            )
        parsed.append(boundary)
    return tuple(parsed)


def register_operator_commands(
    app: typer.Typer,
    *,
    session_factory_provider: SessionFactoryProvider | None = None,
) -> None:
    """Attach operator commands to the root Typer app."""

    matching_app = typer.Typer(help="Create, execute, finalize, and inspect matching runs.")
    evidence_app = typer.Typer(help="Inspect stored evidence packets.")
    exceptions_app = typer.Typer(help="List, inspect, and create financial exceptions.")
    compare_app = typer.Typer(help="Record comparison context and compare finalized runs.")
    ingestion_app = typer.Typer(help="Inspect stored ingestion runs.")
    canonicalization_app = typer.Typer(help="Inspect stored canonicalization runs.")

    app.add_typer(matching_app, name="matching")
    app.add_typer(evidence_app, name="evidence")
    app.add_typer(exceptions_app, name="exceptions")
    app.add_typer(compare_app, name="compare")
    app.add_typer(ingestion_app, name="ingestion")
    app.add_typer(canonicalization_app, name="canonicalization")

    @app.command("health")
    def health() -> None:
        """Check database reachability and report open-run counts."""
        try:
            factory = resolve_factory(session_factory_provider)
            db = check_database_health(engine=factory.kw["bind"])
            heading("MIZAN / HEALTH")
            kv_table(
                [
                    ("Database", "Healthy" if db.healthy else "Unavailable"),
                    ("Detail", db.detail),
                ]
            )
            if not db.healthy:
                fail("The database is unavailable.")
            status = GetOperationalStatusUseCase(session_factory=factory).execute()
            kv_table(
                [
                    ("Open ingestion runs", status.open_ingestion_run_count),
                    ("Open canonicalization runs", status.open_canonicalization_run_count),
                    ("Open matching runs", status.open_matching_run_count),
                    ("Automatic retry", status.automatic_retry),
                    ("Automatic resume", status.automatic_resume),
                    ("Interrupted-run detection", status.interrupted_run_detection),
                ]
            )
            success("Health check completed.")
            hint("mizan matching list")
        except typer.Exit:
            raise
        except OperationalStatusQueryError as exc:
            fail(f"Health check failed [{exc.stage}]: {exc}")
        except Exception as exc:
            fail(f"Health check failed: {exc}")
        finally:
            finish_runtime(session_factory_provider)

    @ingestion_app.command("show")
    def ingestion_show(
        run_id: Annotated[str, typer.Argument(help="Ingestion run UUID.")],
    ) -> None:
        """Inspect one stored ingestion run."""
        parsed = parse_uuid(run_id, "run_id")
        try:
            factory = resolve_factory(session_factory_provider)
            result = GetIngestionRunUseCase(session_factory=factory).execute(
                GetIngestionRunRequest(run_id=parsed)
            )
        except IngestionQueryError as exc:
            fail(f"Ingestion inspection failed [{exc.stage}]: {exc}")
        finally:
            finish_runtime(session_factory_provider)
        heading("MIZAN / INGESTION RUN")
        kv_table(
            [
                ("Run", result.run.run_id),
                ("Snapshot", result.run.snapshot_id),
                ("Status", status_label(result.run.run_status)),
                ("Validation results", len(result.validation_results)),
                ("Technical conditions", len(result.technical_conditions)),
                ("Finalized at", result.run.finalized_at),
            ]
        )
        if result.technical_conditions:
            data_table(
                ["Code", "Stage", "Message"],
                [[item.code, item.stage, item.message] for item in result.technical_conditions],
            )
        success("Ingestion run inspected.")
        hint("mizan canonicalize --ingestion-run-id <uuid>")

    @ingestion_app.command("canonicalization")
    @canonicalization_app.command("show")
    def canonicalization_show(
        run_id: Annotated[str, typer.Argument(help="Canonicalization run UUID.")],
    ) -> None:
        """Inspect one stored canonicalization run."""
        parsed = parse_uuid(run_id, "run_id")
        try:
            factory = resolve_factory(session_factory_provider)
            result = GetCanonicalizationRunUseCase(session_factory=factory).execute(
                GetCanonicalizationRunRequest(canonicalization_run_id=parsed)
            )
        except IngestionQueryError as exc:
            fail(f"Canonicalization inspection failed [{exc.stage}]: {exc}")
        finally:
            finish_runtime(session_factory_provider)
        heading("MIZAN / CANONICALIZATION RUN")
        kv_table(
            [
                ("Run", result.run.canonicalization_run_id),
                ("Ingestion run", result.run.ingestion_run_id),
                ("Status", status_label(result.run.run_status)),
                ("Eligible records", result.counts.eligible_records),
                ("Successful records", result.counts.successful_records),
                ("Failed records", result.counts.failed_records),
                ("Canonical records", result.counts.canonical_records),
            ]
        )
        success("Canonicalization run inspected.")

    @matching_app.command("register-rule")
    def matching_register_rule(
        version_label: Annotated[str, typer.Option("--version-label")],
        scope_id: Annotated[str, typer.Option("--scope-id")] = "northstar-online-card",
        gateway_id: Annotated[str, typer.Option("--gateway-id")] = "northstar-gateway",
        bank_account_reference: Annotated[
            str, typer.Option("--bank-account-reference")
        ] = "NS-ACC-OPERATING",
    ) -> None:
        """Register one immutable matching rule version for the supported files."""
        try:
            factory = resolve_factory(session_factory_provider)
            result = RegisterMatchingRuleVersionUseCase(session_factory=factory).execute(
                RegisterMatchingRuleVersionRequest(
                    version_label=version_label,
                    scopes=(
                        MatchingRuleScope(
                            scope_id=scope_id,
                            gateway_id=gateway_id,
                            bank_account_reference=bank_account_reference,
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
        except MatchingRuleVersionRegistrationError as exc:
            fail(f"Rule registration failed [{exc.stage}]: {exc}")
        finally:
            finish_runtime(session_factory_provider)
        heading("MIZAN / MATCHING RULE")
        kv_table(
            [
                ("Rule version", result.rule_version_id),
                ("Label", result.version_label),
                ("Reused existing", result.reused_existing),
            ]
        )
        success("Matching rule version is stored.")
        hint("mizan matching start ...")

    @matching_app.command("start")
    def matching_start(
        snapshot_id: Annotated[str, typer.Option("--snapshot-id")],
        ingestion_run_id: Annotated[str, typer.Option("--ingestion-run-id")],
        canonicalization_run_id: Annotated[str, typer.Option("--canonicalization-run-id")],
        rule_version_id: Annotated[str, typer.Option("--rule-version-id")],
        boundary: Annotated[
            list[str] | None,
            typer.Option("--boundary", help="Supported boundary. Repeat for more than one."),
        ] = None,
    ) -> None:
        """Create one new RUNNING matching run. This is not idempotent."""
        boundaries = _parse_boundaries(
            boundary
            or [
                "orders_to_payments",
                "payments_to_gateway_settlements",
            ]
        )
        parsed_snapshot = parse_uuid(snapshot_id, "snapshot_id")
        parsed_ingestion = parse_uuid(ingestion_run_id, "ingestion_run_id")
        parsed_canonical = parse_uuid(canonicalization_run_id, "canonicalization_run_id")
        parsed_rule = parse_uuid(rule_version_id, "rule_version_id")
        try:
            factory = resolve_factory(session_factory_provider)
            result = StartMatchingRunUseCase(session_factory=factory).execute(
                StartMatchingRunRequest(
                    snapshot_id=parsed_snapshot,
                    ingestion_run_id=parsed_ingestion,
                    canonicalization_run_id=parsed_canonical,
                    rule_version_id=parsed_rule,
                    boundaries=boundaries,
                )
            )
        except MatchingRunStartError as exc:
            fail(f"Matching start failed [{exc.stage}]: {exc}")
        except Exception as exc:
            fail(f"Matching start failed: {exc}")
        finally:
            finish_runtime(session_factory_provider)
        heading("MIZAN / MATCHING RUN CREATED")
        kv_table(
            [
                ("Run", result.matching_run_id),
                ("Status", status_label(result.run_status)),
                ("Rule", result.rule_version_label),
                ("Boundaries", ", ".join(item.value for item in result.boundaries)),
            ]
        )
        notice = open_run_notice(
            terminal=matching_run_is_terminal(result.run_status, result.finalized_at)
        )
        if notice:
            typer.echo(notice)
        success("Matching run created. It is not a completed result.")
        hint(f"mizan matching execute {result.matching_run_id}")

    @matching_app.command("execute")
    def matching_execute(
        matching_run_id: Annotated[str, typer.Argument(help="Matching run UUID.")],
        finalize: Annotated[
            bool,
            typer.Option("--finalize/--no-finalize", help="Finalize after evaluation."),
        ] = False,
    ) -> None:
        """Evaluate matching. Default leaves the run Open until finalize."""
        parsed = parse_uuid(matching_run_id, "matching_run_id")
        try:
            factory = resolve_factory(session_factory_provider)
            result = ExecuteMatchingRunUseCase(session_factory=factory).execute(
                ExecuteMatchingRunRequest(matching_run_id=parsed, finalize=finalize)
            )
        except MatchingRunExecutionError as exc:
            fail(f"Matching execution failed [{exc.stage}]: {exc}")
        finally:
            finish_runtime(session_factory_provider)
        heading("MIZAN / MATCHING EXECUTION")
        kv_table(
            [
                ("Run", result.matching_run_id),
                ("Status", status_label(result.run_status)),
            ]
        )
        success("Matching evaluation completed.")
        if result.run_status == "RUNNING":
            hint(f"mizan matching finalize {result.matching_run_id}")
        else:
            hint(f"mizan matching show {result.matching_run_id}")

    @matching_app.command("finalize")
    def matching_finalize(
        matching_run_id: Annotated[str, typer.Argument(help="Matching run UUID.")],
    ) -> None:
        """Finalize one matching run after required evidence exists."""
        parsed = parse_uuid(matching_run_id, "matching_run_id")
        try:
            factory = resolve_factory(session_factory_provider)
            result = FinalizeMatchingRunUseCase(session_factory=factory).execute(
                FinalizeMatchingRunRequest(matching_run_id=parsed)
            )
        except MatchingRunFinalizationError as exc:
            fail(f"Matching finalization failed [{exc.stage}]: {exc}")
        finally:
            finish_runtime(session_factory_provider)
        heading("MIZAN / MATCHING FINALIZATION")
        kv_table(
            [
                ("Run", result.matching_run_id),
                ("Status", status_label(result.run_status)),
                ("Eligible units", result.eligible_units),
                ("Undetermined units", result.undetermined_units),
                ("Engine-evaluated eligible units", result.engine_evaluated_eligible_units),
                ("Caller-declared outcomes", result.caller_declared_outcomes),
            ]
        )
        success("Matching run finalized.")
        hint(f"mizan matching show {result.matching_run_id}")

    @matching_app.command("list")
    def matching_list(
        status: Annotated[str | None, typer.Option("--status")] = None,
    ) -> None:
        """List stored matching runs."""
        try:
            factory = resolve_factory(session_factory_provider)
            records = ListMatchingRunsUseCase(session_factory=factory).execute(
                ListMatchingRunsRequest(run_status=status)
            )
        except MatchingRunResultQueryError as exc:
            fail(f"Matching list failed [{exc.stage}]: {exc}")
        finally:
            finish_runtime(session_factory_provider)
        heading("MIZAN / MATCHING RUNS")
        data_table(
            ["Run", "Rule", "Snapshot", "Status"],
            [
                [
                    item.matching_run_id,
                    item.rule_version_label,
                    item.snapshot_reference or item.snapshot_id,
                    status_label(item.run_status),
                ]
                for item in records
            ],
        )
        success(f"{len(records)} matching run(s) listed.")

    @matching_app.command("show")
    def matching_show(
        matching_run_id: Annotated[str, typer.Argument(help="Matching run UUID.")],
    ) -> None:
        """Inspect stored matching results with provenance kept separate."""
        parsed = parse_uuid(matching_run_id, "matching_run_id")
        try:
            factory = resolve_factory(session_factory_provider)
            result = GetMatchingRunResultUseCase(session_factory=factory).execute(
                GetMatchingRunResultRequest(matching_run_id=parsed)
            )
            packets = ListEvidencePacketsUseCase(session_factory=factory).execute(
                ListEvidencePacketsRequest(matching_run_id=parsed)
            )
        except (MatchingRunResultQueryError, EvidencePacketQueryError) as exc:
            fail(f"Matching inspection failed [{getattr(exc, 'stage', 'query')}]: {exc}")
        finally:
            finish_runtime(session_factory_provider)
        engine_outcomes = [
            item
            for item in result.outcomes
            if item.disposition_provenance is ProvenanceSource.ENGINE_EVALUATED
        ]
        heading(
            "MIZAN / MATCHING RESULTS",
            "Confirmed matches count engine-evaluated outcomes only.",
        )
        kv_table(
            [
                ("Run", result.matching_run_id),
                ("Status", status_label(result.run_status)),
                ("Rule", result.rule_version_label),
            ]
        )
        data_table(
            ["Measure", "Value"],
            [
                ["Confirmed Matches", result.confirmed_match_count],
                [
                    "Ambiguous Candidates",
                    sum(
                        1
                        for item in engine_outcomes
                        if item.disposition is BoundaryDisposition.AMBIGUOUS_CANDIDATE
                    ),
                ],
                [
                    "Unmatched Records",
                    sum(
                        1
                        for item in engine_outcomes
                        if item.disposition is BoundaryDisposition.UNMATCHED_EXCEPTION
                    ),
                ],
                ["Engine-evaluated outcomes", result.engine_evaluated_outcome_count],
                ["Caller-declared outcomes", result.caller_declared_outcome_count],
                ["Recorded packets", len(packets)],
            ],
        )
        for index, item in enumerate(result.outcomes, start=1):
            kv_table(
                [
                    (f"Outcome {index}", enum_text(item.disposition)),
                    ("Provenance", enum_text(item.disposition_provenance)),
                    ("Boundary", enum_text(item.boundary)),
                    ("Reason", item.reason_code),
                ]
            )
        notice = open_run_notice(
            terminal=matching_run_is_terminal(result.run_status, result.finalized_at)
        )
        if notice:
            typer.echo(notice)
        success("Matching evaluation inspected.")
        hint(f"mizan evidence list {result.matching_run_id}")

    @evidence_app.command("list")
    def evidence_list(
        matching_run_id: Annotated[str, typer.Argument(help="Matching run UUID.")],
    ) -> None:
        """List stored evidence packets for one matching run."""
        parsed = parse_uuid(matching_run_id, "matching_run_id")
        try:
            factory = resolve_factory(session_factory_provider)
            packets = ListEvidencePacketsUseCase(session_factory=factory).execute(
                ListEvidencePacketsRequest(matching_run_id=parsed)
            )
        except EvidencePacketQueryError as exc:
            fail(f"Evidence listing failed [{exc.stage}]: {exc}")
        finally:
            finish_runtime(session_factory_provider)
        heading("MIZAN / EVIDENCE PACKETS")
        for index, item in enumerate(packets, start=1):
            kv_table(
                [
                    (f"Packet {index}", item.evidence_packet_id),
                    ("Outcome", item.boundary_outcome_id),
                    ("References", len(item.references)),
                    ("Markers", len(item.markers)),
                ]
            )
        success(f"{len(packets)} evidence packet(s) listed.")

    @evidence_app.command("show")
    def evidence_show(
        matching_run_id: Annotated[str, typer.Option("--matching-run-id")],
        packet_id: Annotated[str, typer.Option("--packet-id")],
    ) -> None:
        """Inspect one stored evidence packet."""
        try:
            factory = resolve_factory(session_factory_provider)
            packet = GetEvidencePacketUseCase(session_factory=factory).execute(
                GetEvidencePacketRequest(
                    matching_run_id=parse_uuid(matching_run_id, "matching_run_id"),
                    evidence_packet_id=parse_uuid(packet_id, "packet_id"),
                )
            )
        except EvidencePacketQueryError as exc:
            fail(f"Evidence inspection failed [{exc.stage}]: {exc}")
        finally:
            finish_runtime(session_factory_provider)
        heading("MIZAN / EVIDENCE PACKET")
        kv_table(
            [
                ("Packet", packet.evidence_packet_id),
                ("Run", packet.matching_run_id),
                ("Outcome", packet.boundary_outcome_id),
                ("References", len(packet.references)),
                ("Markers", len(packet.markers)),
            ]
        )
        data_table(
            ["Kind", "Location", "Context"],
            [
                [item.target_kind, item.cited_location, item.cited_value_context]
                for item in packet.references
            ],
        )
        if packet.markers:
            data_table(
                ["Marker", "Context"],
                [[item.marker_kind, item.marker_context] for item in packet.markers],
            )
        success("Evidence packet inspected.")

    @app.command("analyze")
    def analyze(
        matching_run_id: Annotated[str, typer.Argument(help="Finalized matching run UUID.")],
    ) -> None:
        """Analyze financial discrepancies for one finalized matching run."""
        parsed = parse_uuid(matching_run_id, "matching_run_id")
        try:
            factory = resolve_factory(session_factory_provider)
            result = AnalyzeFinancialDiscrepanciesUseCase(session_factory=factory).execute(
                AnalyzeFinancialDiscrepanciesRequest(matching_run_id=parsed)
            )
        except DiscrepancyAnalysisError as exc:
            fail(f"Financial analysis failed [{exc.stage}]: {exc}")
        finally:
            finish_runtime(session_factory_provider)
        heading("MIZAN / FINANCIAL ANALYSIS")
        kv_table(
            [
                ("Run", result.matching_run_id),
                ("Conditions", len(result.conditions)),
                ("Reused existing", result.reused_existing),
            ]
        )
        for index, condition in enumerate(result.conditions, start=1):
            amounts = "; ".join(
                f"{enum_text(amount.amount_role)}="
                f"{format_decimal(amount.amount_value)} {amount.currency}"
                if amount.amount_value is not None
                else f"{format_decimal(amount.amount_value)} {enum_text(amount.availability)}"
                for amount in condition.amounts
            )
            heading(f"Condition {index}")
            kv_table(
                [
                    ("Category", enum_text(condition.category)),
                    ("Unresolved", condition.unresolved_marker or "—"),
                    ("Amounts", amounts or "—"),
                    ("Condition", condition.condition_id),
                ]
            )
        success("Financial discrepancy analysis completed.")
        hint("mizan exceptions create --matching-run-id ... --condition-id ...")

    @exceptions_app.command("list")
    def exceptions_list(
        matching_run_id: Annotated[str | None, typer.Option("--matching-run-id")] = None,
    ) -> None:
        """List stored financial exceptions."""
        parsed = None if matching_run_id is None else parse_uuid(matching_run_id, "matching_run_id")
        try:
            factory = resolve_factory(session_factory_provider)
            result = ListFinancialExceptionsUseCase(session_factory=factory).execute(
                ListFinancialExceptionsRequest(matching_run_id=parsed)
            )
        except FinancialExceptionQueryError as exc:
            fail(f"Exception listing failed [{exc.stage}]: {exc}")
        finally:
            finish_runtime(session_factory_provider)
        heading("MIZAN / EXCEPTIONS")
        data_table(
            ["Exception", "Category", "Run"],
            [
                [item.exception_id, enum_text(item.condition_category), item.matching_run_id]
                for item in result.exceptions
            ],
        )
        success(f"{len(result.exceptions)} exception(s) listed.")

    @exceptions_app.command("show")
    def exceptions_show(
        exception_id: Annotated[str, typer.Argument(help="Exception UUID.")],
    ) -> None:
        """Inspect one stored exception and its creation history."""
        parsed = parse_uuid(exception_id, "exception_id")
        try:
            factory = resolve_factory(session_factory_provider)
            result = GetFinancialExceptionUseCase(session_factory=factory).execute(
                GetFinancialExceptionRequest(exception_id=parsed)
            )
        except FinancialExceptionQueryError as exc:
            fail(f"Exception inspection failed [{exc.stage}]: {exc}")
        finally:
            finish_runtime(session_factory_provider)
        heading("MIZAN / EXCEPTION")
        kv_table(
            [
                ("Exception", result.exception.exception_id),
                ("Run", result.exception.matching_run_id),
                ("Condition", result.exception.condition_id),
                ("Category", enum_text(result.exception.condition_category)),
                ("Evidence packet", result.exception.evidence_packet_id),
            ]
        )
        data_table(
            ["Event", "Recorded"],
            [[enum_text(item.event_kind), item.recorded_at] for item in result.history],
        )
        success("Exception inspected. Assignment and closure are not implemented.")

    @exceptions_app.command("create")
    def exceptions_create(
        matching_run_id: Annotated[str, typer.Option("--matching-run-id")],
        condition_id: Annotated[str, typer.Option("--condition-id")],
    ) -> None:
        """Create or reuse one exception from a stored financial condition."""
        try:
            factory = resolve_factory(session_factory_provider)
            result = CreateFinancialExceptionUseCase(session_factory=factory).execute(
                CreateFinancialExceptionRequest(
                    matching_run_id=parse_uuid(matching_run_id, "matching_run_id"),
                    condition_id=parse_uuid(condition_id, "condition_id"),
                )
            )
        except CreateFinancialExceptionError as exc:
            fail(f"Exception creation failed [{exc.stage}]: {exc}")
        finally:
            finish_runtime(session_factory_provider)
        heading("MIZAN / EXCEPTION CREATED")
        kv_table(
            [
                ("Exception", result.exception.exception_id),
                ("Reused existing", result.reused_existing),
                ("Category", enum_text(result.exception.condition_category)),
            ]
        )
        success("Exception recorded.")

    @compare_app.command("record-context")
    def compare_record_context(
        matching_run_id: Annotated[str, typer.Argument(help="Matching run UUID.")],
        identity_ref: Annotated[str, typer.Option("--identity-ref")] = "northstar-demo-identity-v1",
    ) -> None:
        """Record the Northstar identity declarations used by the demonstration."""
        parsed = parse_uuid(matching_run_id, "matching_run_id")
        identity = IdentityDefinition(
            identity_definition_ref=identity_ref,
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
        try:
            factory = resolve_factory(session_factory_provider)
            result = RecordComparisonContextUseCase(session_factory=factory).execute(
                RecordComparisonContextRequest(
                    matching_run_id=parsed,
                    identity_definition=identity,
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
        except RecordComparisonContextError as exc:
            fail(f"Comparison context failed [{exc.stage}]: {exc}")
        finally:
            finish_runtime(session_factory_provider)
        heading("MIZAN / COMPARISON CONTEXT")
        kv_table(
            [
                ("Run", result.matching_run_id),
                ("Identity", result.identity_definition.identity_definition_ref),
                ("Reused existing", result.reused_existing),
            ]
        )
        success("Comparison context recorded.")

    @compare_app.command("request")
    def compare_request(
        baseline_run_id: Annotated[str, typer.Option("--baseline-run-id")],
        target_run_id: Annotated[str, typer.Option("--target-run-id")],
        boundary: Annotated[list[str] | None, typer.Option("--boundary")] = None,
    ) -> None:
        """Compare two finalized matching runs."""
        boundaries = _parse_boundaries(
            boundary or ["orders_to_payments", "payments_to_gateway_settlements"]
        )
        try:
            factory = resolve_factory(session_factory_provider)
            result = RequestRunComparisonUseCase(session_factory=factory).execute(
                RequestRunComparisonRequest(
                    baseline_run_id=parse_uuid(baseline_run_id, "baseline_run_id"),
                    target_run_id=parse_uuid(target_run_id, "target_run_id"),
                    requested_boundaries=boundaries,
                )
            )
        except RunComparisonError as exc:
            fail(f"Comparison failed [{exc.stage}]: {exc}")
        finally:
            finish_runtime(session_factory_provider)
        comparison = result.comparison
        heading("MIZAN / RUN COMPARISON")
        kv_table(
            [
                ("Comparison", comparison.comparison_id),
                ("Completion", enum_text(comparison.completion_state)),
                ("Comparability", enum_text(comparison.comparability_state)),
                ("Has differences", comparison.has_differences),
                ("Reused existing", result.reused_existing),
            ]
        )
        if comparison.limitations:
            data_table(
                ["Limitation", "Message"],
                [[enum_text(item.code), item.message] for item in comparison.limitations],
            )
        success("Run comparison recorded.")

    @compare_app.command("show")
    def compare_show(
        comparison_id: Annotated[str, typer.Argument(help="Comparison UUID.")],
    ) -> None:
        """Inspect one stored comparison."""
        parsed = parse_uuid(comparison_id, "comparison_id")
        try:
            factory = resolve_factory(session_factory_provider)
            comparison = GetRunComparisonUseCase(session_factory=factory).execute(
                GetRunComparisonRequest(comparison_id=parsed)
            )
        except RunComparisonQueryError as exc:
            fail(f"Comparison inspection failed [{exc.stage}]: {exc}")
        finally:
            finish_runtime(session_factory_provider)
        heading("MIZAN / RUN COMPARISON")
        kv_table(
            [
                ("Comparison", comparison.comparison_id),
                ("Completion", enum_text(comparison.completion_state)),
                ("Comparability", enum_text(comparison.comparability_state)),
                ("Has differences", comparison.has_differences),
            ]
        )
        success("Comparison inspected.")
