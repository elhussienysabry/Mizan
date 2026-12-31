import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useMemo, useState } from "react";
import { AmountText } from "@/components/finance/AmountText";
import { ProvenanceBadge } from "@/components/finance/ProvenanceBadge";
import { RunSelector } from "@/components/selectors/catalogue-selectors";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { ConfirmDialog } from "@/components/ui/confirm-dialog";
import { KeyValue } from "@/components/ui/fields";
import { TechnicalDetailsDisclosure } from "@/components/ui/technical-details";
import { PageHeader } from "@/components/ui/page-header";
import { PaginationBar } from "@/components/ui/pagination";
import { StatusBadge } from "@/components/ui/status-badge";
import { DataTable, Td } from "@/components/ui/table";
import { EmptyState, ErrorState, LoadingState, Notice, SuccessBanner } from "@/components/ui/states";
import { MotionPage } from "@/components/ui/motion-page";
import { usePage } from "@/hooks/usePage";
import { useSearchSelection } from "@/hooks/useSearchSelection";
import { api } from "@/lib/api/endpoints";
import { formatApiError } from "@/lib/api/errors";
import { isUuid } from "@/lib/ids";
import { boundaryLabel, financialCategoryLabel, formatWhen } from "@/lib/labels";
import { isMatchingRunFinalized } from "@/lib/lifecycle";
import { queryKeys } from "@/lib/query-keys";
import { rememberId } from "@/lib/recent-ids";
import { useToast } from "@/components/ui/toast-context";

export function ResultsPage() {
  const queryClient = useQueryClient();
  const { push } = useToast();
  const [runId, setRunId] = useSearchSelection("run");
  const [confirmAnalyze, setConfirmAnalyze] = useState(false);
  const [packetId, setPacketId] = useState("");
  const outcomePage = usePage();
  const unitPage = usePage();
  const conditionPage = usePage();
  const packetPage = usePage();

  const resultQuery = useQuery({
    queryKey: queryKeys.matchingResult(runId),
    queryFn: ({ signal }) => api.getMatchingRunResult(runId, signal),
    enabled: isUuid(runId),
  });
  const outcomesQuery = useQuery({
    queryKey: queryKeys.matchingOutcomes(runId, outcomePage.offset),
    queryFn: ({ signal }) =>
      api.listOutcomes(runId, { limit: outcomePage.limit, offset: outcomePage.offset }, signal),
    enabled: isUuid(runId),
  });
  const unitsQuery = useQuery({
    queryKey: queryKeys.matchingUnits(runId, unitPage.offset),
    queryFn: ({ signal }) =>
      api.listUnits(runId, { limit: unitPage.limit, offset: unitPage.offset }, signal),
    enabled: isUuid(runId),
  });
  const conditionsQuery = useQuery({
    queryKey: queryKeys.financialConditions(runId, conditionPage.offset),
    queryFn: ({ signal }) =>
      api.listFinancialConditions(
        runId,
        { limit: conditionPage.limit, offset: conditionPage.offset },
        signal,
      ),
    enabled: isUuid(runId),
  });
  const packetsQuery = useQuery({
    queryKey: queryKeys.evidencePackets(runId, packetPage.offset),
    queryFn: ({ signal }) =>
      api.listEvidencePackets(runId, { limit: packetPage.limit, offset: packetPage.offset }, signal),
    enabled: isUuid(runId),
  });
  const packetQuery = useQuery({
    queryKey: queryKeys.evidencePacket(runId, packetId),
    queryFn: ({ signal }) => api.getEvidencePacket(runId, packetId, signal),
    enabled: isUuid(runId) && isUuid(packetId),
  });
  const analyze = useMutation({
    mutationFn: () => api.analyzeFinancials(runId),
    onSuccess: async () => {
      push("Financial analysis recorded for this run.");
      await queryClient.invalidateQueries({ queryKey: queryKeys.matchingResult(runId) });
      await queryClient.invalidateQueries({ queryKey: ["matching", "financial", runId] });
    },
    onError: (error) => {
      push(formatApiError(error), "danger");
    },
  });

  const engineOutcomes = useMemo(
    () => outcomesQuery.data?.items.filter((item) => item.disposition_provenance === "engine_evaluated") ?? [],
    [outcomesQuery.data],
  );
  const declaredOutcomes = useMemo(
    () => outcomesQuery.data?.items.filter((item) => item.disposition_provenance === "caller_declared") ?? [],
    [outcomesQuery.data],
  );

  const finalized = resultQuery.data
    ? isMatchingRunFinalized(resultQuery.data.run.run_status, resultQuery.data.run.finalized_at)
    : false;

  return (
    <MotionPage className="grid min-w-0 gap-4">
      <PageHeader
        kicker="Boundary outcomes"
        title="Results"
        description="Inspect eligibility, disposition, provenance, financial conditions, and technical conditions as separate dimensions."
        crumbs={[{ label: "Overview", to: "/" }, { label: "Results" }]}
      />
      <RunSelector
        value={runId}
        onChange={(id) => {
          setRunId(id);
          if (id) rememberId("matching", id);
          outcomePage.reset();
          unitPage.reset();
          conditionPage.reset();
          packetPage.reset();
          setPacketId("");
        }}
      />

      {!runId ? <EmptyState title="Select a matching run to load results" /> : null}
      {resultQuery.isLoading ? <LoadingState label="Loading matching result" /> : null}
      {resultQuery.isError ? <ErrorState message={formatApiError(resultQuery.error)} onRetry={() => void resultQuery.refetch()} /> : null}

      {resultQuery.data ? (
        <>
          <Card title="Run summary">
            {resultQuery.data.run.open_run_notice ? (
              <Notice>{resultQuery.data.run.open_run_notice}</Notice>
            ) : null}
            <dl className="grid gap-3 md:grid-cols-3">
              <KeyValue label="Status" value={<StatusBadge value={resultQuery.data.run.run_status} />} />
              <KeyValue label="Engine-evaluated outcomes" value={String(resultQuery.data.run.engine_evaluated_outcome_count)} />
              <KeyValue label="Caller-declared outcomes" value={String(resultQuery.data.run.caller_declared_outcome_count)} />
              <KeyValue
                label="Confirmed matches"
                value={`${resultQuery.data.run.confirmed_match_count} (engine-evaluated Confirmed Match only)`}
              />
              <KeyValue label="Rule version" value={resultQuery.data.run.rule_version_label} />
            </dl>
            <div className="mt-3">
              <TechnicalDetailsDisclosure>
                <p>Matching run: {resultQuery.data.run.matching_run_id}</p>
                <p>Snapshot: {resultQuery.data.run.snapshot_id}</p>
                <p>Canonicalization: {resultQuery.data.run.canonicalization_run_id}</p>
              </TechnicalDetailsDisclosure>
            </div>
          </Card>

          <Card title="Eligibility by boundary">
            {Object.keys(resultQuery.data.eligibility_counts).length === 0 ? (
              <EmptyState title="No eligibility counts recorded" />
            ) : (
              <DataTable
                headers={["Boundary", "Eligible", "Ineligible", "Undetermined"]}
                numericColumns={[1, 2, 3]}
              >
                {Object.entries(resultQuery.data.eligibility_counts).map(([boundary, counts]) => (
                  <tr key={boundary}>
                    <Td>{boundaryLabel(boundary)}</Td>
                    <Td numeric>{String(counts.Eligible ?? 0)}</Td>
                    <Td numeric>{String(counts.Ineligible ?? 0)}</Td>
                    <Td numeric>{String(counts.Undetermined ?? 0)}</Td>
                  </tr>
                ))}
              </DataTable>
            )}
          </Card>
        </>
      ) : null}

      {isUuid(runId) ? (
        <>
          <Card title="Comparison units">
            {unitsQuery.isLoading ? <LoadingState /> : null}
            {unitsQuery.isError ? <ErrorState message={formatApiError(unitsQuery.error)} /> : null}
            {unitsQuery.data?.items.length === 0 ? <EmptyState title="No comparison units on this page" /> : null}
            {unitsQuery.data && unitsQuery.data.items.length > 0 ? (
              <>
                <DataTable headers={["Members", "Boundary", "Eligibility", "Composition"]}>
                  {unitsQuery.data.items.map((unit) => (
                    <tr key={unit.comparison_unit_id}>
                      <Td>
                        {unit.members
                          .map((member) => `${member.side}: ${member.canonical_record_type}`)
                          .join("; ") || "Members not recorded"}
                      </Td>
                      <Td>{boundaryLabel(unit.boundary)}</Td>
                      <Td>{unit.eligibility}</Td>
                      <Td>{unit.composition}</Td>
                    </tr>
                  ))}
                </DataTable>
                <PaginationBar
                  pagination={unitsQuery.data.pagination}
                  onPrevious={unitPage.previous}
                  onNext={() => unitPage.next(unitsQuery.data.pagination.total)}
                />
              </>
            ) : null}
          </Card>

          <Card title="Engine-evaluated outcomes">
            <Notice>
              Confirmed Match counts include engine-evaluated outcomes only. Caller-declared
              outcomes are listed separately and are never counted as engine matches.
            </Notice>
            {outcomesQuery.isLoading ? <LoadingState /> : null}
            {outcomesQuery.isError ? <ErrorState message={formatApiError(outcomesQuery.error)} /> : null}
            {engineOutcomes.length === 0 ? (
              <EmptyState title="No engine-evaluated outcomes on this page" />
            ) : (
              <OutcomeTable items={engineOutcomes} onSelectPacket={setPacketId} />
            )}
          </Card>

          <Card title="Caller-declared outcomes">
            {declaredOutcomes.length === 0 ? (
              <EmptyState title="No caller-declared outcomes on this page" />
            ) : (
              <OutcomeTable items={declaredOutcomes} onSelectPacket={setPacketId} />
            )}
            {outcomesQuery.data ? (
              <PaginationBar
                pagination={outcomesQuery.data.pagination}
                onPrevious={outcomePage.previous}
                onNext={() => outcomePage.next(outcomesQuery.data.pagination.total)}
              />
            ) : null}
          </Card>

          <Card
            title="Financial conditions"
            actions={
              <Button disabled={!finalized} onClick={() => setConfirmAnalyze(true)}>
                Run financial analysis
              </Button>
            }
          >
            {!finalized ? (
              <p className="mb-3 text-sm text-muted">Financial analysis requires a finalized matching run.</p>
            ) : null}
            {analyze.isError ? <ErrorState message={formatApiError(analyze.error)} /> : null}
            {analyze.data ? (
              <SuccessBanner>
                Analysis{" "}
                {analyze.data.reused_existing ? "reused existing conditions" : "completed"}. Conditions
                returned: {analyze.data.conditions.length}.
              </SuccessBanner>
            ) : null}
            {conditionsQuery.isError ? <ErrorState message={formatApiError(conditionsQuery.error)} /> : null}
            {conditionsQuery.data?.items.length === 0 ? (
              <EmptyState title="No financial conditions on this page" />
            ) : null}
            {conditionsQuery.data && conditionsQuery.data.items.length > 0 ? (
              <>
                <DataTable headers={["Category", "Unresolved marker", "Amounts"]}>
                  {conditionsQuery.data.items.map((condition) => (
                    <tr key={condition.condition_id}>
                      <Td>{financialCategoryLabel(condition.category)}</Td>
                      <Td>{condition.unresolved_marker ?? "—"}</Td>
                      <Td>
                        <ul className="grid gap-1">
                          {condition.amounts.map((amount) => (
                            <li key={amount.amount_id}>
                              {amount.amount_role}:{" "}
                              <AmountText
                                value={amount.amount_value}
                                currency={amount.currency}
                                availability={amount.availability}
                              />
                            </li>
                          ))}
                        </ul>
                      </Td>
                    </tr>
                  ))}
                </DataTable>
                <PaginationBar
                  pagination={conditionsQuery.data.pagination}
                  onPrevious={conditionPage.previous}
                  onNext={() => conditionPage.next(conditionsQuery.data.pagination.total)}
                />
              </>
            ) : null}
          </Card>

          {resultQuery.data ? (
            <>
              <Card title="Evidence packets">
                {packetsQuery.isLoading ? <LoadingState label="Loading evidence packets" /> : null}
                {packetsQuery.isError ? <ErrorState message={formatApiError(packetsQuery.error)} /> : null}
                {packetsQuery.data?.items?.length === 0 ? (
                  <EmptyState title="No evidence packets recorded for this run" />
                ) : null}
                {packetsQuery.data?.items && packetsQuery.data.items.length > 0 ? (
                  <>
                    <DataTable headers={["Assembled", "References", "Markers", "Inspect"]}>
                      {packetsQuery.data.items.map((packet) => (
                        <tr key={packet.evidence_packet_id}>
                          <Td>{formatWhen(packet.assembled_at)}</Td>
                          <Td>{String(packet.references?.length ?? 0)}</Td>
                          <Td>{String(packet.markers?.length ?? 0)}</Td>
                          <Td>
                            <Button
                              size="sm"
                              variant="secondary"
                              onClick={() => setPacketId(packet.evidence_packet_id)}
                            >
                              Open packet
                            </Button>
                          </Td>
                        </tr>
                      ))}
                    </DataTable>
                    <PaginationBar
                      pagination={packetsQuery.data.pagination}
                      onPrevious={packetPage.previous}
                      onNext={() => packetPage.next(packetsQuery.data.pagination.total)}
                    />
                  </>
                ) : null}
                {packetQuery.isLoading ? <LoadingState label="Loading evidence packet" /> : null}
                {packetQuery.isError ? <ErrorState message={formatApiError(packetQuery.error)} /> : null}
                {packetQuery.data ? (
                  <div className="mt-3 grid gap-2 text-sm">
                    <p className="font-medium">Selected evidence packet</p>
                    <p>References: {packetQuery.data.references?.length ?? 0}</p>
                    {(packetQuery.data.references ?? []).map((reference) => (
                      <p key={reference.evidence_reference_id}>
                        {reference.target_kind}: {reference.cited_location ?? "—"}
                        {reference.cited_value_context ? ` · ${reference.cited_value_context}` : ""}
                      </p>
                    ))}
                    <p>Markers: {packetQuery.data.markers?.length ?? 0}</p>
                    {(packetQuery.data.markers ?? []).map((marker) => (
                      <p key={marker.evidence_marker_id}>
                        {marker.marker_kind}: {marker.marker_context ?? "—"}
                      </p>
                    ))}
                    <TechnicalDetailsDisclosure>
                      <p>Packet: {packetQuery.data.evidence_packet_id}</p>
                      <p>Outcome: {packetQuery.data.boundary_outcome_id}</p>
                    </TechnicalDetailsDisclosure>
                  </div>
                ) : null}
              </Card>
              <Card title="Exceptions on this run">
                {resultQuery.data.exceptions.length === 0 ? (
                  <EmptyState title="No exceptions recorded for this run" />
                ) : (
                  <DataTable headers={["Category", "Unresolved", "Created"]}>
                    {resultQuery.data.exceptions.map((item) => (
                      <tr key={item.exception_id}>
                        <Td>{item.condition_category}</Td>
                        <Td>{item.unresolved_marker ?? "—"}</Td>
                        <Td>{formatWhen(item.created_at)}</Td>
                      </tr>
                    ))}
                  </DataTable>
                )}
              </Card>
              <Card title="Technical conditions">
                {resultQuery.data.technical_conditions.length === 0 ? (
                  <EmptyState title="No technical conditions on this run" />
                ) : (
                  <DataTable headers={["Scope", "Code", "Unresolved", "Recorded"]}>
                    {resultQuery.data.technical_conditions.map((item) => (
                      <tr key={item.condition_id}>
                        <Td>{item.scope_kind}</Td>
                        <Td>{item.condition_code ?? "—"}</Td>
                        <Td>{item.unresolved_marker ?? "—"}</Td>
                        <Td>{formatWhen(item.recorded_at)}</Td>
                      </tr>
                    ))}
                  </DataTable>
                )}
              </Card>
              <Card title="Stage outcomes">
                {resultQuery.data.stage_outcomes.length === 0 ? (
                  <EmptyState title="No stage outcomes on this run" />
                ) : (
                  <DataTable headers={["Stage", "Processing outcome", "Reason", "Recorded"]}>
                    {resultQuery.data.stage_outcomes.map((item) => (
                      <tr key={item.stage_outcome_id}>
                        <Td>{item.stage_name.replaceAll("_", " ")}</Td>
                        <Td>{item.processing_outcome.replaceAll("_", " ")}</Td>
                        <Td>{item.reason_code ?? item.unresolved_marker ?? "—"}</Td>
                        <Td>{formatWhen(item.recorded_at)}</Td>
                      </tr>
                    ))}
                  </DataTable>
                )}
              </Card>
            </>
          ) : null}
        </>
      ) : null}

      <ConfirmDialog
        open={confirmAnalyze}
        title="Run financial analysis?"
        description="This calls the existing financial-analysis use case on a finalized run. The browser does not calculate amounts."
        confirmLabel="Analyze"
        pending={analyze.isPending}
        onCancel={() => setConfirmAnalyze(false)}
        onConfirm={() => analyze.mutate(undefined, { onSettled: () => setConfirmAnalyze(false) })}
      />
    </MotionPage>
  );
}

function OutcomeTable({
  items,
  onSelectPacket,
}: {
  items: Array<{
    boundary_outcome_id: string;
    boundary: string;
    disposition: string;
    disposition_provenance: string;
    reason_code: string | null;
    unresolved_marker: string | null;
    evidence_packet_id: string | null;
  }>;
  onSelectPacket: (packetId: string) => void;
}) {
  return (
    <DataTable headers={["Disposition", "Provenance", "Boundary", "Reason", "Evidence"]}>
      {items.map((item) => (
        <tr key={item.boundary_outcome_id}>
          <Td>{item.disposition}</Td>
          <Td>
            <ProvenanceBadge value={item.disposition_provenance} />
          </Td>
          <Td>{boundaryLabel(item.boundary)}</Td>
          <Td>{item.reason_code ?? item.unresolved_marker ?? "—"}</Td>
          <Td>
            {item.evidence_packet_id ? (
              <button
                type="button"
                className="text-accent underline"
                onClick={() => onSelectPacket(item.evidence_packet_id!)}
              >
                Open packet
              </button>
            ) : (
              "—"
            )}
          </Td>
        </tr>
      ))}
    </DataTable>
  );
}
