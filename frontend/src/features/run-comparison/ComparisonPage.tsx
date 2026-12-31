import { useMutation, useQuery } from "@tanstack/react-query";
import { useState } from "react";
import { ProvenanceBadge } from "@/components/finance/ProvenanceBadge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { ConfirmDialog } from "@/components/ui/confirm-dialog";
import { Field, KeyValue } from "@/components/ui/fields";
import { Input, Textarea } from "@/components/ui/input";
import { PageHeader } from "@/components/ui/page-header";
import { PaginationBar } from "@/components/ui/pagination";
import { DataTable, Td } from "@/components/ui/table";
import { EmptyState, ErrorState, LoadingState, Notice, SuccessBanner } from "@/components/ui/states";
import { usePage } from "@/hooks/usePage";
import { api } from "@/lib/api/endpoints";
import { formatApiError } from "@/lib/api/errors";
import type { ComparisonContextCreate, ComparisonResult } from "@/lib/api/types";
import { isUuid } from "@/lib/ids";
import { queryKeys } from "@/lib/query-keys";
import { rememberId } from "@/lib/recent-ids";

export function ComparisonPage() {
  const [baseline, setBaseline] = useState("");
  const [target, setTarget] = useState("");
  const [orders, setOrders] = useState(true);
  const [payments, setPayments] = useState(true);
  const [comparisonId, setComparisonId] = useState("");
  const [inputIdentity, setInputIdentity] = useState("");
  const [contextRunId, setContextRunId] = useState("");
  const [contextJson, setContextJson] = useState(
    JSON.stringify(
      {
        identity_definition: {
          identity_definition_ref: "ui-identity-v1",
          boundaries: [
            {
              boundary: "orders_to_payments",
              anchor_side: "first_stage",
              anchor_member_role: "CanonicalOrder",
              anchor_reference_category: "supplied_reference",
              anchor_reference_field: "order_reference",
            },
            {
              boundary: "payments_to_gateway_settlements",
              anchor_side: "first_stage",
              anchor_member_role: "CanonicalPaymentEvent",
              anchor_reference_category: "supplied_reference",
              anchor_reference_field: "gateway_reference",
            },
          ],
        },
        boundary_evaluations: [
          { boundary: "orders_to_payments", complete: true },
          { boundary: "payments_to_gateway_settlements", complete: true },
        ],
      },
      null,
      2,
    ),
  );
  const [confirmCreate, setConfirmCreate] = useState(false);
  const page = usePage();

  const create = useMutation({
    mutationFn: () =>
      api.createComparison({
        baseline_run_id: baseline,
        target_run_id: target,
        requested_boundaries: [
          orders ? "orders_to_payments" : null,
          payments ? "payments_to_gateway_settlements" : null,
        ].filter((item): item is string => Boolean(item)),
      }),
    onSuccess: (result) => {
      if (typeof result.comparison_id === "string") {
        setComparisonId(result.comparison_id);
        rememberId("comparison", result.comparison_id);
      }
    },
  });
  const recordContext = useMutation({
    mutationFn: () => {
      let payload: ComparisonContextCreate;
      try {
        payload = JSON.parse(contextJson) as ComparisonContextCreate;
      } catch {
        throw new Error("Comparison context must be valid JSON.");
      }
      return api.recordComparisonContext(contextRunId, payload);
    },
  });
  const detail = useQuery({
    queryKey: queryKeys.comparison(comparisonId),
    queryFn: ({ signal }) => api.getComparison(comparisonId, signal),
    enabled: isUuid(comparisonId),
  });
  const attempts = useQuery({
    queryKey: queryKeys.comparisonAttempts(inputIdentity, page.offset),
    queryFn: ({ signal }) =>
      api.listComparisons(inputIdentity, { limit: page.limit, offset: page.offset }, signal),
    enabled: inputIdentity.trim().length > 0,
  });

  const shown: ComparisonResult | undefined = detail.data ?? create.data;

  return (
    <div className="grid min-w-0 gap-4">
      <PageHeader
        kicker="Cross-run review"
        title="Run comparison"
        description="Request and inspect comparisons between finalized matching runs. Q-1, Q-2, and Q-3 limitations stay visible."
        crumbs={[{ label: "Overview", to: "/" }, { label: "Run comparison" }]}
      />
      <Notice>
        Comparison does not normalize cross-run identities. Differences in declared identity
        definitions are refused while Q-1 is pending. Unidentifiable or colliding outcomes are not
        classified while Q-2 is pending. Automatic initiation is not implemented while Q-3 is
        pending.
      </Notice>

      <Card title="Record comparison context">
        <Notice>
          Each run needs a declared identity definition and boundary evaluations before a
          comparison can proceed. There is no GET endpoint for stored comparison context.
        </Notice>
        <div className="mt-3 grid gap-3">
          <Field label="Matching run ID" htmlFor="context_run">
            <Input id="context_run" value={contextRunId} onChange={(event) => setContextRunId(event.target.value)} />
          </Field>
          <Field label="Comparison context JSON" htmlFor="context_json">
            <Textarea id="context_json" value={contextJson} onChange={(event) => setContextJson(event.target.value)} />
          </Field>
          <Button
            disabled={!isUuid(contextRunId) || recordContext.isPending}
            onClick={() => recordContext.mutate()}
          >
            Record context
          </Button>
          {recordContext.isError ? <ErrorState message={formatApiError(recordContext.error)} /> : null}
          {recordContext.data ? <SuccessBanner>Comparison context recorded.</SuccessBanner> : null}
        </div>
      </Card>

      <Card title="Request a comparison">
        <div className="grid gap-3 md:grid-cols-2">
          <Field label="Baseline run ID" htmlFor="baseline">
            <Input id="baseline" value={baseline} onChange={(event) => setBaseline(event.target.value)} />
          </Field>
          <Field label="Target run ID" htmlFor="target">
            <Input id="target" value={target} onChange={(event) => setTarget(event.target.value)} />
          </Field>
        </div>
        <fieldset className="mt-3 grid gap-2">
          <legend className="text-sm font-medium">Requested boundaries</legend>
          <label className="flex items-center gap-2 text-sm">
            <input type="checkbox" checked={orders} onChange={(event) => setOrders(event.target.checked)} />
            Orders ↔ Payments
          </label>
          <label className="flex items-center gap-2 text-sm">
            <input type="checkbox" checked={payments} onChange={(event) => setPayments(event.target.checked)} />
            Payments ↔ Gateway Settlements
          </label>
        </fieldset>
        <Button
          className="mt-3"
          disabled={!isUuid(baseline) || !isUuid(target) || (!orders && !payments)}
          onClick={() => setConfirmCreate(true)}
        >
          Request comparison
        </Button>
        {create.isError ? <ErrorState message={formatApiError(create.error)} /> : null}
      </Card>

      <Card title="Retrieve a comparison">
        <form
          className="grid gap-3 md:grid-cols-[1fr_auto]"
          onSubmit={(event) => {
            event.preventDefault();
            const value = (event.currentTarget.elements.namedItem("comparison_id") as HTMLInputElement).value.trim();
            setComparisonId(value);
            rememberId("comparison", value);
          }}
        >
          <Field label="Comparison ID" htmlFor="comparison_id">
            <Input id="comparison_id" name="comparison_id" defaultValue={comparisonId} />
          </Field>
          <div className="self-end">
            <Button type="submit">Load comparison</Button>
          </div>
        </form>
      </Card>

      {detail.isLoading ? <LoadingState label="Loading comparison" /> : null}
      {detail.isError ? <ErrorState message={formatApiError(detail.error)} /> : null}
      {shown ? <ComparisonResultView result={shown} /> : <EmptyState title="No comparison loaded" />}

      <Card title="Comparison attempts">
        <form
          className="grid gap-3 md:grid-cols-[1fr_auto]"
          onSubmit={(event) => {
            event.preventDefault();
            setInputIdentity(
              (event.currentTarget.elements.namedItem("input_identity") as HTMLInputElement).value.trim(),
            );
            page.reset();
          }}
        >
          <Field label="Input identity" htmlFor="input_identity">
            <Input id="input_identity" name="input_identity" defaultValue={inputIdentity} />
          </Field>
          <div className="self-end">
            <Button type="submit">List attempts</Button>
          </div>
        </form>
        {attempts.data?.items.length === 0 ? <EmptyState title="No attempts for this input identity" /> : null}
        {attempts.data && attempts.data.items.length > 0 ? (
          <>
            <DataTable headers={["Attempt", "Completion", "Comparability"]}>
              {attempts.data.items.map((item, index) => (
                <tr key={String(item.comparison_id ?? index)}>
                  <Td mono>{String(item.comparison_id ?? "—")}</Td>
                  <Td>{String(item.completion_state ?? "—")}</Td>
                  <Td>{String(item.comparability_state ?? "—")}</Td>
                </tr>
              ))}
            </DataTable>
            <PaginationBar
              pagination={attempts.data.pagination}
              onPrevious={page.previous}
              onNext={() => page.next(attempts.data.pagination.total)}
            />
          </>
        ) : null}
      </Card>

      <ConfirmDialog
        open={confirmCreate}
        title="Request this run comparison?"
        description="The API evaluates compatibility. The browser does not pair outcomes or rewrite identities."
        confirmLabel="Request comparison"
        pending={create.isPending}
        onCancel={() => setConfirmCreate(false)}
        onConfirm={() => create.mutate(undefined, { onSettled: () => setConfirmCreate(false) })}
      />
    </div>
  );
}

function ComparisonResultView({ result }: { result: ComparisonResult }) {
  const items = result.items ?? [];
  const limitations = result.limitations ?? [];
  const technical = result.technical_conditions ?? [];
  const conditions = result.condition_comparisons ?? [];
  return (
    <div className="grid min-w-0 gap-4">
      <Card title="Comparison result">
        <dl className="grid gap-3 md:grid-cols-3">
          <KeyValue label="Comparison ID" value={String(result.comparison_id ?? "—")} />
          <KeyValue label="Completion" value={String(result.completion_state ?? "—")} />
          <KeyValue label="Comparability" value={String(result.comparability_state ?? "—")} />
          <KeyValue label="Has differences" value={String(result.has_differences ?? "—")} />
          <KeyValue label="Refusal" value={String(result.refusal_condition ?? "—")} />
          <KeyValue label="Inconsistency" value={String(result.inconsistency_status ?? "—")} />
        </dl>
      </Card>
      <Card title="Limitations">
        {limitations.length === 0 ? (
          <EmptyState title="No comparison limitations reported" />
        ) : (
          <DataTable headers={["Code", "Message"]}>
            {limitations.map((item, index) => (
              <tr key={`${String(item.code)}-${index}`}>
                <Td>{String(item.code ?? "—")}</Td>
                <Td>{String(item.message ?? "—")}</Td>
              </tr>
            ))}
          </DataTable>
        )}
      </Card>
      <Card title="Outcome changes">
        {items.length === 0 ? (
          <EmptyState title="No classified comparison items" />
        ) : (
          <DataTable headers={["Classification", "Identity", "Anchor", "Baseline provenance", "Target provenance"]}>
            {items.map((item, index) => (
              <tr key={`${String(item.identity_key)}-${index}`}>
                <Td>{String(item.classification ?? "—")}</Td>
                <Td mono>{String(item.identity_key ?? "—")}</Td>
                <Td>{String(item.anchor_reference ?? "—")}</Td>
                <Td>
                  <ProvenanceBadge value={item.baseline_provenance ? String(item.baseline_provenance) : null} />
                </Td>
                <Td>
                  <ProvenanceBadge value={item.target_provenance ? String(item.target_provenance) : null} />
                </Td>
              </tr>
            ))}
          </DataTable>
        )}
      </Card>
      <Card title="Financial condition comparisons">
        {conditions.length === 0 ? (
          <EmptyState title="No financial condition comparisons" />
        ) : (
          <DataTable headers={["Status", "Category", "Identity"]}>
            {conditions.map((item, index) => (
              <tr key={`${String(item.identity_key)}-${index}`}>
                <Td>{String(item.status ?? "—")}</Td>
                <Td>{String(item.category ?? "—")}</Td>
                <Td mono>{String(item.identity_key ?? "—")}</Td>
              </tr>
            ))}
          </DataTable>
        )}
      </Card>
      <Card title="Technical comparison conditions">
        {technical.length === 0 ? (
          <EmptyState title="No technical comparison conditions" />
        ) : (
          <DataTable headers={["Code", "Message"]}>
            {technical.map((item, index) => (
              <tr key={`${String(item.code)}-${index}`}>
                <Td>{String(item.code ?? "—")}</Td>
                <Td>{String(item.message ?? "—")}</Td>
              </tr>
            ))}
          </DataTable>
        )}
      </Card>
    </div>
  );
}
