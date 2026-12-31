import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { RunSelector } from "@/components/selectors/catalogue-selectors";
import { ActivityTimeline } from "@/components/ui/activity-timeline";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { ConfirmDialog } from "@/components/ui/confirm-dialog";
import { ContextualEmptyState } from "@/components/ui/contextual-empty-state";
import { DetailDrawer } from "@/components/ui/detail-drawer";
import { KeyValue } from "@/components/ui/fields";
import { Input } from "@/components/ui/input";
import { PageHeader } from "@/components/ui/page-header";
import { PaginationBar } from "@/components/ui/pagination";
import { SearchableDataTable } from "@/components/ui/searchable-data-table";
import { DataTable, Td } from "@/components/ui/table";
import { TechnicalDetailsDisclosure } from "@/components/ui/technical-details";
import { ErrorState, LoadingState, Notice, SuccessBanner } from "@/components/ui/states";
import { MotionPage } from "@/components/ui/motion-page";
import { usePage } from "@/hooks/usePage";
import { useSearchSelection } from "@/hooks/useSearchSelection";
import { api } from "@/lib/api/endpoints";
import { formatApiError } from "@/lib/api/errors";
import { isUuid } from "@/lib/ids";
import { exceptionLabel, formatWhen } from "@/lib/labels";
import { queryKeys } from "@/lib/query-keys";
import { rememberId } from "@/lib/recent-ids";
import { useToast } from "@/components/ui/toast-context";

export function ExceptionsPage() {
  const queryClient = useQueryClient();
  const { push } = useToast();
  const page = usePage();
  const [matchingRunId, setMatchingRunId] = useSearchSelection("run");
  const [createRunId, setCreateRunId] = useState("");
  const [conditionId, setConditionId] = useState("");
  const [selectedId, setSelectedId] = useSearchSelection("exception");
  const [search, setSearch] = useState("");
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
  const conditionsQuery = useQuery({
    queryKey: queryKeys.financialConditions(createRunId, 0),
    queryFn: ({ signal }) => api.listFinancialConditions(createRunId, { limit: 50, offset: 0 }, signal),
    enabled: isUuid(createRunId),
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
      push(result.reused_existing ? "Existing exception reused." : "Exception created.");
      await queryClient.invalidateQueries({ queryKey: ["exceptions"] });
    },
    onError: (error) => {
      push(formatApiError(error), "danger");
    },
  });

  const visible = (listQuery.data?.items ?? []).filter((item) => {
    const haystack = `${item.condition_category} ${item.created_at ?? ""} ${item.unresolved_marker ?? ""}`.toLowerCase();
    return haystack.includes(search.trim().toLowerCase());
  });

  return (
    <MotionPage className="grid min-w-0 gap-4">
      <PageHeader
        kicker="Investigation"
        title="Exceptions"
        description="Browse stored exceptions by category and related run. Assignment, closure, and review notes are not implemented."
        crumbs={[{ label: "Overview", to: "/" }, { label: "Exceptions" }]}
      />
      <Notice>
        This interface is read-only for investigation workflow. The current API can list exceptions,
        show history, and create an exception from an existing financial condition.
      </Notice>

      <Card title="Create from a financial condition">
        <div className="grid gap-3">
          <RunSelector
            id="exception-create-run"
            label="Select matching run"
            value={createRunId}
            onChange={(id) => {
              setCreateRunId(id);
              setConditionId("");
            }}
          />
          {conditionsQuery.isLoading ? <LoadingState label="Loading financial conditions" /> : null}
          {conditionsQuery.isError ? <ErrorState message={formatApiError(conditionsQuery.error)} /> : null}
          {conditionsQuery.data?.items.length === 0 ? (
            <ContextualEmptyState title="This run has no recorded financial conditions" />
          ) : null}
          {conditionsQuery.data && conditionsQuery.data.items.length > 0 ? (
            <SearchableDataTable
              headers={["Category", "Unresolved", "Select"]}
              rows={conditionsQuery.data.items.map((item) => ({
                id: item.condition_id,
                searchText: `${item.category} ${item.unresolved_marker ?? ""}`,
                cells: (
                  <tr
                    key={item.condition_id}
                    aria-selected={conditionId === item.condition_id}
                    className="cursor-pointer"
                    onClick={() => setConditionId(item.condition_id)}
                  >
                    <Td>{item.category}</Td>
                    <Td>{item.unresolved_marker ?? "—"}</Td>
                    <Td>
                      <Button
                        size="sm"
                        variant={conditionId === item.condition_id ? "primary" : "secondary"}
                        onClick={() => setConditionId(item.condition_id)}
                      >
                        {conditionId === item.condition_id ? "Selected" : "Select condition"}
                      </Button>
                    </Td>
                  </tr>
                ),
              }))}
            />
          ) : null}
        </div>
        <Button className="mt-3" disabled={!conditionId} onClick={() => setConfirmCreate(true)}>
          Create exception
        </Button>
        {create.isError ? <ErrorState message={formatApiError(create.error)} /> : null}
        {create.data ? (
          <SuccessBanner>
            Exception {create.data.reused_existing ? "already existed" : "created"} for this condition.
          </SuccessBanner>
        ) : null}
      </Card>

      <Card title="Exception list">
        <div className="mb-3 grid gap-3 md:grid-cols-2">
          <RunSelector
            id="exception-filter-run"
            label="Filter by matching run"
            value={matchingRunId}
            onChange={(id) => {
              setMatchingRunId(id);
              page.reset();
            }}
          />
          <label className="grid gap-1 text-sm">
            Search exceptions
            <Input value={search} onChange={(event) => setSearch(event.target.value)} />
          </label>
        </div>
        {listQuery.isLoading ? <LoadingState label="Loading exceptions" /> : null}
        {listQuery.isError ? <ErrorState message={formatApiError(listQuery.error)} /> : null}
        {listQuery.data?.items.length === 0 ? (
          <ContextualEmptyState title="No exceptions match this query" />
        ) : null}
        {visible.length > 0 ? (
          <>
            <p className="mb-2 text-sm text-muted">
              API summary exceptions_total: {listQuery.data?.summary.exceptions_total}
            </p>
            <DataTable headers={["Exception", "Category", "Created"]}>
              {visible.map((item) => (
                <tr
                  key={item.exception_id}
                  aria-selected={selectedId === item.exception_id}
                  className="cursor-pointer"
                  onClick={() => {
                    setSelectedId(item.exception_id);
                    rememberId("exception", item.exception_id);
                  }}
                >
                  <Td>
                    <button
                      type="button"
                      className="text-accent underline"
                      onClick={() => {
                        setSelectedId(item.exception_id);
                        rememberId("exception", item.exception_id);
                      }}
                    >
                      {exceptionLabel(item.condition_category, item.created_at)}
                    </button>
                  </Td>
                  <Td>{item.condition_category}</Td>
                  <Td>{formatWhen(item.created_at)}</Td>
                </tr>
              ))}
            </DataTable>
            <PaginationBar
              pagination={listQuery.data!.pagination}
              onPrevious={page.previous}
              onNext={() => page.next(listQuery.data!.pagination.total)}
            />
          </>
        ) : null}
      </Card>

      <DetailDrawer
        open={Boolean(selectedId)}
        title="Exception detail"
        onClose={() => setSelectedId("")}
      >
        {detailQuery.isLoading ? <LoadingState /> : null}
        {detailQuery.isError ? <ErrorState message={formatApiError(detailQuery.error)} /> : null}
        {detailQuery.data ? (
          <div className="grid gap-4">
            <dl className="grid gap-3">
              <KeyValue label="Category" value={detailQuery.data.exception.condition_category} />
              <KeyValue
                label="Unresolved marker"
                value={detailQuery.data.exception.unresolved_marker ?? "—"}
              />
              <KeyValue label="Created" value={formatWhen(detailQuery.data.exception.created_at)} />
            </dl>
            <ActivityTimeline
              items={detailQuery.data.history.map((event) => ({
                id: event.history_event_id,
                title: event.event_kind,
                meta: formatWhen(event.recorded_at),
              }))}
            />
            <TechnicalDetailsDisclosure>
              <p>Exception: {detailQuery.data.exception.exception_id}</p>
              <p>Condition: {detailQuery.data.exception.condition_id}</p>
              <p>Matching run: {detailQuery.data.exception.matching_run_id}</p>
              <p>Boundary outcome: {detailQuery.data.exception.boundary_outcome_id}</p>
            </TechnicalDetailsDisclosure>
          </div>
        ) : null}
      </DetailDrawer>

      <ConfirmDialog
        open={confirmCreate}
        title="Create an exception from this condition?"
        description="This records an exception from an existing financial condition. It does not change matching results."
        confirmLabel="Create exception"
        pending={create.isPending}
        onCancel={() => setConfirmCreate(false)}
        onConfirm={() => create.mutate(undefined, { onSettled: () => setConfirmCreate(false) })}
      />
    </MotionPage>
  );
}
