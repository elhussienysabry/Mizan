import { useQuery } from "@tanstack/react-query";
import { useEffect, useState } from "react";
import { SearchableSelect } from "@/components/ui/searchable-select";
import { api } from "@/lib/api/endpoints";
import { formatApiError } from "@/lib/api/errors";
import type {
  CanonicalizationRunListItem,
  ComparisonListItem,
  IngestionRunListItem,
  IngestionSource,
  MatchingRuleVersionListItem,
  MatchingRunListItem,
} from "@/lib/api/types";
import {
  canonicalizationLabel,
  comparisonDescription,
  comparisonLabel,
  formatWhen,
  ingestionRunDescription,
  ingestionRunLabel,
  matchingRunDescription,
  matchingRunLabel,
  ruleVersionDescription,
  ruleVersionLabel,
} from "@/lib/labels";

function useDebounced(value: string, delay = 250): string {
  const [debounced, setDebounced] = useState(value);
  useEffect(() => {
    const handle = window.setTimeout(() => setDebounced(value), delay);
    return () => window.clearTimeout(handle);
  }, [delay, value]);
  return debounced;
}

export function RunSelector({
  id = "matching-run-selector",
  label = "Select matching run",
  value,
  onChange,
  status,
}: {
  id?: string;
  label?: string;
  value: string;
  onChange: (id: string, run?: MatchingRunListItem) => void;
  status?: string;
}) {
  const [query, setQuery] = useState("");
  const q = useDebounced(query);
  const list = useQuery({
    queryKey: ["matching", "catalogue", q, status ?? ""],
    queryFn: ({ signal }) =>
      api.listMatchingRuns({ q, run_status: status, limit: 50, offset: 0 }, signal),
  });
  const items = list.data?.items ?? [];
  return (
    <SearchableSelect
      id={id}
      label={label}
      value={value}
      query={query}
      onQueryChange={setQuery}
      loading={list.isLoading}
      error={list.isError ? formatApiError(list.error) : undefined}
      emptyTitle="No matching runs are available yet"
      options={items.map((item) => ({
        id: item.matching_run_id,
        label: matchingRunLabel(item),
        description: matchingRunDescription(item),
      }))}
      onChange={(next) => onChange(next, items.find((item) => item.matching_run_id === next))}
    />
  );
}

export function ComparisonRunSelector(props: {
  id?: string;
  label?: string;
  value: string;
  onChange: (id: string, run?: MatchingRunListItem) => void;
}) {
  return <RunSelector {...props} id={props.id ?? "comparison-run-selector"} />;
}

export function RuleVersionSelector({
  value,
  onChange,
}: {
  value: string;
  onChange: (id: string, rule?: MatchingRuleVersionListItem) => void;
}) {
  const [query, setQuery] = useState("");
  const q = useDebounced(query);
  const list = useQuery({
    queryKey: ["matching", "rules", q],
    queryFn: ({ signal }) => api.listMatchingRuleVersions({ q, limit: 50, offset: 0 }, signal),
  });
  const items = list.data?.items ?? [];
  return (
    <SearchableSelect
      id="rule-version-selector"
      label="Select reconciliation rules"
      value={value}
      query={query}
      onQueryChange={setQuery}
      loading={list.isLoading}
      error={list.isError ? formatApiError(list.error) : undefined}
      emptyTitle="No matching rule versions are registered yet"
      options={items.map((item) => ({
        id: item.rule_version_id,
        label: ruleVersionLabel(item),
        description: ruleVersionDescription(item),
      }))}
      onChange={(next) => onChange(next, items.find((item) => item.rule_version_id === next))}
    />
  );
}

export function ScopeSelector({
  scopes,
  value,
  onChange,
}: {
  scopes: MatchingRuleVersionListItem["scopes"];
  value: string;
  onChange: (scopeId: string) => void;
}) {
  const [query, setQuery] = useState("");
  const filtered = scopes.filter((scope) => {
    const haystack = `${scope.scope_id} ${scope.gateway_id} ${scope.bank_account_reference}`.toLowerCase();
    return haystack.includes(query.trim().toLowerCase());
  });
  return (
    <SearchableSelect
      id="scope-selector"
      label="Business scope"
      value={value}
      query={query}
      onQueryChange={setQuery}
      emptyTitle="This rule version has no selectable scopes"
      options={filtered.map((scope) => ({
        id: scope.scope_id,
        label: `${scope.gateway_id} · ${scope.bank_account_reference}`,
        description: `Scope ${scope.scope_id} · ${scope.source_files.map((file) => file.source_category).join(", ")}`,
      }))}
      onChange={onChange}
    />
  );
}

export function IngestionRunSelector({
  value,
  onChange,
  status,
  label = "Select ingestion run",
}: {
  value: string;
  onChange: (id: string, run?: IngestionRunListItem) => void;
  status?: string;
  label?: string;
}) {
  const [query, setQuery] = useState("");
  const q = useDebounced(query);
  const list = useQuery({
    queryKey: ["ingestion", "catalogue", q, status ?? ""],
    queryFn: ({ signal }) =>
      api.listIngestionRuns({ q, run_status: status, limit: 50, offset: 0 }, signal),
  });
  const items = list.data?.items ?? [];
  return (
    <SearchableSelect
      id="ingestion-run-selector"
      label={label}
      value={value}
      query={query}
      onQueryChange={setQuery}
      loading={list.isLoading}
      error={list.isError ? formatApiError(list.error) : undefined}
      emptyTitle="No ingestion runs are available yet"
      options={items.map((item) => ({
        id: item.run_id,
        label: ingestionRunLabel(item),
        description: ingestionRunDescription(item),
      }))}
      onChange={(next) => onChange(next, items.find((item) => item.run_id === next))}
    />
  );
}

export function CanonicalizationRunSelector({
  ingestionRunId,
  value,
  onChange,
}: {
  ingestionRunId: string;
  value: string;
  onChange: (id: string, run?: CanonicalizationRunListItem) => void;
}) {
  const [query, setQuery] = useState("");
  const q = useDebounced(query);
  const list = useQuery({
    queryKey: ["canonicalization", "catalogue", ingestionRunId, q],
    queryFn: ({ signal }) =>
      api.listCanonicalizationRuns(
        { q, ingestion_run_id: ingestionRunId || undefined, limit: 50, offset: 0 },
        signal,
      ),
    enabled: Boolean(ingestionRunId),
  });
  const items = list.data?.items ?? [];
  return (
    <SearchableSelect
      id="canonicalization-run-selector"
      label="Select canonicalization run"
      value={value}
      query={query}
      onQueryChange={setQuery}
      disabled={!ingestionRunId}
      loading={list.isLoading}
      error={list.isError ? formatApiError(list.error) : undefined}
      emptyTitle={
        ingestionRunId
          ? "No canonicalization run is stored for this ingestion run"
          : "Select an ingestion run first"
      }
      options={items.map((item) => ({
        id: item.canonicalization_run_id,
        label: canonicalizationLabel(item),
        description: `Started ${formatWhen(item.started_at)}`,
      }))}
      onChange={(next) =>
        onChange(next, items.find((item) => item.canonicalization_run_id === next))
      }
    />
  );
}

export function IngestionSourceSelector({
  value,
  onChange,
}: {
  value: string;
  onChange: (path: string, source?: IngestionSource) => void;
}) {
  const [query, setQuery] = useState("");
  const list = useQuery({
    queryKey: ["ingestion", "sources"],
    queryFn: ({ signal }) => api.listIngestionSources(signal),
  });
  const items = (list.data?.items ?? []).filter((item) => {
    const haystack = `${item.relative_path} ${item.file_names.join(" ")}`.toLowerCase();
    return haystack.includes(query.trim().toLowerCase());
  });
  return (
    <SearchableSelect
      id="ingestion-source-selector"
      label="Select available input source"
      value={value}
      query={query}
      onQueryChange={setQuery}
      loading={list.isLoading}
      error={list.isError ? formatApiError(list.error) : undefined}
      emptyTitle="No permitted source directories were found under the ingestion root"
      options={items.map((item) => ({
        id: item.relative_path,
        label: item.relative_path === "." ? "Ingestion root" : item.relative_path,
        description: `${item.file_count} file${item.file_count === 1 ? "" : "s"} · ${item.file_names.join(", ")}`,
      }))}
      onChange={(next) => onChange(next, items.find((item) => item.relative_path === next))}
    />
  );
}

export function ComparisonSelector({
  value,
  onChange,
}: {
  value: string;
  onChange: (id: string, item?: ComparisonListItem) => void;
}) {
  const [query, setQuery] = useState("");
  const q = useDebounced(query);
  const list = useQuery({
    queryKey: ["comparisons", "catalogue", q],
    queryFn: ({ signal }) => api.listComparisons({ q, limit: 50, offset: 0 }, signal),
  });
  const items = list.data?.items ?? [];
  return (
    <SearchableSelect
      id="comparison-selector"
      label="Select a stored comparison"
      value={value}
      query={query}
      onQueryChange={setQuery}
      loading={list.isLoading}
      error={list.isError ? formatApiError(list.error) : undefined}
      emptyTitle="No stored comparisons are available yet"
      options={items.map((item) => ({
        id: item.comparison_id,
        label: comparisonLabel(item),
        description: comparisonDescription(item),
      }))}
      onChange={(next) => onChange(next, items.find((item) => item.comparison_id === next))}
    />
  );
}
