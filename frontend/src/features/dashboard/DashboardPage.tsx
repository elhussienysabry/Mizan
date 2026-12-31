import { useQuery } from "@tanstack/react-query";
import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { RunSelector } from "@/components/selectors/catalogue-selectors";
import { AnimatedMetricCard } from "@/components/ui/animated-metric-card";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { ContextualEmptyState } from "@/components/ui/contextual-empty-state";
import { KeyValue } from "@/components/ui/fields";
import { PageHeader } from "@/components/ui/page-header";
import { EmptyState, ErrorState, LoadingState, Notice } from "@/components/ui/states";
import { api } from "@/lib/api/endpoints";
import { formatApiError } from "@/lib/api/errors";
import { queryKeys } from "@/lib/query-keys";
import { rememberId } from "@/lib/recent-ids";
import { statusLabel } from "@/lib/labels";
import { TechnicalDetailsDisclosure } from "@/components/ui/technical-details";

export function DashboardPage() {
  const navigate = useNavigate();
  const [matchingId, setMatchingId] = useState("");

  const live = useQuery({ queryKey: queryKeys.live, queryFn: ({ signal }) => api.live(signal) });
  const ready = useQuery({ queryKey: queryKeys.ready, queryFn: ({ signal }) => api.ready(signal) });
  const metadata = useQuery({
    queryKey: queryKeys.metadata,
    queryFn: ({ signal }) => api.metadata(signal),
  });
  const exceptions = useQuery({
    queryKey: queryKeys.exceptions({ limit: 1, offset: 0 }),
    queryFn: ({ signal }) => api.listExceptions({ limit: 1, offset: 0 }, signal),
  });
  const stages = useQuery({
    queryKey: queryKeys.stageOutcomes({ limit: 1, offset: 0 }),
    queryFn: ({ signal }) => api.listStageOutcomes({ limit: 1, offset: 0 }, signal),
  });
  const technical = useQuery({
    queryKey: queryKeys.technicalConditions({ limit: 1, offset: 0 }),
    queryFn: ({ signal }) => api.listTechnicalConditions({ limit: 1, offset: 0 }, signal),
  });
  const matchingRuns = useQuery({
    queryKey: ["matching", "catalogue", "", ""],
    queryFn: ({ signal }) => api.listMatchingRuns({ limit: 8, offset: 0 }, signal),
  });
  const ingestionRuns = useQuery({
    queryKey: ["ingestion", "catalogue", "", ""],
    queryFn: ({ signal }) => api.listIngestionRuns({ limit: 8, offset: 0 }, signal),
  });
  const apiError = live.error ?? ready.error ?? metadata.error;

  return (
    <div className="grid min-w-0 gap-5">
      <PageHeader
        kicker="Finance Operations"
        title="Overview"
        description="Start from stored work, not internal identifiers. Counts below come only from Application API reads."
        actions={
          <Link to="/analytics">
            <Button>Open analytics</Button>
          </Link>
        }
      />
      <Notice>
        Choose a matching run by rule name, batch reference, date, and status. Internal identifiers
        stay available later for traceability and are not required for ordinary work.
      </Notice>

      {apiError ? (
        <ErrorState message={formatApiError(apiError)} onRetry={() => void live.refetch()} />
      ) : null}

      <div className="grid gap-3 sm:grid-cols-3">
        <AnimatedMetricCard
          label="Exceptions"
          value={exceptions.data ? String(exceptions.data.summary.exceptions_total) : "—"}
          hint="From the exceptions collection summary"
          explanation="This is the stored exception total, not a financial amount."
        />
        <AnimatedMetricCard
          label="Stage outcomes"
          value={stages.data ? String(stages.data.pagination.total) : "—"}
          hint="Stored collection total"
        />
        <AnimatedMetricCard
          label="Technical conditions"
          value={technical.data ? String(technical.data.pagination.total) : "—"}
          hint="Stored collection total"
        />
      </div>

      <div className="grid gap-4 lg:grid-cols-3">
        <Card title="API status" kicker="Health">
          {live.isLoading || ready.isLoading ? (
            <LoadingState label="Checking API health" />
          ) : (
            <dl className="grid gap-3">
              <KeyValue label="Service" value={statusLabel(live.data?.status ?? "unavailable")} />
              <KeyValue label="Ready for work" value={statusLabel(ready.data?.status ?? "unavailable")} />
              <KeyValue
                label="Database"
                value={ready.data?.database.healthy ? "Healthy" : "Unavailable"}
              />
            </dl>
          )}
        </Card>
        <Card title="System metadata" kicker="Runtime">
          {metadata.isLoading ? (
            <LoadingState label="Loading metadata" />
          ) : metadata.data ? (
            <dl className="grid gap-3">
              <KeyValue label="Workspace" value="Local Finance Operations" />
              <KeyValue
                label="Sign-in"
                value={metadata.data.authentication === "not_implemented" ? "Not required on this local API" : metadata.data.authentication}
              />
              <KeyValue
                label="Source folder"
                value={metadata.data.ingestion_root_configured ? "Configured" : "Not configured"}
              />
              <TechnicalDetailsDisclosure>
                <p>Interface: {metadata.data.interface}</p>
                <p>Authentication: {metadata.data.authentication}</p>
                <p>OQ-006: {metadata.data.oq_006}</p>
              </TechnicalDetailsDisclosure>
            </dl>
          ) : (
            <EmptyState title="Metadata unavailable" />
          )}
        </Card>
        <Card title="API-provided counts" kicker="Collections">
          {exceptions.isLoading || stages.isLoading || technical.isLoading ? (
            <LoadingState label="Loading collection totals" />
          ) : (
            <dl className="grid gap-3">
              <KeyValue
                label="Exceptions"
                value={
                  exceptions.data
                    ? String(exceptions.data.summary.exceptions_total)
                    : formatApiError(exceptions.error)
                }
              />
              <KeyValue
                label="Stage outcomes"
                value={stages.data ? String(stages.data.pagination.total) : formatApiError(stages.error)}
              />
              <KeyValue
                label="Technical conditions"
                value={
                  technical.data
                    ? String(technical.data.pagination.total)
                    : formatApiError(technical.error)
                }
              />
            </dl>
          )}
        </Card>
      </div>

      <Card title="Open a matching run" kicker="Lookup">
        <div className="grid gap-3 md:grid-cols-[1fr_auto]">
          <RunSelector
            value={matchingId}
            onChange={(id) => setMatchingId(id)}
          />
          <div className="self-end">
            <Button
              type="button"
              disabled={!matchingId}
              onClick={() => {
                rememberId("matching", matchingId);
                navigate(`/results?run=${matchingId}`);
              }}
            >
              Open results
            </Button>
          </div>
        </div>
      </Card>

      <div className="grid gap-4 md:grid-cols-2">
        <Card title="Quick links" kicker="Workflows">
          <ul className="grid gap-2 text-sm">
            <li>
              <Link className="text-accent underline" to="/ingestion">
                Choose a permitted source and ingest files
              </Link>
            </li>
            <li>
              <Link className="text-accent underline" to="/matching-runs">
                Select rules and start a matching run
              </Link>
            </li>
            <li>
              <Link className="text-accent underline" to="/exceptions">
                Review financial exceptions
              </Link>
            </li>
            <li>
              <Link className="text-accent underline" to="/comparisons">
                Compare finalized runs
              </Link>
            </li>
          </ul>
        </Card>
        <Card title="Recent stored work" kicker="Catalogue">
          {matchingRuns.isLoading || ingestionRuns.isLoading ? (
            <LoadingState label="Loading recent runs" />
          ) : (matchingRuns.data?.items.length ?? 0) + (ingestionRuns.data?.items.length ?? 0) === 0 ? (
            <ContextualEmptyState
              title="No stored runs yet"
              detail="Start with ingestion, then canonicalize and match the finalized batch."
              action={
                <Link to="/ingestion">
                  <Button>Go to ingestion</Button>
                </Link>
              }
            />
          ) : (
            <ol className="grid gap-3 border-l border-line pl-4 text-sm">
              {(ingestionRuns.data?.items ?? []).map((item) => (
                <li key={item.run_id}>
                  <p className="text-xs uppercase tracking-wide text-muted">Ingestion</p>
                  <Link className="text-accent underline" to="/ingestion">
                    {item.snapshot_reference || "Untitled ingestion batch"} · {statusLabel(item.run_status)}
                  </Link>
                </li>
              ))}
              {(matchingRuns.data?.items ?? []).map((item) => (
                <li key={item.matching_run_id}>
                  <p className="text-xs uppercase tracking-wide text-muted">Matching</p>
                  <Link
                    className="text-accent underline"
                    to={`/results?run=${item.matching_run_id}`}
                  >
                    {item.rule_version_label} · {item.snapshot_reference || "Untitled batch"} ·{" "}
                    {statusLabel(item.run_status)}
                  </Link>
                </li>
              ))}
            </ol>
          )}
        </Card>
      </div>
    </div>
  );
}
