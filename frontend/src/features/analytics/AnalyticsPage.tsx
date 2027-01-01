import { useQuery } from "@tanstack/react-query";
import { useMemo, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { ChartFrame } from "@/components/charts/ChartFrame";
import { RunSelector } from "@/components/selectors/catalogue-selectors";
import { AnimatedMetricCard } from "@/components/ui/animated-metric-card";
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
import {
  boundaryLabel,
  exceptionLabel,
  financialCategoryLabel,
  formatWhen,
  matchingRunLabel,
  provenanceLabel,
  statusLabel,
} from "@/lib/labels";
import { queryKeys } from "@/lib/query-keys";
import { rememberId } from "@/lib/recent-ids";
import { MotionPage, MotionStagger } from "@/components/ui/motion-page";
import { FilterChips } from "@/components/ui/filter-chips";
import { RefreshButton } from "@/components/ui/refresh-button";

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
  const initialRun = params.get("run") ?? "";
  const [draft, setDraft] = useState<AnalyticsFilters>({ ...EMPTY_FILTERS, runId: initialRun });
  const [filters, setFilters] = useState<AnalyticsFilters>({ ...EMPTY_FILTERS, runId: initialRun });
  const [drillBoundary, setDrillBoundary] = useState("");
  const [drillCategory, setDrillCategory] = useState("");
  const [drillDisposition, setDrillDisposition] = useState("");
  const applyFilters = (next: AnalyticsFilters) => {
    setDraft(next);
    setFilters(next);
    setParams(next.runId ? { run: next.runId } : {});
    if (next.runId && isUuid(next.runId)) {
      rememberId("matching", next.runId);
    }
  };
  const catalogueRuns = useQuery({
    queryKey: ["matching", "catalogue", "", ""],
    queryFn: ({ signal }) => api.listMatchingRuns({ limit: 200, offset: 0 }, signal),
  });
  const catalogueIngestion = useQuery({
    queryKey: ["ingestion", "catalogue", "", ""],
    queryFn: ({ signal }) => api.listIngestionRuns({ limit: 200, offset: 0 }, signal),
  });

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
  const catalogueSummaries = (catalogueRuns.data?.items ?? []).map((item) => ({
    matching_run_id: item.matching_run_id,
    snapshot_id: item.snapshot_id,
    snapshot_reference: item.snapshot_reference,
    ingestion_run_id: item.ingestion_run_id,
    canonicalization_run_id: item.canonicalization_run_id,
    rule_version_id: item.rule_version_id,
    rule_version_label: item.rule_version_label,
    rule_version_provisional_label: item.rule_version_provisional_label,
    declared_boundaries: item.declared_boundaries,
    run_status: item.run_status,
    started_at: item.started_at,
    finalized_at: item.finalized_at,
  }));
  const recentRuns = catalogueSummaries.filter((run) => summaryMatchesFilters(run, filters));
  const recentIngestions = (catalogueIngestion.data?.items ?? []).filter((item) => {
    if (filters.status && item.run_status !== filters.status) {
      return false;
    }
    return inDateRange(item.started_at, filters.from, filters.to);
  });

  const filteredConfirmed = confirmedEngineMatches(outcomes);
  const unfiltered =
    !filters.boundary && !filters.provenance && !filters.from && !filters.to && statusOk;
  const confirmedDisplay =
    result && unfiltered ? String(result.run.confirmed_match_count) : result ? String(filteredConfirmed) : "—";

  const outcomeActivity = activityByDay(outcomes.map((item) => item.recorded_at));
  const runActivity = activityByDay(recentRuns.map((item) => item.started_at));
  const ingestionActivity = activityByDay(recentIngestions.map((item) => item.started_at));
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
    <MotionPage className="grid min-w-0 gap-6">
      <PageHeader
        kicker="Analytics workspace"
        title="Analytics"
        description="Select a matching run, then inspect engine-evaluated results, provenance, and operational collections. Charts use only returned records."
        crumbs={[{ label: "Overview", to: "/" }, { label: "Analytics" }]}
        actions={
          <div className="flex flex-wrap gap-2">
            <RefreshButton />
            {runId ? (
              <Link to={`/results?run=${runId}`}>
                <Button variant="secondary">Open results</Button>
              </Link>
            ) : null}
          </div>
        }
      />

      <Notice>
        Select a matching run by rule name, batch, date, and status. Amount totals are not shown
        because this workspace only counts recorded observations. Collection charts are drawn only
        when the stored total is at most {COLLECTION_PAGE_LIMIT} records. Confirmed Match metrics
        use engine-evaluated outcomes only. Selecting a chart segment filters the associated table.
      </Notice>

      <Card title="Filters" kicker="Scope">
        <form
          className="grid gap-3 md:grid-cols-3 xl:grid-cols-6"
          onSubmit={(event) => {
            event.preventDefault();
            applyFilters({ ...draft, runId: draft.runId.trim() });
          }}
        >
          <div className="md:col-span-3 xl:col-span-2">
            <RunSelector
              id="analytics-run-selector"
              value={draft.runId}
              onChange={(id) => applyFilters({ ...draft, runId: id })}
            />
          </div>
          <Field label="Boundary" htmlFor="analytics_boundary">
            <Select
              id="analytics_boundary"
              value={draft.boundary}
              onChange={(event) => applyFilters({ ...draft, boundary: event.target.value })}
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
              onChange={(event) => applyFilters({ ...draft, provenance: event.target.value })}
            >
              <option value="">All provenance</option>
              <option value="engine_evaluated">{provenanceLabel("engine_evaluated")}</option>
              <option value="caller_declared">{provenanceLabel("caller_declared")}</option>
            </Select>
          </Field>
          <Field label="Processing status" htmlFor="analytics_status">
            <Select
              id="analytics_status"
              value={draft.status}
              onChange={(event) => applyFilters({ ...draft, status: event.target.value })}
            >
              <option value="">All statuses</option>
              <option value="RUNNING">{statusLabel("RUNNING")}</option>
              <option value="COMPLETED">{statusLabel("COMPLETED")}</option>
              <option value="PARTIALLY_COMPLETED">{statusLabel("PARTIALLY_COMPLETED")}</option>
              <option value="FAILED">{statusLabel("FAILED")}</option>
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
        <p className="mt-3 text-xs text-ink-soft">
          Matching and ingestion catalogues come from the Application API. Chart selections filter
          the tables below. Date-range controls on activity charts apply the same from/to filters.
        </p>
        <div className="mt-3">
          <FilterChips
            items={[
              filters.runId ? { id: "run", label: "Selected run", onClear: () => applyFilters({ ...filters, runId: "" }) } : null,
              filters.boundary
                ? { id: "boundary", label: `Boundary: ${boundaryLabel(filters.boundary)}`, onClear: () => applyFilters({ ...filters, boundary: "" }) }
                : null,
              filters.provenance
                ? { id: "provenance", label: `Provenance: ${provenanceLabel(filters.provenance)}`, onClear: () => applyFilters({ ...filters, provenance: "" }) }
                : null,
              filters.status
                ? { id: "status", label: `Status: ${statusLabel(filters.status)}`, onClear: () => applyFilters({ ...filters, status: "" }) }
                : null,
              filters.from || filters.to
                ? {
                    id: "dates",
                    label: `Dates: ${filters.from || "…"} to ${filters.to || "…"}`,
                    onClear: () => applyFilters({ ...filters, from: "", to: "" }),
                  }
                : null,
              drillBoundary
                ? { id: "drill-boundary", label: `Outcome boundary: ${boundaryLabel(drillBoundary)}`, onClear: () => setDrillBoundary("") }
                : null,
              drillCategory
                ? { id: "drill-category", label: `Category: ${financialCategoryLabel(drillCategory)}`, onClear: () => setDrillCategory("") }
                : null,
              drillDisposition
                ? { id: "drill-disposition", label: `Disposition: ${drillDisposition}`, onClear: () => setDrillDisposition("") }
                : null,
            ].filter((item): item is { id: string; label: string; onClear: () => void } => item !== null)}
            onClearAll={() => {
              applyFilters(EMPTY_FILTERS);
              setDrillBoundary("");
              setDrillCategory("");
              setDrillDisposition("");
            }}
          />
        </div>
      </Card>

      {catalogueRuns.isError ? <ErrorState message={formatApiError(catalogueRuns.error)} /> : null}
      {catalogueIngestion.isError ? (
        <ErrorState message={formatApiError(catalogueIngestion.error)} />
      ) : null}
      {resultQuery.isError ? <ErrorState message={formatApiError(resultQuery.error)} /> : null}
      {runId && result && !statusOk ? (
        <Notice>The selected run status is {result.run.run_status}, which does not match the status filter.</Notice>
      ) : null}

      <section className="grid gap-3">
        <h2 className="font-display text-xl font-semibold">Executive overview</h2>
        <MotionStagger className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
          <AnimatedMetricCard
            label="Matching runs"
            value={catalogueRuns.data ? String(catalogueRuns.data.pagination.total) : String(recentRuns.length)}
            hint="Stored matching-run total"
            explanation="This counts stored matching runs, not financial amounts."
          />
          <AnimatedMetricCard
            label="Completed runs"
            value={String(recentRuns.filter((item) => item.run_status === "COMPLETED").length)}
            hint="Completed among listed matching runs"
          />
          <AnimatedMetricCard
            label="Failed runs"
            value={String(failedRuns.length)}
            hint="Failed among listed matching runs"
          />
          <AnimatedMetricCard
            label="Confirmed engine matches"
            value={confirmedDisplay}
            hint={
              unfiltered
                ? "API confirmed_match_count for the selected run"
                : "Filtered engine-evaluated Confirmed Match outcomes"
            }
          />
          <AnimatedMetricCard
            label="Ambiguous candidates"
            value={
              result
                ? String(engineOutcomes.filter((item) => item.disposition === "Ambiguous Candidate").length)
                : "—"
            }
            hint="Engine-evaluated outcomes on the selected run"
          />
          <AnimatedMetricCard
            label="Unmatched outcomes"
            value={
              result
                ? String(engineOutcomes.filter((item) => item.disposition === "Unmatched / Exception").length)
                : "—"
            }
            hint="Engine-evaluated outcomes on the selected run"
          />
          <AnimatedMetricCard
            label="Financial conditions"
            value={result ? String(conditions.length) : "—"}
            hint="Recorded conditions, not amount totals"
          />
          <AnimatedMetricCard
            label="Open exceptions"
            value={
              exceptionsTotal.data ? String(exceptionsTotal.data.summary.exceptions_total) : "—"
            }
            hint={runId ? "Exceptions on the selected run" : "Stored exception total"}
          />
        </MotionStagger>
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
        <MotionStagger className="grid gap-4 xl:grid-cols-2">
          <ChartFrame
            title="Matching-run activity"
            loading={catalogueRuns.isLoading}
            empty={runActivity.categories.length === 0}
            emptyTitle="No matching runs with a start timestamp"
            onSelect={(name) => {
              if (/^\d{4}-\d{2}-\d{2}$/.test(name)) {
                applyFilters({ ...draft, from: name, to: name });
              }
            }}
            onDateRange={(from, to) => applyFilters({ ...draft, from, to })}
            option={
              runActivity.categories.length
                ? lineOption(runActivity.categories, runActivity.values, "runs", true)
                : null
            }
          />
          <ChartFrame
            title="Matching-run status distribution"
            onSelect={(name) => {
              applyFilters({ ...draft, status: name });
            }}
            selectLabel={statusLabel}
            activeName={filters.status}
            loading={catalogueRuns.isLoading}
            empty={statusDistribution.length === 0}
            emptyTitle="No matching-run statuses to chart"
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
            onSelect={(name) => setDrillBoundary(name)}
            selectLabel={boundaryLabel}
            activeName={drillBoundary}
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
            onSelect={(name) => {
              if (/^\d{4}-\d{2}-\d{2}$/.test(name)) {
                applyFilters({ ...draft, from: name, to: name });
              }
            }}
            onDateRange={(from, to) => applyFilters({ ...draft, from, to })}
            option={
              outcomeActivity.categories.length
                ? lineOption(outcomeActivity.categories, outcomeActivity.values, "outcomes", true)
                : null
            }
          />
          <ChartFrame
            title="Ingestion activity"
            loading={catalogueIngestion.isLoading}
            empty={ingestionActivity.categories.length === 0}
            emptyTitle="No ingestion runs with a start timestamp"
            onSelect={(name) => {
              if (/^\d{4}-\d{2}-\d{2}$/.test(name)) {
                applyFilters({ ...draft, from: name, to: name });
              }
            }}
            onDateRange={(from, to) => applyFilters({ ...draft, from, to })}
            option={
              ingestionActivity.categories.length
                ? lineOption(ingestionActivity.categories, ingestionActivity.values, "runs", true)
                : null
            }
          />
        </MotionStagger>
      </section>

      <section className="grid gap-4">
        <h2 className="font-display text-xl font-semibold">Financial analysis</h2>
        <Notice>
          Amount strings stay on the recorded conditions. This view counts observations by category
          and does not add, subtract, or total financial amounts.
        </Notice>
        <MotionStagger className="grid gap-3 sm:grid-cols-3">
          {FINANCIAL_CATEGORIES.map((category) => (
            <AnimatedMetricCard
              key={category}
              label={financialCategoryLabel(category)}
              value={result ? String(conditions.filter((item) => item.category === category).length) : "—"}
              hint="Count of recorded conditions"
            />
          ))}
        </MotionStagger>
        <MotionStagger className="grid gap-4 xl:grid-cols-2">
          <ChartFrame
            title="Financial condition categories"
            loading={resultQuery.isLoading}
            empty={financialCategories.length === 0}
            emptyTitle="No financial conditions recorded for this filter"
            onSelect={(name) => setDrillCategory(name)}
            selectLabel={financialCategoryLabel}
            activeName={drillCategory}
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
        </MotionStagger>
        {conditions.length > 0 ? (
          <Card title="Recorded financial conditions" kicker="Observations">
            <DataTable headers={["Category", "Unresolved", "Amount roles"]} numericColumns={[2]}>
              {conditions
                .filter((condition) => !drillCategory || condition.category === drillCategory)
                .map((condition) => (
                <tr key={condition.condition_id} aria-selected={drillCategory === condition.category}>
                  <Td>{financialCategoryLabel(condition.category)}</Td>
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
        <MotionStagger className="grid gap-4 xl:grid-cols-2">
          <ChartFrame
            title="Engine-evaluated Confirmed Match by boundary"
            loading={resultQuery.isLoading}
            empty={engineOutcomes.filter((item) => item.disposition === "Confirmed Match").length === 0}
            emptyTitle="No engine-evaluated Confirmed Match outcomes for this filter"
            onSelect={(name) => {
              setDrillBoundary(name);
              setDrillDisposition("Confirmed Match");
            }}
            selectLabel={boundaryLabel}
            activeName={drillBoundary}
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
            onSelect={(name) => {
              setDrillBoundary(name);
              setDrillDisposition("Ambiguous Candidate");
            }}
            selectLabel={boundaryLabel}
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
            onSelect={(name) => {
              setDrillBoundary(name);
              setDrillDisposition("Unmatched / Exception");
            }}
            selectLabel={boundaryLabel}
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
            onSelect={(name) => {
              if (name === "engine_evaluated" || name === "caller_declared") {
                applyFilters({ ...draft, provenance: name });
              }
            }}
            selectLabel={provenanceLabel}
            activeName={filters.provenance}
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
            onSelect={(name) => applyFilters({ ...draft, boundary: name })}
            selectLabel={boundaryLabel}
            activeName={filters.boundary}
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
            onSelect={(name) => setDrillDisposition(name)}
            activeName={drillDisposition}
            option={
              declaredOutcomes.length
                ? horizontalBarOption(countBy(declaredOutcomes, (item) => item.disposition), "outcomes")
                : null
            }
          />
        </MotionStagger>
        {outcomes.length > 0 ? (
          <Card title="Filtered outcomes" kicker="Provenance kept separate">
            <DataTable headers={["Disposition", "Provenance", "Boundary", "Recorded"]}>
              {outcomes
                .filter((item) => !drillBoundary || item.boundary === drillBoundary)
                .filter((item) => !drillDisposition || item.disposition === drillDisposition)
                .map((item) => (
                <tr
                  key={item.boundary_outcome_id}
                  aria-selected={
                    (drillBoundary !== "" && item.boundary === drillBoundary) ||
                    (drillDisposition !== "" && item.disposition === drillDisposition)
                  }
                >
                  <Td>{item.disposition}</Td>
                  <Td>
                    <ProvenanceBadge value={item.disposition_provenance} />
                  </Td>
                  <Td>{boundaryLabel(item.boundary)}</Td>
                  <Td>{formatWhen(item.recorded_at)}</Td>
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
                  <Td>{boundaryLabel(unit.boundary)}</Td>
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
        <MotionStagger className="grid gap-3 sm:grid-cols-3">
          <AnimatedMetricCard
            label="Stage outcomes"
            value={stagesTotal.data ? String(stagesTotal.data.pagination.total) : "—"}
            hint={runId ? "Filtered by the selected run" : "Stored collection total"}
          />
          <AnimatedMetricCard
            label="Technical conditions"
            value={technicalTotal.data ? String(technicalTotal.data.pagination.total) : "—"}
            hint={runId ? "Filtered by the selected run" : "Stored collection total"}
          />
          <AnimatedMetricCard
            label="Ingestion runs"
            value={
              catalogueIngestion.data
                ? String(catalogueIngestion.data.pagination.total)
                : String(recentIngestions.length)
            }
            hint="Stored ingestion-run total"
          />
        </MotionStagger>
        <MotionStagger className="grid gap-4 xl:grid-cols-2">
          <Card title="Failed or limited processing" kicker="Matching">
            {failedRuns.length === 0 && failedStages.length === 0 ? (
              <EmptyState title="No failed runs or rejected stage outcomes in this filter" />
            ) : (
              <DataTable headers={["Kind", "Record", "Status"]}>
                {failedRuns.map((item) => (
                  <tr key={item.matching_run_id}>
                    <Td>Matching run</Td>
                    <Td>
                      <Link className="text-accent underline" to={`/results?run=${item.matching_run_id}`}>
                        {matchingRunLabel(item)}
                      </Link>
                    </Td>
                    <Td>
                      <StatusBadge value={item.run_status} />
                    </Td>
                  </tr>
                ))}
                {failedStages.map((item) => (
                  <tr key={item.stage_outcome_id}>
                    <Td>Stage outcome</Td>
                    <Td>{item.stage_name}</Td>
                    <Td>
                      <StatusBadge value={item.processing_outcome} />
                    </Td>
                  </tr>
                ))}
              </DataTable>
            )}
          </Card>
          <Card title="Ingestion health" kicker="Stored runs">
            {recentIngestions.length === 0 ? (
              <EmptyState
                title="No ingestion runs match this filter"
                detail="Ingestion runs are listed from the Application API catalogue."
              />
            ) : (
              <DataTable headers={["Batch", "Status", "Started"]}>
                {recentIngestions.map((item) => (
                  <tr key={item.run_id}>
                    <Td>{item.snapshot_reference || "Untitled ingestion batch"}</Td>
                    <Td>
                      <StatusBadge value={item.run_status} />
                    </Td>
                    <Td>{formatWhen(item.started_at)}</Td>
                  </tr>
                ))}
              </DataTable>
            )}
          </Card>
        </MotionStagger>
        {result ? (
          <Card title="Run completion" kicker="Selected run">
            <dl className="grid gap-3 md:grid-cols-3">
              <KeyValue label="Started" value={formatWhen(result.run.started_at)} />
              <KeyValue label="Finalized" value={formatWhen(result.run.finalized_at)} />
              <KeyValue
                label="Declared boundaries"
                value={result.run.declared_boundaries.map(boundaryLabel).join(", ")}
              />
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
        <Card title="Stored activity" kicker="Catalogue">
          {(catalogueIngestion.data?.items.length ?? 0) +
            (catalogueRuns.data?.items.length ?? 0) +
            exceptionRows.length ===
          0 ? (
            <EmptyState
              title="No stored activity yet"
              detail="Ingestion and matching runs appear here after they are stored."
            />
          ) : (
            <ol className="grid gap-4 border-l border-line pl-4">
              {(catalogueIngestion.data?.items ?? []).slice(0, 5).map((item) => (
                <li key={item.run_id}>
                  <p className="text-xs uppercase tracking-wide text-muted">Ingestion run</p>
                  <Link className="text-sm text-accent underline" to="/ingestion">
                    {item.snapshot_reference || "Untitled ingestion batch"} · {statusLabel(item.run_status)}
                  </Link>
                </li>
              ))}
              {(catalogueRuns.data?.items ?? []).slice(0, 5).map((item) => (
                <li key={item.matching_run_id}>
                  <p className="text-xs uppercase tracking-wide text-muted">Matching run</p>
                  <Link
                    className="text-sm text-accent underline"
                    to={`/analytics?run=${item.matching_run_id}`}
                  >
                    {matchingRunLabel(item)} · {statusLabel(item.run_status)}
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
                  <Link className="text-sm text-accent underline" to="/exceptions">
                    {exceptionLabel(item.condition_category, item.created_at)}
                  </Link>
                </li>
              ))}
            </ol>
          )}
        </Card>
      </section>
    </MotionPage>
  );
}
