import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useMemo, useState } from "react";
import {
  CanonicalizationRunSelector,
  IngestionRunSelector,
  IngestionSourceSelector,
} from "@/components/selectors/catalogue-selectors";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { ConfirmDialog } from "@/components/ui/confirm-dialog";
import { ContextualEmptyState } from "@/components/ui/contextual-empty-state";
import { Field, KeyValue } from "@/components/ui/fields";
import { Input } from "@/components/ui/input";
import { PageHeader } from "@/components/ui/page-header";
import { PaginationBar } from "@/components/ui/pagination";
import { StatusBadge } from "@/components/ui/status-badge";
import { DataTable, Td } from "@/components/ui/table";
import { TechnicalDetailsDisclosure } from "@/components/ui/technical-details";
import { WorkflowStepper } from "@/components/ui/workflow-stepper";
import { ErrorState, LoadingState, Notice, SuccessBanner } from "@/components/ui/states";
import { MotionPage } from "@/components/ui/motion-page";
import { usePage } from "@/hooks/usePage";
import { useSearchSelection } from "@/hooks/useSearchSelection";
import { api } from "@/lib/api/endpoints";
import { formatApiError } from "@/lib/api/errors";
import type { IngestionSource } from "@/lib/api/types";
import { isUuid } from "@/lib/ids";
import { formatWhen, statusLabel } from "@/lib/labels";
import { queryKeys } from "@/lib/query-keys";
import { rememberId } from "@/lib/recent-ids";
import { useToast } from "@/components/ui/toast-context";

const STEPS = [
  "Choose source type",
  "Select input source",
  "Review detected files",
  "Validate submission",
  "Confirm ingestion",
  "Review results",
];

export function IngestionPage() {
  const queryClient = useQueryClient();
  const { push } = useToast();
  const [sourcePath, setSourcePath] = useState("");
  const [source, setSource] = useState<IngestionSource | undefined>();
  const [snapshotReference, setSnapshotReference] = useState("");
  const [confirmOpen, setConfirmOpen] = useState(false);
  const [selectedRunId, setSelectedRunId] = useSearchSelection("run");
  const [canonId, setCanonId] = useSearchSelection("canonicalization");
  const validationPage = usePage();
  const conditionPage = usePage();

  const metadata = useQuery({
    queryKey: queryKeys.metadata,
    queryFn: ({ signal }) => api.metadata(signal),
  });

  const ingest = useMutation({
    mutationFn: api.createIngestionRun,
    onSuccess: async (result) => {
      rememberId("ingestion", result.run_id);
      setSelectedRunId(result.run_id);
      push("Ingestion run stored.");
      await queryClient.invalidateQueries({ queryKey: ["ingestion"] });
    },
    onError: (error) => {
      push(formatApiError(error), "danger");
    },
  });

  const step = useMemo(() => {
    if (!sourcePath) return 0;
    if (!source) return 1;
    if (ingest.data) return 5;
    if (confirmOpen) return 4;
    return 3;
  }, [confirmOpen, ingest.data, source, sourcePath]);

  const runQuery = useQuery({
    queryKey: queryKeys.ingestionRun(selectedRunId),
    queryFn: ({ signal }) => api.getIngestionRun(selectedRunId, signal),
    enabled: isUuid(selectedRunId),
  });
  const validationQuery = useQuery({
    queryKey: queryKeys.validationResults(selectedRunId, validationPage.offset),
    queryFn: ({ signal }) =>
      api.listValidationResults(
        selectedRunId,
        { limit: validationPage.limit, offset: validationPage.offset },
        signal,
      ),
    enabled: isUuid(selectedRunId),
  });
  const conditionQuery = useQuery({
    queryKey: queryKeys.ingestionConditions(selectedRunId, conditionPage.offset),
    queryFn: ({ signal }) =>
      api.listIngestionTechnicalConditions(
        selectedRunId,
        { limit: conditionPage.limit, offset: conditionPage.offset },
        signal,
      ),
    enabled: isUuid(selectedRunId),
  });
  const canonList = useQuery({
    queryKey: ["canonicalization", "catalogue", selectedRunId, ""],
    queryFn: ({ signal }) =>
      api.listCanonicalizationRuns(
        { ingestion_run_id: selectedRunId, limit: 50, offset: 0 },
        signal,
      ),
    enabled: isUuid(selectedRunId),
  });
  const canonQuery = useQuery({
    queryKey: queryKeys.canonicalizationRun(canonId),
    queryFn: ({ signal }) => api.getCanonicalizationRun(canonId, signal),
    enabled: isUuid(canonId),
  });
  const snapshotRuns = useQuery({
    queryKey: queryKeys.ingestionSnapshotRuns(runQuery.data?.run.snapshot_id ?? "", 0),
    queryFn: ({ signal }) =>
      api.listIngestionRunsForSnapshot(
        runQuery.data!.run.snapshot_id,
        { limit: 50, offset: 0 },
        signal,
      ),
    enabled: Boolean(runQuery.data?.run.snapshot_id),
  });
  const ingestionFinalized = runQuery.data?.run.run_status === "finalized";
  const canonicalize = useMutation({
    mutationFn: api.createCanonicalizationRun,
    onSuccess: async (result) => {
      rememberId("canonicalization", result.canonicalization_run_id);
      setCanonId(result.canonicalization_run_id);
      push("Canonicalization run stored.");
      await queryClient.invalidateQueries({ queryKey: ["canonicalization"] });
    },
    onError: (error) => {
      push(formatApiError(error), "danger");
    },
  });

  return (
    <MotionPage className="grid min-w-0 gap-4">
      <PageHeader
        kicker="Source intake"
        title="Ingestion"
        description="Choose a permitted directory under the configured ingestion root, review the files, then confirm ingestion."
        crumbs={[{ label: "Overview", to: "/" }, { label: "Ingestion" }]}
      />
      <WorkflowStepper steps={STEPS} current={step} />
      <Notice>
        Browser file upload is not supported. The API reads directories already present under
        `MIZAN_API_INGESTION_ROOT`. Paths outside that root are rejected.
        {metadata.data
          ? metadata.data.ingestion_root_configured
            ? " The API reports that an ingestion root is configured."
            : " The API reports that no ingestion root is configured, so ingestion will fail."
          : ""}
      </Notice>

      <Card title="Guided ingestion">
        <div className="grid gap-4">
          <p className="text-sm text-ink-soft">
            Source type: local directory. The browser cannot upload files because the current API
            does not accept uploads.
          </p>
          <IngestionSourceSelector
            value={sourcePath}
            onChange={(path, next) => {
              setSourcePath(path);
              setSource(next);
            }}
          />
          {source ? (
            <div className="rounded-[2px] border border-line bg-surface p-3 text-sm">
              <p className="font-medium">Detected files</p>
              <p className="mt-1 text-ink-soft">
                {source.file_count} file{source.file_count === 1 ? "" : "s"} in{" "}
                {source.relative_path === "." ? "the ingestion root" : source.relative_path}
              </p>
              <ul className="mt-2 grid gap-1 text-ink-soft">
                {source.file_names.map((name) => (
                  <li key={name}>{name}</li>
                ))}
              </ul>
            </div>
          ) : (
            <ContextualEmptyState
              title="Select a source to review its files"
              detail="Only directories inside the configured ingestion root are listed."
            />
          )}
          <Field label="Batch name" htmlFor="snapshot_reference">
            <Input
              id="snapshot_reference"
              value={snapshotReference}
              onChange={(event) => setSnapshotReference(event.target.value)}
              placeholder="Optional business name for this batch"
            />
          </Field>
          <Button
            disabled={!sourcePath}
            onClick={() => setConfirmOpen(true)}
          >
            Review and ingest
          </Button>
        </div>
        {ingest.isError ? <ErrorState message={formatApiError(ingest.error)} /> : null}
        {ingest.data ? (
          <div className="mt-4 grid gap-3">
            <SuccessBanner>
              Ingestion finished as {statusLabel(ingest.data.run_status)}. Valid records:{" "}
              {ingest.data.valid_records}.
            </SuccessBanner>
            <dl className="grid gap-3 md:grid-cols-3">
              <KeyValue label="Files discovered" value={String(ingest.data.files_discovered)} />
              <KeyValue label="Valid records" value={String(ingest.data.valid_records)} />
              <KeyValue label="Invalid records" value={String(ingest.data.invalid_records)} />
              <KeyValue label="Rejected records" value={String(ingest.data.rejected_records)} />
              <KeyValue label="Technical issues" value={String(ingest.data.technical_issue_count)} />
            </dl>
            <TechnicalDetailsDisclosure>
              <p>Ingestion run: {ingest.data.run_id}</p>
              <p>Snapshot: {ingest.data.snapshot_id}</p>
            </TechnicalDetailsDisclosure>
          </div>
        ) : null}
      </Card>

      <Card title="Inspect an ingestion run">
        <IngestionRunSelector
          value={selectedRunId}
          onChange={(id) => {
            setSelectedRunId(id);
            if (id) rememberId("ingestion", id);
            validationPage.reset();
            conditionPage.reset();
          }}
        />
        {runQuery.isLoading ? <LoadingState label="Loading ingestion run" /> : null}
        {runQuery.isError ? <ErrorState message={formatApiError(runQuery.error)} /> : null}
        {runQuery.data ? (
          <div className="mt-4 grid gap-3">
            {runQuery.data.run.open_run_notice ? (
              <Notice>{runQuery.data.run.open_run_notice}</Notice>
            ) : null}
            <dl className="grid gap-3 md:grid-cols-3">
              <KeyValue label="Status" value={<StatusBadge value={runQuery.data.run.run_status} />} />
              <KeyValue label="Validation results" value={String(runQuery.data.validation_result_count)} />
              <KeyValue label="Technical conditions" value={String(runQuery.data.technical_condition_count)} />
              <KeyValue label="Started" value={formatWhen(runQuery.data.run.started_at)} />
              <KeyValue label="Finalized" value={formatWhen(runQuery.data.run.finalized_at)} />
            </dl>
            <TechnicalDetailsDisclosure>
              <p>Run: {runQuery.data.run.run_id}</p>
              <p>Snapshot: {runQuery.data.run.snapshot_id}</p>
            </TechnicalDetailsDisclosure>
            {snapshotRuns.isError ? <ErrorState message={formatApiError(snapshotRuns.error)} /> : null}
            {snapshotRuns.data && snapshotRuns.data.items.length > 0 ? (
              <div className="grid gap-2">
                <p className="text-sm font-medium">Other runs on this snapshot</p>
                <ul className="grid gap-1 text-sm text-ink-soft">
                  {snapshotRuns.data.items.map((item) => (
                    <li key={item.run_id}>
                      {statusLabel(item.run_status)} · {formatWhen(item.started_at)}
                    </li>
                  ))}
                </ul>
              </div>
            ) : null}
          </div>
        ) : null}
      </Card>

      {isUuid(selectedRunId) ? (
        <>
          <Card title="Validation results">
            {validationQuery.isLoading ? <LoadingState /> : null}
            {validationQuery.isError ? <ErrorState message={formatApiError(validationQuery.error)} /> : null}
            {validationQuery.data?.items.length === 0 ? (
              <ContextualEmptyState title="No validation results on this page" />
            ) : null}
            {validationQuery.data && validationQuery.data.items.length > 0 ? (
              <>
                <DataTable headers={["Outcome", "Subject", "Recorded"]}>
                  {validationQuery.data.items.map((item) => (
                    <tr key={item.result_id}>
                      <Td>{item.outcome}</Td>
                      <Td>{item.subject_kind}</Td>
                      <Td>{item.recorded_at ?? "—"}</Td>
                    </tr>
                  ))}
                </DataTable>
                <PaginationBar
                  pagination={validationQuery.data.pagination}
                  onPrevious={validationPage.previous}
                  onNext={() => validationPage.next(validationQuery.data.pagination.total)}
                />
              </>
            ) : null}
          </Card>
          <Card title="Ingestion technical conditions">
            {conditionQuery.isLoading ? <LoadingState /> : null}
            {conditionQuery.isError ? <ErrorState message={formatApiError(conditionQuery.error)} /> : null}
            {conditionQuery.data?.items.length === 0 ? (
              <ContextualEmptyState title="No technical conditions on this page" />
            ) : null}
            {conditionQuery.data && conditionQuery.data.items.length > 0 ? (
              <>
                <DataTable headers={["Code", "Stage", "File", "Field", "Message"]}>
                  {conditionQuery.data.items.map((item) => (
                    <tr key={item.condition_id}>
                      <Td>{item.code ?? "—"}</Td>
                      <Td>{item.stage ?? "—"}</Td>
                      <Td>{item.file_name_context ?? "—"}</Td>
                      <Td>{item.field_name ?? "—"}</Td>
                      <Td>{item.message ?? "—"}</Td>
                    </tr>
                  ))}
                </DataTable>
                <PaginationBar
                  pagination={conditionQuery.data.pagination}
                  onPrevious={conditionPage.previous}
                  onNext={() => conditionPage.next(conditionQuery.data.pagination.total)}
                />
              </>
            ) : null}
          </Card>
        </>
      ) : null}

      <Card title="Canonicalization">
        <Notice>
          Canonicalization requires a finalized ingestion run. Select the ingestion run above, then
          start canonicalization or inspect an existing canonicalization result.
        </Notice>
        <div className="mt-3 flex flex-wrap gap-2">
          <Button
            disabled={!isUuid(selectedRunId) || !ingestionFinalized}
            loading={canonicalize.isPending}
            onClick={() => canonicalize.mutate({ ingestion_run_id: selectedRunId })}
          >
            Canonicalize selected ingestion run
          </Button>
          {isUuid(selectedRunId) && runQuery.data && !ingestionFinalized ? (
            <p className="mt-2 text-sm text-muted">
              Canonicalization requires a finalized ingestion run.
            </p>
          ) : null}
        </div>
        {canonicalize.isError ? <ErrorState message={formatApiError(canonicalize.error)} /> : null}
        {canonicalize.data ? (
          <SuccessBanner>
            Canonicalization finished with status {canonicalize.data.run_status}. Canonical records:{" "}
            {canonicalize.data.canonical_records ?? "—"}.
          </SuccessBanner>
        ) : null}
        <div className="mt-4">
          <CanonicalizationRunSelector
            ingestionRunId={selectedRunId}
            value={canonId}
            onChange={(id) => setCanonId(id)}
          />
        </div>
        {canonQuery.isError ? <ErrorState message={formatApiError(canonQuery.error)} /> : null}
        {canonQuery.data ? (
          <>
          {canonQuery.data.open_run_notice ? (
            <Notice>{canonQuery.data.open_run_notice}</Notice>
          ) : null}
          <dl className="mt-3 grid gap-3 md:grid-cols-3">
            <KeyValue label="Status" value={statusLabel(canonQuery.data.run_status)} />
            <KeyValue label="Finalized" value={formatWhen(canonQuery.data.finalized_at)} />
            <KeyValue
              label="Eligible records"
              value={
                canonQuery.data.eligible_records == null
                  ? "Not available"
                  : String(canonQuery.data.eligible_records)
              }
            />
            <KeyValue
              label="Successful records"
              value={String(canonQuery.data.successful_records ?? "—")}
            />
            <KeyValue
              label="Failed records"
              value={String(canonQuery.data.failed_records ?? "—")}
            />
            <KeyValue
              label="Canonical records"
              value={String(canonQuery.data.canonical_records ?? "—")}
            />
          </dl>
          </>
        ) : null}
        {canonQuery.data?.run_status === "PARTIALLY_COMPLETED" ? (
          <Notice>
            This canonicalization run completed with limitations. Successful and failed records stay
            separate; partial success is not treated as a complete success.
          </Notice>
        ) : null}
        {canonList.data && canonList.data.items.length === 0 && selectedRunId ? (
          <p className="mt-3 text-sm text-ink-soft">No canonicalization run is stored yet.</p>
        ) : null}
      </Card>

      <ConfirmDialog
        open={confirmOpen}
        title="Start directory ingestion?"
        description={`This submits ${sourcePath || "the selected directory"} under the configured ingestion root. It does not upload files from the browser.`}
        confirmLabel="Start ingestion"
        pending={ingest.isPending}
        onCancel={() => setConfirmOpen(false)}
        onConfirm={() => {
          ingest.mutate(
            {
              source_directory: sourcePath,
              snapshot_reference: snapshotReference.trim() || null,
            },
            { onSettled: () => setConfirmOpen(false) },
          );
        }}
      />
    </MotionPage>
  );
}
