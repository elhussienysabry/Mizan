import type {
  BoundaryOutcome,
  ComparisonUnit,
  FinancialCondition,
  MatchingRunResult,
  MatchingRunSummary,
  StageOutcome,
} from "@/lib/api/types";

export const COLLECTION_PAGE_LIMIT = 200;

export const DISPOSITIONS = [
  "Confirmed Match",
  "Ambiguous Candidate",
  "Unmatched / Exception",
] as const;

export const FINANCIAL_CATEGORIES = [
  "amount_difference_observed",
  "missing_counterpart_observed",
  "ambiguous_relationship_unresolved",
] as const;

export type AnalyticsFilters = {
  runId: string;
  boundary: string;
  provenance: string;
  status: string;
  from: string;
  to: string;
};

export function countBy<T>(items: T[], key: (item: T) => string): Array<{ name: string; value: number }> {
  const counts = new Map<string, number>();
  for (const item of items) {
    const name = key(item) || "unspecified";
    counts.set(name, (counts.get(name) ?? 0) + 1);
  }
  return [...counts.entries()].map(([name, value]) => ({ name, value }));
}

export function inDateRange(value: string | null | undefined, from: string, to: string): boolean {
  if (!from && !to) {
    return true;
  }
  if (!value) {
    return false;
  }
  const stamp = value.slice(0, 10);
  if (from && stamp < from) {
    return false;
  }
  if (to && stamp > to) {
    return false;
  }
  return true;
}

export function dayKey(value: string | null | undefined): string {
  return value ? value.slice(0, 10) : "unspecified";
}

export function filterOutcomes(outcomes: BoundaryOutcome[], filters: AnalyticsFilters): BoundaryOutcome[] {
  return outcomes.filter((item) => {
    if (filters.boundary && item.boundary !== filters.boundary) {
      return false;
    }
    if (filters.provenance && item.disposition_provenance !== filters.provenance) {
      return false;
    }
    return inDateRange(item.recorded_at, filters.from, filters.to);
  });
}

export function filterUnits(units: ComparisonUnit[], filters: AnalyticsFilters): ComparisonUnit[] {
  return units.filter((item) => {
    if (filters.boundary && item.boundary !== filters.boundary) {
      return false;
    }
    return inDateRange(item.recorded_at, filters.from, filters.to);
  });
}

export function filterConditions(
  conditions: FinancialCondition[],
  filters: AnalyticsFilters,
): FinancialCondition[] {
  return conditions.filter((item) => inDateRange(item.recorded_at, filters.from, filters.to));
}

export function filterStages(stages: StageOutcome[], filters: AnalyticsFilters): StageOutcome[] {
  return stages.filter((item) => inDateRange(item.recorded_at, filters.from, filters.to));
}

export function engineEvaluatedOutcomes(outcomes: BoundaryOutcome[]): BoundaryOutcome[] {
  return outcomes.filter((item) => item.disposition_provenance === "engine_evaluated");
}

export function callerDeclaredOutcomes(outcomes: BoundaryOutcome[]): BoundaryOutcome[] {
  return outcomes.filter((item) => item.disposition_provenance === "caller_declared");
}

export function runMatchesStatus(result: MatchingRunResult | undefined, status: string): boolean {
  if (!status) {
    return true;
  }
  return result?.run.run_status === status;
}

export function summaryMatchesFilters(
  run: Pick<MatchingRunSummary, "run_status" | "started_at">,
  filters: AnalyticsFilters,
): boolean {
  if (filters.status && run.run_status !== filters.status) {
    return false;
  }
  return inDateRange(run.started_at, filters.from, filters.to);
}

export function canChartCollection(total: number): boolean {
  return total <= COLLECTION_PAGE_LIMIT;
}

export function confirmedEngineMatches(outcomes: BoundaryOutcome[]): number {
  return outcomes.filter(
    (item) =>
      item.disposition_provenance === "engine_evaluated" && item.disposition === "Confirmed Match",
  ).length;
}

export function dispositionRows(outcomes: BoundaryOutcome[], disposition: string) {
  return countBy(
    outcomes.filter((item) => item.disposition === disposition),
    (item) => item.boundary,
  );
}

export function eligibilityRows(
  counts: Record<string, Record<string, number>>,
  boundaryFilter: string,
): { categories: string[]; series: Array<{ name: string; data: number[] }> } {
  const categories = Object.keys(counts).filter((boundary) => !boundaryFilter || boundary === boundaryFilter);
  const labels = ["Eligible", "Ineligible", "Undetermined"];
  return {
    categories,
    series: labels.map((label) => ({
      name: label,
      data: categories.map((boundary) => counts[boundary]?.[label] ?? 0),
    })),
  };
}

export function activityByDay(values: Array<string | null | undefined>): {
  categories: string[];
  values: number[];
} {
  const counts = new Map<string, number>();
  for (const value of values) {
    if (!value) {
      continue;
    }
    const day = dayKey(value);
    counts.set(day, (counts.get(day) ?? 0) + 1);
  }
  const categories = [...counts.keys()].sort();
  return { categories, values: categories.map((day) => counts.get(day) ?? 0) };
}
