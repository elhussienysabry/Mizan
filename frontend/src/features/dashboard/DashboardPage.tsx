import { useQuery } from "@tanstack/react-query";
import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Field, KeyValue } from "@/components/ui/fields";
import { Input } from "@/components/ui/input";
import { MetricTile } from "@/components/ui/metric-tile";
import { PageHeader } from "@/components/ui/page-header";
import { EmptyState, ErrorState, LoadingState, Notice } from "@/components/ui/states";
import { api } from "@/lib/api/endpoints";
import { formatApiError } from "@/lib/api/errors";
import { isUuid } from "@/lib/ids";
import { queryKeys } from "@/lib/query-keys";
import { listRecentIds, rememberId } from "@/lib/recent-ids";

export function DashboardPage() {
  const navigate = useNavigate();
  const [matchingId, setMatchingId] = useState("");
  const [lookupError, setLookupError] = useState("");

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

  const recentMatching = listRecentIds("matching");
  const recentIngestion = listRecentIds("ingestion");
  const recentComparison = listRecentIds("comparison");
  const apiError = live.error ?? ready.error ?? metadata.error;

  return (
    <div className="grid min-w-0 gap-5">
      <PageHeader
        kicker="Finance Operations"
        title="Overview"
        description="Operational overview from existing Application API reads. No fabricated metrics are shown."
        actions={
          <Link to="/analytics">
            <Button>Open analytics</Button>
          </Link>
        }
      />
      <Notice>
        The Application API does not provide list endpoints for all matching runs or all ingestion
        runs, and it has no dashboard aggregate endpoint. Counts below come only from paginated
        collection endpoints. Recently opened identifiers are local to this browser session.
      </Notice>

      {apiError ? (
        <ErrorState message={formatApiError(apiError)} onRetry={() => void live.refetch()} />
      ) : null}

      <div className="grid gap-3 sm:grid-cols-3">
        <MetricTile
          label="Exceptions"
          value={exceptions.data ? String(exceptions.data.summary.exceptions_total) : "—"}
          hint="From GET /exceptions summary"
        />
        <MetricTile
          label="Stage outcomes"
          value={stages.data ? String(stages.data.pagination.total) : "—"}
          hint="From collection pagination.total"
        />
        <MetricTile
          label="Technical conditions"
          value={technical.data ? String(technical.data.pagination.total) : "—"}
          hint="From collection pagination.total"
        />
      </div>

      <div className="grid gap-4 lg:grid-cols-3">
        <Card title="API status" kicker="Health">
          {live.isLoading || ready.isLoading ? (
            <LoadingState label="Checking API health" />
          ) : (
            <dl className="grid gap-3">
              <KeyValue label="Liveness" value={live.data?.status ?? "unavailable"} />
              <KeyValue label="Readiness" value={ready.data?.status ?? "unavailable"} />
              <KeyValue
                label="Database"
                value={ready.data?.database.healthy ? "healthy" : "unavailable"}
              />
            </dl>
          )}
        </Card>
        <Card title="System metadata" kicker="Runtime">
          {metadata.isLoading ? (
            <LoadingState label="Loading metadata" />
          ) : metadata.data ? (
            <dl className="grid gap-3">
              <KeyValue label="Interface" value={metadata.data.interface} />
              <KeyValue label="Authentication" value={metadata.data.authentication} />
              <KeyValue label="OQ-006" value={metadata.data.oq_006} />
              <KeyValue
                label="Ingestion root"
                value={metadata.data.ingestion_root_configured ? "configured" : "not configured"}
              />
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
        <form
          className="grid gap-3 md:grid-cols-[1fr_auto]"
          onSubmit={(event) => {
            event.preventDefault();
            if (!isUuid(matchingId)) {
              setLookupError("Enter a valid matching run UUID.");
              return;
            }
            setLookupError("");
            rememberId("matching", matchingId.trim());
            navigate(`/results?run=${matchingId.trim()}`);
          }}
        >
          <Field label="Matching run ID" htmlFor="dashboard-run" error={lookupError}>
            <Input
              id="dashboard-run"
              value={matchingId}
              onChange={(event) => setMatchingId(event.target.value)}
            />
          </Field>
          <div className="self-end">
            <Button type="submit">Open results</Button>
          </div>
        </form>
      </Card>

      <div className="grid gap-4 md:grid-cols-2">
        <Card title="Quick links" kicker="Workflows">
          <ul className="grid gap-2 text-sm">
            <li>
              <Link className="text-accent underline" to="/ingestion">
                Submit directory ingestion
              </Link>
            </li>
            <li>
              <Link className="text-accent underline" to="/matching-runs">
                Register rules and start a matching run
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
        <Card title="Recent activity" kicker="This browser session">
          {recentMatching.length + recentIngestion.length + recentComparison.length === 0 ? (
            <EmptyState
              title="No matching runs opened in this browser session"
              detail="The API cannot list all matching runs. Open a run by identifier."
            />
          ) : (
            <ol className="grid gap-3 border-l border-line pl-4 text-sm">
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
                  <Link className="font-mono text-xs text-accent underline" to={`/results?run=${id}`}>
                    {id}
                  </Link>
                </li>
              ))}
              {recentComparison.map((id) => (
                <li key={`comparison-${id}`}>
                  <p className="text-xs uppercase tracking-wide text-muted">Comparison</p>
                  <Link className="font-mono text-xs text-accent underline" to="/comparisons">
                    {id}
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
