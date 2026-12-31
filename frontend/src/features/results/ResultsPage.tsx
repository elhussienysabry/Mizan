import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useMemo, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { AmountText } from "@/components/finance/AmountText";
import { ProvenanceBadge } from "@/components/finance/ProvenanceBadge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { ConfirmDialog } from "@/components/ui/confirm-dialog";
import { Field, KeyValue } from "@/components/ui/fields";
import { Input } from "@/components/ui/input";
import { PageHeader } from "@/components/ui/page-header";
import { PaginationBar } from "@/components/ui/pagination";
import { StatusBadge } from "@/components/ui/status-badge";
import { DataTable, Td } from "@/components/ui/table";
import { EmptyState, ErrorState, LoadingState, Notice, SuccessBanner } from "@/components/ui/states";
import { usePage } from "@/hooks/usePage";
import { api } from "@/lib/api/endpoints";
import { formatApiError } from "@/lib/api/errors";
import { isUuid } from "@/lib/ids";
import { isMatchingRunFinalized } from "@/lib/lifecycle";
import { queryKeys } from "@/lib/query-keys";
import { rememberId } from "@/lib/recent-ids";

export function ResultsPage() {
  const [params, setParams] = useSearchParams();
  const queryClient = useQueryClient();
  const initial = params.get("run") ?? "";
  const [runId, setRunId] = useState(initial);
  const [confirmAnalyze, setConfirmAnalyze] = useState(false);
  const outcomePage = usePage();
  const unitPage = usePage();
  const conditionPage = usePage();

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
  const analyze = useMutation({
    mutationFn: () => api.analyzeFinancials(runId),
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: queryKeys.matchingResult(runId) });
      await queryClient.invalidateQueries({ queryKey: ["matching", "financial", runId] });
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
    <div className="grid min-w-0 gap-4">
      <PageHeader
        kicker="Boundary outcomes"
        title="Results"
        description="Inspect eligibility, disposition, provenance, financial conditions, and technical conditions as separate dimensions."
        crumbs={[{ label: "Overview", to: "/" }, { label: "Results" }]}
      />
      <form
        className="grid gap-3 md:grid-cols-[1fr_auto]"
        onSubmit={(event) => {
          event.preventDefault();
          const value = (event.currentTarget.elements.namedItem("result_run") as HTMLInputElement).value.trim();
          setRunId(value);
          setParams(value ? { run: value } : {});
          rememberId("matching", value);
          outcomePage.reset();
          unitPage.reset();
          conditionPage.reset();
        }}
      >
        <Field label="Matching run ID" htmlFor="result_run">
          <Input id="result_run" name="result_run" defaultValue={runId} />
        </Field>
        <div className="self-end">
          <Button type="submit">Load results</Button>
        </div>
      </form>

      {!runId ? <EmptyState title="Enter a matching run ID to load results" /> : null}
      {runId && !isUuid(runId) ? <ErrorState message="Enter a valid matching run UUID." /> : null}
      {resultQuery.isLoading ? <LoadingState label="Loading matching result" /> : null}
      {resultQuery.isError ? <ErrorState message={formatApiError(resultQuery.error)} onRetry={() => void resultQuery.refetch()} /> : null}

      {resultQuery.data ? (
        <>
          <Card title="Run summary">
            <dl className="grid gap-3 md:grid-cols-3">
              <KeyValue label="Status" value={<StatusBadge value={resultQuery.data.run.run_status} />} />
              <KeyValue label="Engine-evaluated outcomes" value={String(resultQuery.data.run.engine_evaluated_outcome_count)} />
              <KeyValue label="Caller-declared outcomes" value={String(resultQuery.data.run.caller_declared_outcome_count)} />
              <KeyValue
                label="Confirmed matches"
                value={`${resultQuery.data.run.confirmed_match_count} (engine-evaluated Confirmed Match only)`}
              />
              <KeyValue label="Snapshot" value={resultQuery.data.run.snapshot_id} />
              <KeyValue label="Canonicalization run" value={resultQuery.data.run.canonicalization_run_id} />
            </dl>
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
                    <Td>{boundary}</Td>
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
            {unitsQuery.data?.items.length === 0 ? <EmptyState title="No comparison units on this page" /> : null}
            {unitsQuery.data && unitsQuery.data.items.length > 0 ? (
              <>
                <DataTable headers={["Unit", "Boundary", "Eligibility", "Composition", "Members"]}>
                  {unitsQuery.data.items.map((unit) => (
                    <tr key={unit.comparison_unit_id}>
                      <Td mono>{unit.comparison_unit_id}</Td>
                      <Td>{unit.boundary}</Td>
                      <Td>{unit.eligibility}</Td>
                      <Td>{unit.composition}</Td>
                      <Td>
                        {unit.members
                          .map((member) => `${member.side}: ${member.canonical_record_type}`)
                          .join("; ")}
                      </Td>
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
            {engineOutcomes.length === 0 ? (
              <EmptyState title="No engine-evaluated outcomes on this page" />
            ) : (
              <OutcomeTable items={engineOutcomes} />
            )}
          </Card>

          <Card title="Caller-declared outcomes">
            {declaredOutcomes.length === 0 ? (
              <EmptyState title="No caller-declared outcomes on this page" />
            ) : (
              <OutcomeTable items={declaredOutcomes} />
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
            {conditionsQuery.data?.items.length === 0 ? (
              <EmptyState title="No financial conditions on this page" />
            ) : null}
            {conditionsQuery.data && conditionsQuery.data.items.length > 0 ? (
              <>
                <DataTable headers={["Category", "Unresolved marker", "Amounts"]}>
                  {conditionsQuery.data.items.map((condition) => (
                    <tr key={condition.condition_id}>
                      <Td>{condition.category}</Td>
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
              <Card title="Technical conditions">
                {resultQuery.data.technical_conditions.length === 0 ? (
                  <EmptyState title="No technical conditions on this run" />
                ) : (
                  <DataTable headers={["Scope", "Subject", "Code", "Unresolved"]}>
                    {resultQuery.data.technical_conditions.map((item) => (
                      <tr key={item.condition_id}>
                        <Td>{item.scope_kind}</Td>
                        <Td mono>{item.subject_target_id}</Td>
                        <Td>{item.condition_code ?? "—"}</Td>
                        <Td>{item.unresolved_marker ?? "—"}</Td>
                      </tr>
                    ))}
                  </DataTable>
                )}
              </Card>
              <Card title="Stage outcomes">
                {resultQuery.data.stage_outcomes.length === 0 ? (
                  <EmptyState title="No stage outcomes on this run" />
                ) : (
                  <DataTable headers={["Stage", "Processing outcome", "Subject", "Reason"]}>
                    {resultQuery.data.stage_outcomes.map((item) => (
                      <tr key={item.stage_outcome_id}>
                        <Td>{item.stage_name}</Td>
                        <Td>{item.processing_outcome}</Td>
                        <Td mono>{item.subject_target_id}</Td>
                        <Td>{item.reason_code ?? item.unresolved_marker ?? "—"}</Td>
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
    </div>
  );
}

function OutcomeTable({
  items,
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
}) {
  return (
    <DataTable headers={["Disposition", "Provenance", "Boundary", "Reason", "Evidence packet"]}>
      {items.map((item) => (
        <tr key={item.boundary_outcome_id}>
          <Td>{item.disposition}</Td>
          <Td>
            <ProvenanceBadge value={item.disposition_provenance} />
          </Td>
          <Td>{item.boundary}</Td>
          <Td>{item.reason_code ?? item.unresolved_marker ?? "—"}</Td>
          <Td mono>{item.evidence_packet_id ?? "—"}</Td>
        </tr>
      ))}
    </DataTable>
  );
}
