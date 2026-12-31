import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { ConfirmDialog } from "@/components/ui/confirm-dialog";
import { Field, KeyValue } from "@/components/ui/fields";
import { Input } from "@/components/ui/input";
import { PageHeader } from "@/components/ui/page-header";
import { PaginationBar } from "@/components/ui/pagination";
import { DataTable, Td } from "@/components/ui/table";
import { EmptyState, ErrorState, LoadingState, Notice, SuccessBanner } from "@/components/ui/states";
import { usePage } from "@/hooks/usePage";
import { useTableSort } from "@/hooks/useTableSort";
import { api } from "@/lib/api/endpoints";
import { formatApiError } from "@/lib/api/errors";
import { isUuid } from "@/lib/ids";
import { queryKeys } from "@/lib/query-keys";
import { rememberId } from "@/lib/recent-ids";

export function ExceptionsPage() {
  const queryClient = useQueryClient();
  const page = usePage();
  const [matchingRunId, setMatchingRunId] = useState("");
  const [selectedId, setSelectedId] = useState("");
  const [conditionId, setConditionId] = useState("");
  const [createRunId, setCreateRunId] = useState("");
  const [confirmCreate, setConfirmCreate] = useState(false);

  const filters = {
    matching_run_id: isUuid(matchingRunId) ? matchingRunId : undefined,
    limit: page.limit,
    offset: page.offset,
  };
  const listQuery = useQuery({
    queryKey: queryKeys.exceptions(filters),
    queryFn: ({ signal }) => api.listExceptions(filters, signal),
  });
  const detailQuery = useQuery({
    queryKey: queryKeys.exception(selectedId),
    queryFn: ({ signal }) => api.getException(selectedId, signal),
    enabled: isUuid(selectedId),
  });
  const create = useMutation({
    mutationFn: () => api.createException(conditionId, createRunId || null),
    onSuccess: async (result) => {
      rememberId("exception", result.exception.exception_id);
      setSelectedId(result.exception.exception_id);
      await queryClient.invalidateQueries({ queryKey: ["exceptions"] });
    },
  });
  const sort = useTableSort(listQuery.data?.items ?? [], {
    exception: (item) => item.exception_id,
    run: (item) => item.matching_run_id,
    category: (item) => item.condition_category,
    created: (item) => item.created_at ?? "",
  });

  return (
    <div className="grid min-w-0 gap-4">
      <PageHeader
        kicker="Investigation"
        title="Exceptions"
        description="Review financial exceptions raised from persisted conditions. Assignment, closure, and review notes are not implemented."
        crumbs={[{ label: "Overview", to: "/" }, { label: "Exceptions" }]}
      />
      <Notice>
        This interface is read-only for investigation workflow. The current API can list exceptions,
        show history, and create an exception from an existing financial condition. It cannot assign,
        close, or annotate exceptions.
      </Notice>

      <Card title="Create from a financial condition">
        <div className="grid gap-3 md:grid-cols-2">
          <Field label="Condition ID" htmlFor="condition_id">
            <Input id="condition_id" value={conditionId} onChange={(event) => setConditionId(event.target.value)} />
          </Field>
          <Field label="Matching run ID (optional)" htmlFor="create_run">
            <Input id="create_run" value={createRunId} onChange={(event) => setCreateRunId(event.target.value)} />
          </Field>
        </div>
        <Button
          className="mt-3"
          disabled={!isUuid(conditionId)}
          onClick={() => setConfirmCreate(true)}
        >
          Create exception
        </Button>
        {create.isError ? <ErrorState message={formatApiError(create.error)} /> : null}
        {create.data ? (
          <SuccessBanner>
            Exception {create.data.exception.exception_id}
            {create.data.reused_existing ? " already existed." : " created."}
          </SuccessBanner>
        ) : null}
      </Card>

      <Card title="Exception list">
        <form
          className="mb-3 grid gap-3 md:grid-cols-[1fr_auto]"
          onSubmit={(event) => {
            event.preventDefault();
            page.reset();
            setMatchingRunId(
              (event.currentTarget.elements.namedItem("filter_run") as HTMLInputElement).value.trim(),
            );
          }}
        >
          <Field label="Filter by matching run ID" htmlFor="filter_run">
            <Input id="filter_run" name="filter_run" defaultValue={matchingRunId} />
          </Field>
          <div className="self-end">
            <Button type="submit">Apply filter</Button>
          </div>
        </form>
        {listQuery.isLoading ? <LoadingState label="Loading exceptions" /> : null}
        {listQuery.isError ? <ErrorState message={formatApiError(listQuery.error)} /> : null}
        {listQuery.data?.items.length === 0 ? (
          <EmptyState title="No exceptions match this query" />
        ) : null}
        {listQuery.data && listQuery.data.items.length > 0 ? (
          <>
            <p className="mb-2 text-sm text-muted">
              API summary exceptions_total: {listQuery.data.summary.exceptions_total}
            </p>
            <DataTable
              headers={["Exception", "Run", "Category", "Created"]}
              sortKeys={["exception", "run", "category", "created"]}
              sortKey={sort.key}
              sortDirection={sort.direction}
              onSort={sort.toggle}
            >
              {sort.sorted.map((item) => (
                <tr key={item.exception_id}>
                  <Td>
                    <button
                      type="button"
                      className="font-mono text-xs text-accent underline"
                      onClick={() => {
                        setSelectedId(item.exception_id);
                        rememberId("exception", item.exception_id);
                      }}
                    >
                      {item.exception_id}
                    </button>
                  </Td>
                  <Td mono>{item.matching_run_id}</Td>
                  <Td>{item.condition_category}</Td>
                  <Td>{item.created_at ?? "—"}</Td>
                </tr>
              ))}
            </DataTable>
            <PaginationBar
              pagination={listQuery.data.pagination}
              onPrevious={page.previous}
              onNext={() => page.next(listQuery.data.pagination.total)}
            />
          </>
        ) : null}
      </Card>

      <Card title="Exception detail">
        {!selectedId ? <EmptyState title="Select an exception to inspect history" /> : null}
        {detailQuery.isLoading ? <LoadingState /> : null}
        {detailQuery.isError ? <ErrorState message={formatApiError(detailQuery.error)} /> : null}
        {detailQuery.data ? (
          <div className="grid gap-4">
            <dl className="grid gap-3 md:grid-cols-3">
              <KeyValue label="Exception ID" value={detailQuery.data.exception.exception_id} />
              <KeyValue label="Origin condition" value={detailQuery.data.exception.condition_id} />
              <KeyValue label="Matching run" value={detailQuery.data.exception.matching_run_id} />
              <KeyValue label="Boundary outcome" value={detailQuery.data.exception.boundary_outcome_id} />
              <KeyValue label="Evidence packet" value={detailQuery.data.exception.evidence_packet_id} />
              <KeyValue label="Category" value={detailQuery.data.exception.condition_category} />
              <KeyValue label="Unresolved marker" value={detailQuery.data.exception.unresolved_marker ?? "—"} />
            </dl>
            <div>
              <h3 className="mb-2 text-sm font-semibold">History</h3>
              {detailQuery.data.history.length === 0 ? (
                <EmptyState title="No history events" />
              ) : (
                <DataTable headers={["Event", "Recorded"]}>
                  {detailQuery.data.history.map((event) => (
                    <tr key={event.history_event_id}>
                      <Td>{event.event_kind}</Td>
                      <Td>{event.recorded_at ?? "—"}</Td>
                    </tr>
                  ))}
                </DataTable>
              )}
            </div>
          </div>
        ) : null}
      </Card>

      <ConfirmDialog
        open={confirmCreate}
        title="Create an exception from this condition?"
        description="This records an exception from an existing financial condition. It does not change matching results."
        confirmLabel="Create exception"
        pending={create.isPending}
        onCancel={() => setConfirmCreate(false)}
        onConfirm={() => create.mutate(undefined, { onSettled: () => setConfirmCreate(false) })}
      />
    </div>
  );
}
