import { zodResolver } from "@hookform/resolvers/zod";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { useForm } from "react-hook-form";
import { z } from "zod";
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
import { queryKeys } from "@/lib/query-keys";
import { rememberId } from "@/lib/recent-ids";

const ingestSchema = z.object({
  source_directory: z.string().trim().min(1, "Enter a directory relative to the configured ingestion root."),
  snapshot_reference: z.string().optional(),
  snapshot_id: z.string().optional(),
  rule_version_id: z.string().optional(),
});

const lookupSchema = z.object({
  run_id: z.string().refine(isUuid, "Enter a valid ingestion run UUID."),
});

export function IngestionPage() {
  const queryClient = useQueryClient();
  const [confirmOpen, setConfirmOpen] = useState(false);
  const [selectedRunId, setSelectedRunId] = useState("");
  const [canonId, setCanonId] = useState("");
  const validationPage = usePage();
  const conditionPage = usePage();
  const snapshotPage = usePage();
  const metadata = useQuery({
    queryKey: queryKeys.metadata,
    queryFn: ({ signal }) => api.metadata(signal),
  });

  const ingestForm = useForm<z.infer<typeof ingestSchema>>({
    resolver: zodResolver(ingestSchema),
    defaultValues: { source_directory: "", snapshot_reference: "", snapshot_id: "", rule_version_id: "" },
  });
  const lookupForm = useForm<z.infer<typeof lookupSchema>>({
    resolver: zodResolver(lookupSchema),
    defaultValues: { run_id: "" },
  });

  const ingest = useMutation({
    mutationFn: api.createIngestionRun,
    onSuccess: async (result) => {
      rememberId("ingestion", result.run_id);
      setSelectedRunId(result.run_id);
      lookupForm.setValue("run_id", result.run_id);
      await queryClient.invalidateQueries({ queryKey: ["ingestion"] });
    },
  });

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
  const snapshotId = runQuery.data?.run.snapshot_id ?? "";
  const snapshotRuns = useQuery({
    queryKey: queryKeys.ingestionSnapshotRuns(snapshotId, snapshotPage.offset),
    queryFn: ({ signal }) =>
      api.listIngestionRunsForSnapshot(
        snapshotId,
        { limit: snapshotPage.limit, offset: snapshotPage.offset },
        signal,
      ),
    enabled: isUuid(snapshotId),
  });
  const canonQuery = useQuery({
    queryKey: queryKeys.canonicalizationRun(canonId),
    queryFn: ({ signal }) => api.getCanonicalizationRun(canonId, signal),
    enabled: isUuid(canonId),
  });
  const canonicalize = useMutation({
    mutationFn: api.createCanonicalizationRun,
    onSuccess: (result) => {
      rememberId("canonicalization", result.canonicalization_run_id);
      setCanonId(result.canonicalization_run_id);
    },
  });

  const submitIngest = ingestForm.handleSubmit(() => setConfirmOpen(true));

  return (
    <div className="grid min-w-0 gap-4">
      <PageHeader
        kicker="Source intake"
        title="Ingestion"
        description="Submit directory-based ingestion under the configured API root, then inspect validation and technical findings."
        crumbs={[{ label: "Overview", to: "/" }, { label: "Ingestion" }]}
      />
      <Notice>
        Browser file upload is not supported. The API accepts a directory path inside
        `MIZAN_API_INGESTION_ROOT`. Absolute server paths outside that root are rejected.
        {metadata.data
          ? metadata.data.ingestion_root_configured
            ? " The API reports that an ingestion root is configured."
            : " The API reports that no ingestion root is configured, so POST /ingestion/runs will fail."
          : ""}
      </Notice>

      <Card title="Start ingestion">
        <form className="grid gap-3 md:grid-cols-2" onSubmit={submitIngest}>
          <Field
            label="Source directory"
            htmlFor="source_directory"
            error={ingestForm.formState.errors.source_directory?.message}
          >
            <Input id="source_directory" {...ingestForm.register("source_directory")} />
          </Field>
          <Field label="Snapshot reference" htmlFor="snapshot_reference">
            <Input id="snapshot_reference" {...ingestForm.register("snapshot_reference")} />
          </Field>
          <Field label="Existing snapshot ID" htmlFor="snapshot_id">
            <Input id="snapshot_id" {...ingestForm.register("snapshot_id")} />
          </Field>
          <Field label="Rule version ID" htmlFor="rule_version_id">
            <Input id="rule_version_id" {...ingestForm.register("rule_version_id")} />
          </Field>
          <div>
            <Button type="submit" disabled={ingest.isPending}>
              Review and ingest
            </Button>
          </div>
        </form>
        {ingest.isError ? <ErrorState message={formatApiError(ingest.error)} /> : null}
        {ingest.data ? (
          <div className="mt-4 grid gap-3">
            <SuccessBanner>Ingestion run {ingest.data.run_id} completed with status {ingest.data.run_status}.</SuccessBanner>
            <dl className="grid gap-3 md:grid-cols-3">
              <KeyValue label="Snapshot ID" value={ingest.data.snapshot_id} />
              <KeyValue label="Files discovered" value={String(ingest.data.files_discovered)} />
              <KeyValue label="Valid records" value={String(ingest.data.valid_records)} />
              <KeyValue label="Invalid records" value={String(ingest.data.invalid_records)} />
              <KeyValue label="Rejected records" value={String(ingest.data.rejected_records)} />
              <KeyValue label="Technical issues" value={String(ingest.data.technical_issue_count)} />
            </dl>
          </div>
        ) : null}
      </Card>

      <Card title="Inspect an ingestion run">
        <form
          className="grid gap-3 md:grid-cols-[1fr_auto]"
          onSubmit={lookupForm.handleSubmit((values) => {
            setSelectedRunId(values.run_id.trim());
            rememberId("ingestion", values.run_id.trim());
            validationPage.reset();
            conditionPage.reset();
          })}
        >
          <Field label="Ingestion run ID" htmlFor="run_id" error={lookupForm.formState.errors.run_id?.message}>
            <Input id="run_id" {...lookupForm.register("run_id")} />
          </Field>
          <div className="self-end">
            <Button type="submit">Load run</Button>
          </div>
        </form>
        {runQuery.isLoading ? <LoadingState label="Loading ingestion run" /> : null}
        {runQuery.isError ? <ErrorState message={formatApiError(runQuery.error)} /> : null}
        {runQuery.data ? (
          <dl className="mt-4 grid gap-3 md:grid-cols-3">
            <KeyValue label="Status" value={<StatusBadge value={runQuery.data.run.run_status} />} />
            <KeyValue label="Snapshot" value={runQuery.data.run.snapshot_id} />
            <KeyValue label="Validation results" value={String(runQuery.data.validation_result_count)} />
            <KeyValue label="Technical conditions" value={String(runQuery.data.technical_condition_count)} />
            <KeyValue label="Started" value={runQuery.data.run.started_at} />
            <KeyValue label="Finalized" value={runQuery.data.run.finalized_at} />
          </dl>
        ) : null}
      </Card>

      {isUuid(selectedRunId) ? (
        <>
          <Card title="Validation results">
            {validationQuery.isLoading ? <LoadingState /> : null}
            {validationQuery.isError ? <ErrorState message={formatApiError(validationQuery.error)} /> : null}
            {validationQuery.data?.items.length === 0 ? (
              <EmptyState title="No validation results on this page" />
            ) : null}
            {validationQuery.data && validationQuery.data.items.length > 0 ? (
              <>
                <DataTable headers={["Outcome", "Subject", "Source file", "Recorded"]}>
                  {validationQuery.data.items.map((item) => (
                    <tr key={item.result_id}>
                      <Td>{item.outcome}</Td>
                      <Td>{item.subject_kind}</Td>
                      <Td mono>{item.source_file_id ?? "—"}</Td>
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
            {conditionQuery.data?.items.length === 0 ? (
              <EmptyState title="No technical conditions on this page" />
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

      {snapshotRuns.data ? (
        <Card title="Ingestion runs for this snapshot">
          {snapshotRuns.data.items.length === 0 ? (
            <EmptyState title="No ingestion runs for this snapshot" />
          ) : (
            <>
              <DataTable headers={["Run", "Status", "Started"]}>
                {snapshotRuns.data.items.map((item) => (
                  <tr key={item.run_id}>
                    <Td mono>{item.run_id}</Td>
                    <Td>
                      <StatusBadge value={item.run_status} />
                    </Td>
                    <Td>{item.started_at ?? "—"}</Td>
                  </tr>
                ))}
              </DataTable>
              <PaginationBar
                pagination={snapshotRuns.data.pagination}
                onPrevious={snapshotPage.previous}
                onNext={() => snapshotPage.next(snapshotRuns.data.pagination.total)}
              />
            </>
          )}
        </Card>
      ) : null}

      <Card title="Canonicalization">
        <Notice>
          Canonicalization requires a finalized ingestion run. There is no list endpoint for
          canonicalization runs.
        </Notice>
        <div className="mt-3 flex flex-wrap gap-2">
          <Button
            disabled={!isUuid(selectedRunId) || canonicalize.isPending}
            onClick={() => canonicalize.mutate({ ingestion_run_id: selectedRunId })}
          >
            Canonicalize selected ingestion run
          </Button>
        </div>
        {canonicalize.isError ? <ErrorState message={formatApiError(canonicalize.error)} /> : null}
        {canonicalize.data ? (
          <SuccessBanner>
            Canonicalization {canonicalize.data.canonicalization_run_id} finished with status{" "}
            {canonicalize.data.run_status}. Canonical records: {canonicalize.data.canonical_records ?? "—"}.
          </SuccessBanner>
        ) : null}
        <form
          className="mt-4 grid gap-3 md:grid-cols-[1fr_auto]"
          onSubmit={(event) => {
            event.preventDefault();
            const value = (event.currentTarget.elements.namedItem("canon") as HTMLInputElement).value;
            setCanonId(value.trim());
          }}
        >
          <Field label="Canonicalization run ID" htmlFor="canon">
            <Input id="canon" name="canon" defaultValue={canonId} />
          </Field>
          <div className="self-end">
            <Button type="submit">Load canonicalization</Button>
          </div>
        </form>
        {canonQuery.data ? (
          <dl className="mt-3 grid gap-3 md:grid-cols-3">
            <KeyValue label="Status" value={canonQuery.data.run_status} />
            <KeyValue label="Ingestion run" value={canonQuery.data.ingestion_run_id} />
            <KeyValue label="Finalized" value={canonQuery.data.finalized_at} />
          </dl>
        ) : null}
      </Card>

      <ConfirmDialog
        open={confirmOpen}
        title="Start directory ingestion?"
        description="This submits a directory under the configured ingestion root. It does not upload files from the browser."
        confirmLabel="Start ingestion"
        pending={ingest.isPending}
        onCancel={() => setConfirmOpen(false)}
        onConfirm={() => {
          const values = ingestForm.getValues();
          ingest.mutate(
            {
              source_directory: values.source_directory.trim(),
              snapshot_reference: values.snapshot_reference?.trim() || null,
              snapshot_id: values.snapshot_id?.trim() || null,
              rule_version_id: values.rule_version_id?.trim() || null,
            },
            { onSettled: () => setConfirmOpen(false) },
          );
        }}
      />
    </div>
  );
}
