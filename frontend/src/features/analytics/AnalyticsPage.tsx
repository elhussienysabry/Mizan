import { useQuery } from "@tanstack/react-query";
import { useMemo, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { ChartFrame } from "@/components/charts/ChartFrame";
import {
  groupedBarOption,
  horizontalBarOption,
  lineOption,
  stackedBarOption,
} from "@/components/charts/options";
import { ProvenanceBadge } from "@/components/finance/ProvenanceBadge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Field, KeyValue } from "@/components/ui/fields";
import { Input, Select } from "@/components/ui/input";
import { MetricTile } from "@/components/ui/metric-tile";
import { PageHeader } from "@/components/ui/page-header";
import { StatusBadge } from "@/components/ui/status-badge";
import { DataTable, Td } from "@/components/ui/table";
import { EmptyState, ErrorState, Notice } from "@/components/ui/states";
import { api } from "@/lib/api/endpoints";
import { formatApiError } from "@/lib/api/errors";
import { BOUNDARIES } from "@/lib/api/types";
import {
  COLLECTION_PAGE_LIMIT,
  DISPOSITIONS,
  FINANCIAL_CATEGORIES,
  activityByDay,
  callerDeclaredOutcomes,
  canChartCollection,
  confirmedEngineMatches,
  countBy,
  eligibilityRows,
  engineEvaluatedOutcomes,
  filterConditions,
  filterOutcomes,
  filterStages,
  filterUnits,
  inDateRange,
  runMatchesStatus,
  summaryMatchesFilters,
  type AnalyticsFilters,
} from "@/lib/analytics";
import { isUuid } from "@/lib/ids";
import { queryKeys } from "@/lib/query-keys";
import { listRecentIds, rememberId } from "@/lib/recent-ids";

const EMPTY_FILTERS: AnalyticsFilters = {
  runId: "",
  boundary: "",
  provenance: "",
  status: "",
  from: "",
  to: "",
};

export function AnalyticsPage() {
  const [params, setParams] = useSearchParams();
  const recentMatching = listRecentIds("matching");
  const recentIngestion = listRecentIds("ingestion");
  const recentComparison = listRecentIds("comparison");
  const initialRun = params.get("run") ?? recentMatching[0] ?? "";
  const [draft, setDraft] = useState<AnalyticsFilters>({ ...EMPTY_FILTERS, runId: initialRun });
  const [filters, setFilters] = useState<AnalyticsFilters>({ ...EMPTY_FILTERS, runId: initialRun });

  const runId = isUuid(filters.runId) ? filters.runId : "";
  const resultQuery = useQuery({
    queryKey: queryKeys.matchingResult(runId),
    queryFn: ({ signal }) => api.getMatchingRunResult(runId, signal),
    enabled: Boolean(runId),
  });
  const exceptionsTotal = useQuery({
    queryKey: queryKeys.exceptions({
      matching_run_id: runId || undefined,
      limit: 1,
      offset: 0,
    }),
    queryFn: ({ signal }) =>
      api.listExceptions(
        { matching_run_id: runId || undefined, limit: 1, offset: 0 },
        signal,
      ),
  });
  const stagesTotal = useQuery({
    queryKey: queryKeys.stageOutcomes({
      matching_run_id: runId || undefined,
      limit: 1,
      offset: 0,
    }),
    queryFn: ({ signal }) =>
      api.listStageOutcomes(
        { matching_run_id: runId || undefined, limit: 1, offset: 0 },
        signal,
      ),
  });
  const technicalTotal = useQuery({
    queryKey: queryKeys.technicalConditions({
      matching_run_id: runId || undefined,
      limit: 1,
      offset: 0,
    }),
    queryFn: ({ signal }) =>
      api.listTechnicalConditions(
        { matching_run_id: runId || undefined, limit: 1, offset: 0 },
        signal,
      ),
  });

  const exceptionChartable = exceptionsTotal.data
    ? canChartCollection(exceptionsTotal.data.pagination.total)
    : false;
  const stageChartable = stagesTotal.data ? canChartCollection(stagesTotal.data.pagination.total) : false;
  const technicalChartable = technicalTotal.data
    ? canChartCollection(technicalTotal.data.pagination.total)
    : false;

  const exceptionsPage = useQuery({
    queryKey: queryKeys.exceptions({
      matching_run_id: runId || undefined,
      limit: COLLECTION_PAGE_LIMIT,
      offset: 0,
    }),
    queryFn: ({ signal }) =>
      api.listExceptions(
        { matching_run_id: runId || undefined, limit: COLLECTION_PAGE_LIMIT, offset: 0 },
        signal,
      ),
    enabled: exceptionChartable,
  });
  const stagesPage = useQuery({
    queryKey: queryKeys.stageOutcomes({
      matching_run_id: runId || undefined,
      limit: COLLECTION_PAGE_LIMIT,
      offset: 0,
    }),
    queryFn: ({ signal }) =>
      api.listStageOutcomes(
        { matching_run_id: runId || undefined, limit: COLLECTION_PAGE_LIMIT, offset: 0 },
        signal,
      ),
    enabled: stageChartable && !runId,
  });
  const technicalPage = useQuery({
    queryKey: queryKeys.technicalConditions({
      matching_run_id: runId || undefined,
      limit: COLLECTION_PAGE_LIMIT,
      offset: 0,
    }),
    queryFn: ({ signal }) =>
      api.listTechnicalConditions(
        { matching_run_id: runId || undefined, limit: COLLECTION_PAGE_LIMIT, offset: 0 },
        signal,
      ),
    enabled: technicalChartable && !runId,
  });

  const recentRunQueries = useQuery({
    queryKey: ["analytics", "recent-matching", recentMatching],
    queryFn: async ({ signal }) =>
      Promise.all(recentMatching.filter(isUuid).map((id) => api.getMatchingRun(id, signal))),
    enabled: recentMatching.length > 0,
  });
  const recentIngestionQueries = useQuery({
    queryKey: ["analytics", "recent-ingestion", recentIngestion],
    queryFn: async ({ signal }) =>
      Promise.all(recentIngestion.filter(isUuid).map((id) => api.getIngestionRun(id, signal))),
    enabled: recentIngestion.length > 0,
  });

  const result = resultQuery.data;
  const statusOk = runMatchesStatus(result, filters.status);
  const outcomes = useMemo(
    () => (result && statusOk ? filterOutcomes(result.outcomes, filters) : []),
    [filters, result, statusOk],
  );
  const units = useMemo(
    () => (result && statusOk ? filterUnits(result.units, filters) : []),
    [filters, result, statusOk],
  );
  const conditions = useMemo(
    () => (result && statusOk ? filterConditions(result.financial_conditions, filters) : []),
    [filters, result, statusOk],
  );
  const engineOutcomes = engineEvaluatedOutcomes(outcomes);
  const declaredOutcomes = callerDeclaredOutcomes(outcomes);
  const stageRows = useMemo(() => {
    if (runId && result && statusOk) {
      return filterStages(result.stage_outcomes, filters);
    }
    return (stagesPage.data?.items ?? []).filter((item) =>
      inDateRange(item.recorded_at, filters.from, filters.to),
    );
  }, [filters, result, runId, stagesPage.data, statusOk]);
  const technicalRows = useMemo(() => {
    if (runId && result && statusOk) {
      return result.technical_conditions.filter((item) =>
        inDateRange(item.recorded_at, filters.from, filters.to),
      );
    }
    return (technicalPage.data?.items ?? []).filter((item) =>
      inDateRange(item.recorded_at, filters.from, filters.to),
    );
  }, [filters, result, runId, statusOk, technicalPage.data]);
  const exceptionRows = (exceptionsPage.data?.items ?? []).filter((item) =>
    inDateRange(item.created_at, filters.from, filters.to),
  );
  const recentRuns = (recentRunQueries.data ?? []).filter((run) => summaryMatchesFilters(run, filters));
  const recentIngestions = (recentIngestionQueries.data ?? []).filter((item) => {
    if (filters.status && item.run.run_status !== filters.status) {
      return false;
    }
    return inDateRange(item.run.started_at, filters.from, filters.to);
  });

  const filteredConfirmed = confirmedEngineMatches(outcomes);
  const unfiltered =
    !filters.boundary && !filters.provenance && !filters.from && !filters.to && statusOk;
  const confirmedDisplay =
    result && unfiltered ? String(result.run.confirmed_match_count) : result ? String(filteredConfirmed) : "—";

  const outcomeActivity = activityByDay(outcomes.map((item) => item.recorded_at));
  const runActivity = activityByDay(recentRuns.map((item) => item.started_at));
  const ingestionActivity = activityByDay(recentIngestions.map((item) => item.run.started_at));
  const statusDistribution = countBy(recentRuns, (item) => item.run_status);
  const stageDistribution = countBy(stageRows, (item) => `${item.stage_name} · ${item.processing_outcome}`);
  const boundaryOutcomes = [...new Set(outcomes.map((item) => item.boundary))];
  const eligibility = result && statusOk ? eligibilityRows(result.eligibility_counts, filters.boundary) : null;
  const financialCategories = countBy(conditions, (item) => item.category);
  const exceptionCategories = countBy(exceptionRows, (item) => item.condition_category);
  const provenanceRows = [
    { name: "engine_evaluated", value: engineOutcomes.length },
    { name: "caller_declared", value: declaredOutcomes.length },
  ];
  const failedRuns = recentRuns.filter((item) => item.run_status === "FAILED");
  const failedStages = stageRows.filter(
    (item) => item.processing_outcome === "rejected" || item.processing_outcome === "limited_not_executed",
  );

  return (
    <div className="grid min-w-0 gap-6">
      <PageHeader
        kicker="Analytics workspace"
        title="Analytics"
        description="Reconciliation analytics from existing Application API reads. Charts use only returned records. Missing catalogue and aggregate endpoints are documented instead of being simulated."
        crumbs={[{ label: "Overview", to: "/" }, { label: "Analytics" }]}
        actions={
          runId ? (
            <Link to={`/results?run=${runId}`}>
              <Button variant="secondary">Open results</Button>
            </Link>
          ) : null
        }
      />

      <Notice>
        The API has no list of all matching or ingestion runs and no dashboard aggregate endpoint.
        Global run totals, success rates, and financial amount totals are not shown. Collection
        charts are drawn only when pagination.total is at most {COLLECTION_PAGE_LIMIT}. A selected
        matching run uses GET /matching-runs/{"{id}"}/result. Confirmed Match metrics use
        engine-evaluated outcomes only.
      </Notice>

      <Card title="Filters" kicker="Scope">
        <form
          className="grid gap-3 md:grid-cols-3 xl:grid-cols-6"
          onSubmit={(event) => {
            event.preventDefault();
            const next = { ...draft, runId: draft.runId.trim() };
            if (next.runId && isUuid(next.runId)) {
              rememberId("matching", next.runId);
            }
            setFilters(next);
            setParams(next.runId ? { run: next.runId } : {});
          }}
        >
          <Field label="Matching run ID" htmlFor="analytics_run">
            <Input
              id="analytics_run"
              value={draft.runId}
              onChange={(event) => setDraft({ ...draft, runId: event.target.value })}
            />
          </Field>
          <Field label="Boundary" htmlFor="analytics_boundary">
            <Select
              id="analytics_boundary"
              value={draft.boundary}
              onChange={(event) => setDraft({ ...draft, boundary: event.target.value })}
            >
              <option value="">All boundaries</option>
              {BOUNDARIES.map((item) => (
                <option key={item.value} value={item.value}>
                  {item.label}
                </option>
              ))}
            </Select>
          </Field>
          <Field label="Provenance" htmlFor="analytics_provenance">
            <Select
              id="analytics_provenance"
              value={draft.provenance}
              onChange={(event) => setDraft({ ...draft, provenance: event.target.value })}
            >
              <option value="">All provenance</option>
              <option value="engine_evaluated">engine_evaluated</option>
              <option value="caller_declared">caller_declared</option>
            </Select>
          </Field>
          <Field label="Processing status" htmlFor="analytics_status">
            <Select
              id="analytics_status"
              value={draft.status}
              onChange={(event) => setDraft({ ...draft, status: event.target.value })}
            >
              <option value="">All statuses</option>
              <option value="RUNNING">RUNNING</option>
              <option value="COMPLETED">COMPLETED</option>
              <option value="PARTIALLY_COMPLETED">PARTIALLY_COMPLETED</option>
              <option value="FAILED">FAILED</option>
            </Select>
          </Field>
          <Field label="From" htmlFor="analytics_from">
            <Input
              id="analytics_from"
              type="date"
              value={draft.from}
              onChange={(event) => setDraft({ ...draft, from: event.target.value })}
            />
          </Field>
          <Field label="To" htmlFor="analytics_to">
            <Input
              id="analytics_to"
              type="date"
              value={draft.to}
              onChange={(event) => setDraft({ ...draft, to: event.target.value })}
            />
          </Field>
          <div className="md:col-span-3 xl:col-span-6">
            <Button type="submit">Apply filters</Button>
          </div>
        </form>
        {recentMatching.length > 0 ? (
          <p className="mt-3 text-xs text-ink-soft">
            Recent matching runs in this browser session:{" "}
            {recentMatching.map((id) => (
              <button
                key={id}
                type="button"
                className="mr-2 font-mono text-accent underline"
                onClick={() => {
                  const next = { ...draft, runId: id };
                  setDraft(next);
                  setFilters(next);
                  setParams({ run: id });
                }}
              >
                {id}
              </button>
            ))}
          </p>
        ) : (
          <p className="mt-3 text-xs text-ink-soft">
            Open a matching run from Results or Matching runs so this workspace can load its stored
            result. The API cannot list every run.
          </p>
        )}
      </Card>

      {resultQuery.isError ? <ErrorState message={formatApiError(resultQuery.error)} /> : null}
      {runId && result && !statusOk ? (
        <Notice>The selected run status is {result.run.run_status}, which does not match the status filter.</Notice>
      ) : null}

      <section className="grid gap-3">
        <h2 className="font-display text-xl font-semibold">Executive overview</h2>
        <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
          <MetricTile
            label="Session matching runs"
            value={String(recentRuns.length)}
            hint="Fetched by identifier. Not a global run catalogue."
          />
          <MetricTile
            label="Successful session runs"
            value={String(recentRuns.filter((item) => item.run_status === "COMPLETED").length)}
            hint="COMPLETED among recently opened runs"
          />
          <MetricTile
            label="Failed session runs"
            value={String(failedRuns.length)}
            hint="FAILED among recently opened runs"
          />
          <MetricTile
            label="Confirmed engine matches"
            value={confirmedDisplay}
            hint={
              unfiltered
                ? "API confirmed_match_count for the selected run"
                : "Filtered engine-evaluated Confirmed Match outcomes"
            }
          />
          <MetricTile
            label="Ambiguous candidates"
            value={
              result
                ? String(engineOutcomes.filter((item) => item.disposition === "Ambiguous Candidate").length)
                : "—"
            }
            hint="Engine-evaluated outcomes on the selected run"
          />
          <MetricTile
            label="Unmatched outcomes"
            value={
              result
                ? String(engineOutcomes.filter((item) => item.disposition === "Unmatched / Exception").length)
                : "—"
            }
            hint="Engine-evaluated outcomes on the selected run"
          />
          <MetricTile
            label="Financial conditions"
            value={result ? String(conditions.length) : "—"}
            hint="Recorded conditions, not amount totals"
          />
          <MetricTile
            label="Open exceptions"
            value={
              exceptionsTotal.data ? String(exceptionsTotal.data.summary.exceptions_total) : "—"
            }
            hint={runId ? "GET /exceptions filtered by matching_run_id" : "GET /exceptions summary"}
          />
        </div>
        {result ? (
          <Card title="Selected run" kicker="Matching">
            <dl className="grid gap-3 md:grid-cols-4">
              <KeyValue label="Status" value={<StatusBadge value={result.run.run_status} />} />
              <KeyValue label="Engine-evaluated outcomes" value={String(result.run.engine_evaluated_outcome_count)} />
              <KeyValue label="Caller-declared outcomes" value={String(result.run.caller_declared_outcome_count)} />
              <KeyValue
                label="API confirmed matches"
                value={`${result.run.confirmed_match_count} (engine-evaluated only)`}
              />
            </dl>
          </Card>
        ) : (
          <EmptyState
            title="Select a matching run to load run-level analytics"
            detail="Collection totals below still come from paginated API endpoints."
          />
        )}
      </section>

      <section className="grid gap-4">
        <h2 className="font-display text-xl font-semibold">Reconciliation activity</h2>
        <div className="grid gap-4 xl:grid-cols-2">
          <ChartFrame
            title="Session matching-run activity"
            loading={recentRunQueries.isLoading}
            empty={runActivity.categories.length === 0}
            emptyTitle="No recently opened matching runs with a start timestamp"
            option={
              runActivity.categories.length
                ? lineOption(runActivity.categories, runActivity.values, "runs")
                : null
            }
          />
          <ChartFrame
            title="Session run status distribution"
            loading={recentRunQueries.isLoading}
            empty={statusDistribution.length === 0}
            emptyTitle="No recently opened matching-run statuses to chart"
            option={
              statusDistribution.length ? horizontalBarOption(statusDistribution, "runs") : null
            }
          />
          <ChartFrame
            title="Processing stage outcomes"
            loading={runId ? resultQuery.isLoading : stagesTotal.isLoading || stagesPage.isLoading}
            empty={stageDistribution.length === 0}
            emptyTitle={
              stagesTotal.data && !canChartCollection(stagesTotal.data.pagination.total) && !runId
                ? "Stage outcome total exceeds one page; a partial distribution is not charted"
                : "No stage outcomes for this filter"
            }
            option={stageDistribution.length ? horizontalBarOption(stageDistribution, "records") : null}
          />
          <ChartFrame
            title="Boundary-level outcomes"
            loading={resultQuery.isLoading}
            empty={outcomes.length === 0}
            emptyTitle="No selected-run outcomes for this filter"
            option={
              outcomes.length
                ? stackedBarOption(
                    boundaryOutcomes,
                    DISPOSITIONS.map((disposition) => ({
                      name: disposition,
                      data: boundaryOutcomes.map(
                        (boundary) =>
                          outcomes.filter(
                            (item) => item.boundary === boundary && item.disposition === disposition,
                          ).length,
                      ),
                    })),
                    "outcomes",
                  )
                : null
            }
          />
          <ChartFrame
            title="Selected-run outcome timestamps"
            loading={resultQuery.isLoading}
            empty={outcomeActivity.categories.length === 0}
            emptyTitle="No outcome timestamps for this filter"
            option={
              outcomeActivity.categories.length
                ? lineOption(outcomeActivity.categories, outcomeActivity.values, "outcomes")
                : null
            }
          />
          <ChartFrame
            title="Session ingestion activity"
            loading={recentIngestionQueries.isLoading}
            empty={ingestionActivity.categories.length === 0}
            emptyTitle="No recently opened ingestion runs with a start timestamp"
            option={
              ingestionActivity.categories.length
                ? lineOption(ingestionActivity.categories, ingestionActivity.values, "runs")
                : null
            }
          />
        </div>
      </section>

      <section className="grid gap-4">
        <h2 className="font-display text-xl font-semibold">Financial analysis</h2>
        <Notice>
          Amount strings stay on the recorded conditions. This view counts observations by category
          and does not add, subtract, or total financial amounts.
        </Notice>
        <div className="grid gap-3 sm:grid-cols-3">
          {FINANCIAL_CATEGORIES.map((category) => (
            <MetricTile
              key={category}
              label={category}
              value={result ? String(conditions.filter((item) => item.category === category).length) : "—"}
              hint="Count of recorded conditions"
            />
          ))}
        </div>
        <div className="grid gap-4 xl:grid-cols-2">
          <ChartFrame
            title="Financial condition categories"
            loading={resultQuery.isLoading}
            empty={financialCategories.length === 0}
            emptyTitle="No financial conditions recorded for this filter"
            option={
              financialCategories.length ? horizontalBarOption(financialCategories, "conditions") : null
            }
          />
          <ChartFrame
            title="Exception categories"
            loading={exceptionsTotal.isLoading || exceptionsPage.isLoading}
            empty={exceptionCategories.length === 0}
            emptyTitle={
              exceptionsTotal.data && !canChartCollection(exceptionsTotal.data.pagination.total)
                ? "Exception total exceeds one page; a partial distribution is not charted"
                : "No exceptions for this filter"
            }
            option={
              exceptionCategories.length ? horizontalBarOption(exceptionCategories, "exceptions") : null
            }
          />
        </div>
        {conditions.length > 0 ? (
          <Card title="Recorded financial conditions" kicker="Observations">
            <DataTable headers={["Category", "Unresolved", "Amount roles"]} numericColumns={[2]}>
              {conditions.map((condition) => (
                <tr key={condition.condition_id}>
                  <Td>{condition.category}</Td>
                  <Td>{condition.unresolved_marker ?? "—"}</Td>
                  <Td numeric>{String(condition.amounts.length)}</Td>
                </tr>
              ))}
            </DataTable>
          </Card>
        ) : null}
      </section>

      <section className="grid gap-4">
        <h2 className="font-display text-xl font-semibold">Matching performance</h2>
        <Notice>
          Caller-declared outcomes are listed separately and are never included in confirmed-match
          metrics.
        </Notice>
        <div className="grid gap-4 xl:grid-cols-2">
          <ChartFrame
            title="Engine-evaluated Confirmed Match by boundary"
            loading={resultQuery.isLoading}
            empty={engineOutcomes.filter((item) => item.disposition === "Confirmed Match").length === 0}
            emptyTitle="No engine-evaluated Confirmed Match outcomes for this filter"
            option={
              engineOutcomes.some((item) => item.disposition === "Confirmed Match")
                ? horizontalBarOption(
                    countBy(
                      engineOutcomes.filter((item) => item.disposition === "Confirmed Match"),
                      (item) => item.boundary,
                    ),
                    "matches",
                  )
                : null
            }
          />
          <ChartFrame
            title="Engine-evaluated Ambiguous Candidate by boundary"
            loading={resultQuery.isLoading}
            empty={
              engineOutcomes.filter((item) => item.disposition === "Ambiguous Candidate").length === 0
            }
            emptyTitle="No engine-evaluated Ambiguous Candidate outcomes for this filter"
            option={
              engineOutcomes.some((item) => item.disposition === "Ambiguous Candidate")
                ? horizontalBarOption(
                    countBy(
                      engineOutcomes.filter((item) => item.disposition === "Ambiguous Candidate"),
                      (item) => item.boundary,
                    ),
                    "candidates",
                  )
                : null
            }
          />
          <ChartFrame
            title="Engine-evaluated Unmatched / Exception by boundary"
            loading={resultQuery.isLoading}
            empty={
              engineOutcomes.filter((item) => item.disposition === "Unmatched / Exception").length === 0
            }
            emptyTitle="No engine-evaluated Unmatched / Exception outcomes for this filter"
            option={
              engineOutcomes.some((item) => item.disposition === "Unmatched / Exception")
                ? horizontalBarOption(
                    countBy(
                      engineOutcomes.filter((item) => item.disposition === "Unmatched / Exception"),
                      (item) => item.boundary,
                    ),
                    "outcomes",
                  )
                : null
            }
          />
          <ChartFrame
            title="Provenance breakdown"
            loading={resultQuery.isLoading}
            empty={outcomes.length === 0}
            emptyTitle="No outcomes for this filter"
            option={outcomes.length ? horizontalBarOption(provenanceRows, "outcomes") : null}
          />
          <ChartFrame
            title="Eligibility by boundary"
            loading={resultQuery.isLoading}
            empty={!eligibility || eligibility.categories.length === 0}
            emptyTitle="No eligibility counts for this filter"
            option={
              eligibility && eligibility.categories.length
                ? groupedBarOption(eligibility.categories, eligibility.series, "units")
                : null
            }
          />
          <ChartFrame
            title="Caller-declared dispositions"
            loading={resultQuery.isLoading}
            empty={declaredOutcomes.length === 0}
            emptyTitle="No caller-declared outcomes for this filter"
            option={
              declaredOutcomes.length
                ? horizontalBarOption(countBy(declaredOutcomes, (item) => item.disposition), "outcomes")
                : null
            }
          />
        </div>
        {outcomes.length > 0 ? (
          <Card title="Filtered outcomes" kicker="Provenance kept separate">
            <DataTable headers={["Disposition", "Provenance", "Boundary", "Recorded"]}>
              {outcomes.map((item) => (
                <tr key={item.boundary_outcome_id}>
                  <Td>{item.disposition}</Td>
                  <Td>
                    <ProvenanceBadge value={item.disposition_provenance} />
                  </Td>
                  <Td>{item.boundary}</Td>
                  <Td>{item.recorded_at ?? "—"}</Td>
                </tr>
              ))}
            </DataTable>
          </Card>
        ) : null}
        {units.length > 0 ? (
          <Card title="Filtered comparison units" kicker="Eligibility">
            <DataTable headers={["Boundary", "Eligibility", "Composition"]}>
              {units.map((unit) => (
                <tr key={unit.comparison_unit_id}>
                  <Td>{unit.boundary}</Td>
                  <Td>{unit.eligibility}</Td>
                  <Td>{unit.composition}</Td>
                </tr>
              ))}
            </DataTable>
          </Card>
        ) : null}
      </section>

      <section className="grid gap-4">
        <h2 className="font-display text-xl font-semibold">Operational health</h2>
        <div className="grid gap-3 sm:grid-cols-3">
          <MetricTile
            label="Stage outcomes"
            value={stagesTotal.data ? String(stagesTotal.data.pagination.total) : "—"}
            hint={runId ? "Filtered by matching_run_id" : "Collection pagination.total"}
          />
          <MetricTile
            label="Technical conditions"
            value={technicalTotal.data ? String(technicalTotal.data.pagination.total) : "—"}
            hint={runId ? "Filtered by matching_run_id" : "Collection pagination.total"}
          />
          <MetricTile
            label="Session ingestion runs"
            value={String(recentIngestions.length)}
            hint="Fetched by identifier from this browser session"
          />
        </div>
        <div className="grid gap-4 xl:grid-cols-2">
          <Card title="Recent session failures" kicker="Matching">
            {failedRuns.length === 0 && failedStages.length === 0 ? (
              <EmptyState title="No failed session runs or rejected stage outcomes in this filter" />
            ) : (
              <DataTable headers={["Kind", "Identifier", "Status"]}>
                {failedRuns.map((item) => (
                  <tr key={item.matching_run_id}>
                    <Td>Matching run</Td>
                    <Td mono>{item.matching_run_id}</Td>
                    <Td>
                      <StatusBadge value={item.run_status} />
                    </Td>
                  </tr>
                ))}
                {failedStages.map((item) => (
                  <tr key={item.stage_outcome_id}>
                    <Td>Stage outcome</Td>
                    <Td mono>{item.stage_outcome_id}</Td>
                    <Td>
                      <StatusBadge value={item.processing_outcome} />
                    </Td>
                  </tr>
                ))}
              </DataTable>
            )}
          </Card>
          <Card title="Ingestion health" kicker="Recent session runs">
            {recentIngestions.length === 0 ? (
              <EmptyState
                title="No recently opened ingestion runs"
                detail="The API cannot list every ingestion run. Open a run from Ingestion."
              />
            ) : (
              <DataTable headers={["Run", "Status", "Validation", "Technical"]} numericColumns={[2, 3]}>
                {recentIngestions.map((item) => (
                  <tr key={item.run.run_id}>
                    <Td mono>{item.run.run_id}</Td>
                    <Td>
                      <StatusBadge value={item.run.run_status} />
                    </Td>
                    <Td numeric>{String(item.validation_result_count)}</Td>
                    <Td numeric>{String(item.technical_condition_count)}</Td>
                  </tr>
                ))}
              </DataTable>
            )}
          </Card>
        </div>
        {result ? (
          <Card title="Run completion" kicker="Selected run">
            <dl className="grid gap-3 md:grid-cols-3">
              <KeyValue label="Started" value={result.run.started_at} />
              <KeyValue label="Finalized" value={result.run.finalized_at} />
              <KeyValue label="Declared boundaries" value={result.run.declared_boundaries.join(", ")} />
            </dl>
          </Card>
        ) : null}
        {technicalRows.length > 0 ? (
          <Card title="Technical conditions" kicker="Processing">
            <DataTable headers={["Scope", "Code", "Unresolved"]}>
              {technicalRows.map((item) => (
                <tr key={item.condition_id}>
                  <Td>{item.scope_kind}</Td>
                  <Td>{item.condition_code ?? "—"}</Td>
                  <Td>{item.unresolved_marker ?? "—"}</Td>
                </tr>
              ))}
            </DataTable>
          </Card>
        ) : null}
      </section>

      <section className="grid gap-4">
        <h2 className="font-display text-xl font-semibold">Recent activity</h2>
        <Card title="Session timeline" kicker="This browser">
          {recentIngestion.length + recentMatching.length + recentComparison.length === 0 ? (
            <EmptyState
              title="No recent identifiers in this browser session"
              detail="Ingestion, matching, financial analysis, exceptions, and comparisons appear here after they are opened."
            />
          ) : (
            <ol className="grid gap-4 border-l border-line pl-4">
              {recentIngestion.map((id) => (
                <li key={`ingestion-${id}`}>
                  <p className="text-xs uppercase tracking-wide text-muted">Ingestion run</p>
                  <Link className="font-mono text-xs text-accent underline" to="/ingestion">
                    {id}
                  </Link>
                </li>
              ))}
              {recentMatching.map((id) => (
                <li key={`matching-${id}`}>
                  <p className="text-xs uppercase tracking-wide text-muted">Matching run</p>
                  <Link className="font-mono text-xs text-accent underline" to={`/analytics?run=${id}`}>
                    {id}
                  </Link>
                </li>
              ))}
              {result?.financial_conditions.length ? (
                <li>
                  <p className="text-xs uppercase tracking-wide text-muted">Financial analysis</p>
                  <p className="text-sm">
                    {result.financial_conditions.length} recorded condition
                    {result.financial_conditions.length === 1 ? "" : "s"} on the selected run
                  </p>
                </li>
              ) : null}
              {exceptionRows.slice(0, 5).map((item) => (
                <li key={item.exception_id}>
                  <p className="text-xs uppercase tracking-wide text-muted">Exception</p>
                  <Link className="font-mono text-xs text-accent underline" to="/exceptions">
                    {item.exception_id}
                  </Link>
                </li>
              ))}
              {recentComparison.map((id) => (
                <li key={`comparison-${id}`}>
                  <p className="text-xs uppercase tracking-wide text-muted">Run comparison</p>
                  <Link className="font-mono text-xs text-accent underline" to="/comparisons">
                    {id}
                  </Link>
                </li>
              ))}
            </ol>
          )}
        </Card>
      </section>
    </div>
  );
}
